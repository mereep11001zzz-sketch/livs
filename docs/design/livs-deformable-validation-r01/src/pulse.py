"""Run and audit the one-interval contact negative control. No external input."""
import csv, gzip, hashlib, json, math, statistics, subprocess as sp, sys
from pathlib import Path as P
from decimal import Decimal as D, localcontext
import numpy as np
from study import FLAGS, SRC, writecsv, sha

HOME=SRC.parent
with localcontext() as c:
    c.prec=44
    duration=D(1000)/60
    start=duration*(1-(1-(D(2)/3).sqrt()).sqrt())/2
    end=duration-start
T=float(duration);ENTER=float(start);EXIT=float(end)
def read(p):
    with p.open() as src:return list(csv.DictReader(src))

def audit(folder):
    rows=read(folder/'comparison.csv')
    results={r['case']:r for r in rows}
    assert len(rows)==len(results)==130
    timing=read(folder/'batches.csv')
    assert len(timing)==7*len(rows)
    for r in rows:
        n,m,A=map(int,[r['N'],r['M'],r['A_mm']])
        cpu=[float(t['process_cpu_us'])/int(t['repetitions']) for t in timing if t['case']==r['case']]
        assert len(cpu)==7 and all(x>0 for x in cpu)
        assert abs(statistics.median(cpu)-float(r['cpu_p50_us']))<1e-8
        assert all(math.isfinite(float(r[k])) for k in list(r)[4:] if r[k]!='')
        assert 0<=float(r['sampled_post_mm'])<=float(r['flight_peak_mm'])+1e-9<=15+1e-8
        # The stationary point is exactly at x=0 until the first hit. Before the
        # hit, the input alone determines the first eligible narrow-phase time.
        freq=m if r['gate']=='instant' else n
        expected=None
        if A>30 and r['gate']!='off' and r['path']=='quartic':
            j=math.ceil(ENTER*freq/T)
            if j*T/freq<=EXIT:expected=j*T/freq
        if expected is None:
            assert r['first_ms']==r['last_ms']=='' and int(r['hits'])==0
            assert abs(float(r['flight_peak_mm'])-max(0,A-30))<1.e-8
            assert float(r['end_x_mm'])==0
        else:
            assert abs(float(r['first_ms'])-expected)<1e-10,r
            if int(r['response'])==0:
                assert int(r['projections'])==0 and float(r['end_x_mm'])==0
                assert abs(float(r['last_ms'])-math.floor(EXIT*freq/T)*T/freq)<1.e-9
            if r['gate']=='envelope':
                other=results['pulse_45_resident_solve_'+str(n)+'_0']
                assert all(r[k]==other[k] for k in ['first_ms','last_ms','flight_peak_mm','end_x_mm'])
    print('FIRST-HIT independent schedule check:',len(rows),'settings. No false positive for A=25 mm.')
    # Validate reported intrusions without using the live solver or its extremum finder.
    # On saved coarse runs, evaluate 2049 points per interval of free flight. On the
    # 65536-step reference the peak occurs at the sampled entry.
    total=0
    import collections
    traces=collections.defaultdict(list)
    with (folder/'trace.csv').open() as src:
        for r in csv.DictReader(src):traces[r['case']].append(r)
    for key,seq in traces.items():
        r=results[key]
        n,A=int(r['N']),int(r['A_mm'])
        assert len(seq)==n and list(map(lambda x:int(x['step']),seq))==list(range(1,n+1))
        total+=n
        x=np.array([float(item['corrected_x_mm']) for item in seq])
        x0=np.r_[0.,x[:-1]]
        predicted=np.array([float(item['predicted_x_mm']) for item in seq])
        assert np.allclose(predicted,x0+np.r_[0.,np.diff(np.r_[0.,x[:-1]])],atol=1.e-8,rtol=0)
        cut=np.linspace(0,1,2049 if n<=64 else 2)[None,:]
        u=(np.arange(n)[:,None]+cut)/n
        surface=30-A*(4*u*(1-u))**2
        estimate=np.max(x0[:,None]+(predicted-x0)[:,None]*cut-surface)
        post=np.max(x-surface[:,-1])
        assert abs(max(0,estimate)-float(r['flight_peak_mm']))<2e-5,(key,estimate)
        assert abs(max(0,post)-float(r['sampled_post_mm']))<1.e-8
    print('INTRUSION independent dense audit:',len(traces),'traces,',total,'saved substeps')
    return results

def inputs(folder):
    spec=dict(normalized_range=[0,1],T_ms=str(duration),combined_R_mm=50,
              origin_clearance='30 - A * 16 * u^2 * (1-u)^2',A_mm=[45,25],
              analytic_enter_ms=str(start),analytic_exit_ms=str(end),
              analytic_width_ms=str(end-start),raw_min_mm=[-15,5],
              initial_point_mm=0,initial_speed_m_s=0,external_forces=False,
              note='No tolerance for negative clearance. Geometry, projected response and CPU cost are distinct.')
    (folder/'analytic.json').write_text(json.dumps(spec,indent=2)+'\n')
    ts=[]
    for i in range(513):
        u=i/512; w=(4*u*(1-u))**2
        ts.append(dict(u=u,t_ms=round(T*u,10),A45_gap_mm=round(30-45*w,10),
                       A25_gap_mm=round(30-25*w,10),chord_gap_mm=30))
    writecsv(folder/'geometric_path.csv',ts)
    print('ANALYTIC',spec['analytic_enter_ms'],spec['analytic_exit_ms'])

