"""Lossy H.264 of the unedited P1 render frames. Each source frame maps to one video frame."""
import argparse, csv, json, shutil, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("full",type=Path)
p.add_argument("restart",type=Path)
p.add_argument("output",type=Path)
p.add_argument("--ffmpeg",default="ffmpeg")
a = p.parse_args()
a.output.mkdir(exist_ok=True)
views = a.output/"views"
views.mkdir(exist_ok=True)
def load(folder):
    rows = [json.loads(x) for x in (folder/"run.jsonl").read_text().splitlines()]
    rows = [x for x in rows if x["event"]=="draw"]
    assert len(rows)==len(list(folder.glob("*.jpg")))
    for i,r in enumerate(rows):
        assert r["n"]==i and (folder/("%04d.jpg"%i)).exists()
    return rows
rows, restart = load(a.full), load(a.restart)
def still(items,folder,name):
    frame=items[len(items)//2]["n"]
    print(name,frame)
    shutil.copyfile(folder/("%04d.jpg"%frame),views/(name+".jpg"))

for v in (0,1):
    tag="AB"[v]
    for i,key in enumerate(["front","side","back","oblique","face","hands","feet"]):
        still([r for r in rows if r["id"]==v and r["phase"]=="view-"+str(i)],a.full,tag+"-"+key)
    for stage in ["grip","carry","detached"]:
        batch = [r for r in rows if r["id"]==v and r["trial"]==0 and r["phase"]==stage]
        still(batch[-3:],a.full,tag+"-"+stage)
    blink = [r for r in rows if r["id"]==v and r["phase"]=="blink"]
    still([min(blink,key=lambda r:r["eye"])],a.full,tag+"-blink")
still([r for r in rows if r["phase"]=="saved"],a.full,"saved")
still([r for r in restart if r["phase"]=="restored"],a.restart,"restored")
with (a.output/"contacts.csv").open("w",encoding="utf-8",newline="") as out:
    w=csv.writer(out)
    w.writerow(["video_frame","seconds","variant","trial_key","input_stage","grip_state","visible","valid",
                "reach_m","left_gap_m","right_gap_m","left_overlap_m2","right_overlap_m2",
                "block_x","block_y","block_z","jaw_origin_x","jaw_origin_y","jaw_origin_z"])
    for r in rows:
        if r["phase"] not in ("grip","carry","release","detached","approach"):
            continue
        c=r["contact"]
        w.writerow([r["n"],round(r["n"]/30,4),"AB"[r["id"]],r["trial"]+1,r["phase"],r["grip"],
                    c["visible"],c["valid"],c["reach_m"],c["left_m"],c["right_m"],c["left_area"],
                    c["right_area"],*c["center"],*c["hand"]])
movie = a.output/"P1-LAB.05.mp4"
cmd = [a.ffmpeg,"-v","error","-n"]
for path in (a.full,a.restart):
    cmd += ["-framerate","30","-start_number","0","-i",str(path/"%04d.jpg")]
cmd += ["-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0[v]","-map","[v]","-an","-c:v","libx264",
        "-threads","4","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
subprocess.run(cmd,check=True)
print("full",len(rows),"restore",len(restart),"total",len(rows)+len(restart))
