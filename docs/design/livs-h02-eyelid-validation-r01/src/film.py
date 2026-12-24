"""Encode exactly 96 Blender time samples for two subjects side by side in time, no audio."""
from plates import *
import hashlib,subprocess
from fractions import Fraction

def silent(tmp,dest,w,h,count,fps):
    """Encode, check timebase and absence of audio, and compare decoded frames to the actual slates."""
    subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(fps),'-start_number','1','-i',str(tmp/'f%03d.png'),
                    '-frames:v',str(count),'-an','-c:v','libx264','-threads','2','-crf','15','-preset','medium',
                    '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_frames',
                                           '-show_entries','stream=codec_type,codec_name,width,height,nb_read_frames,avg_frame_rate,duration:frame=best_effort_timestamp_time',
                                           '-of','json',str(dest)]))
    stream,=probe['streams']
    assert (stream['codec_type'],stream['width'],stream['height'],stream['nb_read_frames'])==('video',w,h,str(count))
    assert Fraction(stream['avg_frame_rate'])==fps and abs(float(stream['duration'])-count/fps)<=1e-6
    times=[float(f['best_effort_timestamp_time']) for f in probe['frames']]
    assert len(times)==count and np.max(abs(np.array(times)-np.arange(count)/fps))<=1e-6
    decoder=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-i',str(dest),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    errors=[]
    for i in range(1,count+1):
        expected=np.asarray(Image.open(tmp/f'f{i:03d}.png'),dtype=np.int16)
        decoded=np.frombuffer(decoder.stdout.read(w*h*3),dtype=np.uint8).reshape(h,w,3)
        errors.append(round(float(np.mean(abs(expected-decoded))),4))
    assert decoder.stdout.read()==b'' and decoder.wait()==0
    return stream,times,errors

def compose(frames,data,out,tmp):
    out.mkdir(exist_ok=True,parents=True)
    tmp.mkdir(exist_ok=True,parents=True)
    timeline={p:{int(float(row['frame'])):row for row in table(data/(p+'-base-times.csv')) if float(row['frame']).is_integer()} for p in SUBJECTS}
    stamps=[]
    w,h=720,864
    for i in range(1,97):
        canvas=Image.new('RGB',(w,h),INK)
        d=ImageDraw.Draw(canvas)
        label(d,40,24,'LIVS    /    H02     +     EYE MOTION',18,GOLD,'m')
        label(d,w-40,24,f'{i:02d} / 96     24 fps',17,LIGHT,'m','rt')
        stage=('中立' if i<=9 else '閉眼と再開眼' if i<=24 else '上方向へ視線を移す' if i<=42 else
               '中立を通過' if i<=53 else '下方向へ視線を移す' if i<=67 else
               '正面へ戻る' if i<=76 else '再度の瞬き' if i<=93 else '中立に復帰')
        label(d,40,54,stage,27,IVORY,'b')
        for k,p in enumerate(SUBJECTS):
            y=100+k*360
            r=timeline[p][i]
            im=Image.open(frames/f'{p}-base-{i:03d}.png').convert('RGB')
            assert im.size==(640,304)
            stamps.append([i,round((i-1)/24,6),p,r['closure'],r['yaw_deg'],r['pitch_deg'],r['mesh'],hashlib.sha256(im.tobytes()).hexdigest()])
            label(d,40,y,p+'    /    H02',19,LIGHT,'m')
            label(d,w-40,y,f"blink  {float(r['closure']):.2f}    yaw {float(r['yaw_deg']):+5.1f}    pitch {float(r['pitch_deg']):+5.1f}",17,IVORY,'m','rt')
            canvas.paste(im,(40,y+32))
        d.rectangle((40,814,680,817),fill=MUTED)
        d.rectangle((40,814,40+round(i*640/96),817),fill=GOLD)
        label(d,40,832,'Blender 4.3.2  /  Cycles CPU     成人眼周囲の試験原本     角度は度',15,LIGHT)
        canvas.save(tmp/f'f{i:03d}.png',compress_level=1)
    with open(out/'film-frames.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['frame','seconds','subject','blink','yaw','pitch','surface','raw_rgb_sha256'])
        writer.writerows(stamps)
    dest=out/'H02-motion.mp4'
    stream,times,errors=silent(tmp,dest,w,h,96,24)
    record=dict(stream=stream,frames=len(times),last_seconds=times[-1],decoded_mae_8bit=errors,
                subjects={p:dict(unique_rgb=len({r[-1] for r in stamps if r[2]==p}),
                    raw_rest_equal=stamps[j][-1]==stamps[-2+j][-1]) for j,p in enumerate(SUBJECTS)})
    (out/'film-verify.json').write_text(json.dumps(record,indent=2)+'\n')
    print('FILM',len(stamps),'frames in',stream,'MAE',max(errors),record['subjects'])

if __name__=='__main__':
    compose(*map(Path,sys.argv[1:]))