def figure(r,out):
    from plates import box, axes, curve, txt, finish, rule, TEAL, INK, RED, SUB, GOLD, BLUE, WHITE, GRID
    im,d=box('13   /   HP04 + DP01','CONTACT     /     1 FRAME AT 60 Hz','両端のすき間は 30 mm。それでも途中で接触する',
        '半径の合計 50 mm。左図は応答前の幾何軌跡。右図と表では同じ入力で、衝突候補の更新と時間分割の効きを切り分けた。',1630)
    pt=axes(d,80,250,710,429,(0,T),(-18,34),[0,4,8,12,16],[-15,0,15,30],
            '応答前のすき間（mm） /  横軸は時間（ms）',[('振幅 45 mm',RED),('25 mm',TEAL),('両端の直線',GOLD)])
    u=np.linspace(0,1,501)
    d.rectangle((*pt(ENTER,0),*pt(EXIT,-15)),fill='#F9E5D8')
    for amp,col in [(0,GOLD),(25,TEAL),(45,RED)]:curve(d,pt,T*u,30-amp*(4*u*(1-u))**2,col)
    for a in [ENTER,EXIT]:
        x,y=pt(a,0)
        d.ellipse((x-6,y-6,x+6,y+6),fill=RED)
        txt(d,x-9 if a==ENTER else x+9,y+25,f'{a:.3f}',17,RED,True,'rm' if a==ENTER else 'lm',True)
    q=axes(d,816,250,718,429,(0,6),(0,16),[],[0,5,10,15],
            '補正直前までの最大侵入（mm） /  N = 64',[('瞬間判定',RED),('候補を保持',TEAL)])
    m=[1,2,4,8,16,32,64]
    z=[float(r[f'pulse_45_instant_solve_64_{j}']['flight_peak_mm']) for j in m]
    g=float(r['pulse_45_resident_solve_64_0']['flight_peak_mm'])
    curve(d,q,range(7),[g]*7,TEAL)
    curve(d,q,range(7),z,RED,4,1)
    for idx,j in enumerate(m):
        x,y=q(idx,0)
        txt(d,x,y+22,'M='+str(j) if idx==0 else str(j),17,SUB,align='mm',mono=True)
    txt(d,82,731,'応答あり    /    1 区間 16.667 ms の小試験',27,INK,True)
    txt(d,1532,731,'N は時間分割数。M は瞬間判定による候補更新回数。',21,SUB,align='rm')
    columns=[84,432,592,775,1000,1198,1438]
    for x,h in zip(columns,['候補の扱い','N','M','初検出 ms','最大侵入 mm','補正後最大 mm','CPU μs']):
        txt(d,x,809,h,20,SUB,True,'lm' if x==84 else 'rm')
    rule(d,80,835,1534,835)
    cases=[('直線補間','chord_45_resident_solve_64_0'),
           ('両端のみ','pulse_45_resident_solve_1_0'),
           *[('候補を保持',f'pulse_45_resident_solve_{n}_0') for n in (8,16,64)],
           *[('瞬間判定',f'pulse_45_instant_solve_64_{j}') for j in (1,4,16,64)],
           ('区間の下限で保持','pulse_45_envelope_solve_64_1'),
           ('高頻度の参照','pulse_45_resident_solve_65536_0')]
    for j,(key,name) in enumerate(cases):
        b=r[name];y=865+j*55
        if j%2==0:d.rectangle((80,y-25,1534,y+25),fill=WHITE)
        values=[key,b['N'],b['M'] if b['M']!='0' else '—',f"{float(b['first_ms']):.6f}" if b['first_ms'] else '見逃し',
                f"{float(b['flight_peak_mm']):.5f}",f"{float(b['sampled_post_mm']):.5f}",f"{float(b['cpu_p50_us']):.3f}"]
        for i,(x,s) in enumerate(zip(columns,values)):
            color=RED if not b['first_ms'] else TEAL if j in (4,10) else INK
            txt(d,x,y,s,22,color,i in (0,3),'lm' if i==0 else 'rm',mono=i>0 and s!='見逃し')
    txt(d,80,1481,'瞬間判定の M = 1 は開始時と終端だけで候補を決める。最大侵入は刻みの間も監査し、補正後の列は標本時刻だけで計測した。',20,SUB,limit=1452)
    finish(im,d,out,'13-contact','−15 mm は未応答の幾何軌跡。端点の記録がゼロでも、見逃しや途中の侵入を合格にはしない。CPU は 7 回のバッチ平均の中央値。',
         'pulse/comparison.csv    /    pulse/analytic.json    /    pulse/batches.csv    /    pulse/trace.csv.gz')

def main():
    folder=P(sys.argv[1]).resolve()
    if len(sys.argv)==2:
        exe=folder.parent/'pulse-check'
        print('$ g++',' '.join(FLAGS),'src/pulse.cpp -o pulse-check')
        sp.run(['g++',*FLAGS,SRC/'pulse.cpp','-o',exe],check=True)
        sp.run([exe,folder],check=True)
    else:
        assert sys.argv[2:] == ['review-existing']
    print('source_sha256',sha(SRC/'pulse.cpp'))
    rows=audit(folder)
    inputs(folder)
    raw=folder/'trace.csv'
    (folder/'trace.csv.gz').write_bytes(gzip.compress(raw.read_bytes(),compresslevel=6,mtime=0))
    if (HOME/'pulse/comparison.csv').exists():
        base=read(HOME/'pulse/comparison.csv')
        for a in base:
            b=rows[a['case']]
            assert all(b[k]==a[k] for k in a if not k.startswith('cpu_'))
        print('MATCH 130 archived results except CPU timing')
    figure(rows,folder)
if __name__=='__main__':main()
