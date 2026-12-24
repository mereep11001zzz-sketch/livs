"""Run S1/S2 positive and negative controls on any conforming pair of supports."""
from copy import deepcopy

import numpy as np

from geometry import Shape, Refused, geometry_stats, require, save_json, xy_local
from generate import change, generate, lock_mask
from sculpt import edit, footprint, laplace, replay, save_layer, transfer


def must_refuse(fn):
    try:
        fn()
    except Refused as exc:
        return str(exc)
    raise AssertionError('invalid request was accepted')


def controls(spec,out):
    out.mkdir(parents=True,exist_ok=False)
    plus,minus = [next(r for r in spec['supports'] if r['height']*sign>0) for sign in (1,-1)]
    a,b = plus['id'], minus['id']
    model = generate(spec)
    save_json(out/'spec.json',spec)
    model.save(out/'base.npz')
    assert Shape.load(out/'base.npz').sha==model.sha==generate(spec).sha
    bad = {}
    changes = {}
    one = {a+'.height':plus['height']+2.8}
    two = {b+'.height':minus['height']-2.2}
    both = {**one,**two}
    for tag,knobs,locks in [('crest',one,[b]),('hollow',two,[a]),('both',both,[]),
                             ('shoulder',{a+'.shoulder':.95},[b])]:
        new = change(model,knobs,locks)
        fixed = lock_mask(model,locks)
        require(np.array_equal(model.r[fixed],new.r[fixed]), 'control leaked')
        assert np.ptp(new.r/model.r)>.001 and new.sha==generate(new.spec).sha
        changes[tag]=new
    first,second,linked = changes['crest'],changes['hollow'],changes['both']
    assert np.array_equal(linked.r-model.r,(first.r-model.r)+(second.r-model.r))
    assert change(linked,{a+'.height':plus['height'],b+'.height':minus['height']}).sha==model.sha
    linked.save(out/'combined.npz')
    save_json(out/'combined.json',dict(handles=both))
    base=dict(region=a,locked=[b],center=[.07,-.07],radius=.53,anchors=[[.32,.17,.093]])
    brush = dict(**base,op='push',mm=3.25)
    ops=[brush,dict(**base,op='pull',mm=2.7),dict(**base,op='volume',mm3=210.),
         dict(**base,op='smooth',strength=.76,passes=9)]
    info = {}
    for op in ops:
        name = op['op']
        before = edit(model,brush) if name=='smooth' else model
        after = edit(before,op)
        delta = after.r-before.r
        w = footprint(before,op)
        protected = (w==0) | lock_mask(model,[b])
        assert (delta[protected]==0).all()
        layer = out/(name+'-layer.npz')
        save_json(out/(name+'.json'),op)
        save_layer(layer,before,after,op,w>0)
        after.save(out/(name+'.npz'))
        assert replay(before,layer).sha==after.sha==Shape.load(out/(name+'.npz')).sha
        dv = after.volume()-before.volume()
        report = dict(source=before.sha,result=after.sha,vertices=int((delta!=0).sum()),
                      fixed=int(protected.sum()),protected_mm=float(abs(delta[protected]).max()),
                      delta_mm=[float(delta.min()),float(delta.max())],volume_change_mm3=dv)
        if name=='smooth':
            rough = [float(np.average((laplace(m.level)@m.r)**2,weights=w)**.5)
                     for m in (before,after)]
            assert rough[1]<rough[0] and abs(dv)<.00001
            report['curvature_proxy_mm']=rough
        if name=='volume':
            assert abs(dv-op['mm3'])<.00001
        if name=='push':
            assert dv<0 and delta.min()<-3.0 and delta.max()==0.
        if name=='pull':
            assert dv>0 and delta.max()>2.4 and delta.min()==0.
        info[name]=report
    resized=deepcopy(spec)
    resized['axes'][0]-=2
    resized['axes'][1]+=2
    alternate=generate(resized)
    handed=transfer(model,alternate,brush)
    assert handed.sha==edit(alternate,brush).sha
    assert np.all(handed.r[lock_mask(model,[b])]==alternate.r[lock_mask(model,[b])])
    invalid=deepcopy(spec)
    invalid['supports'][1]['axis']=invalid['supports'][0]['axis']
    for key,fn in {
        'lock':lambda:change(model,one,[a]),
        'clash':lambda:generate(invalid),
        'range':lambda:change(model,{a+'.height':55}),
        'target':lambda:edit(model,{**brush,'locked':[a]}),
        'empty':lambda:edit(model,{**brush,'anchors':[[0,0,1.4]]}),
        'volume':lambda:edit(model,{**ops[2],'mm3':1e9}),
        'wrong_source':lambda:replay(alternate,out/'push-layer.npz'),
        'topology':lambda:transfer(model,generate(spec,4),brush),
        'direction':lambda:change(edit(model,brush),{a+'.axis':[1,0,1]}),
        'origin':lambda:Shape(spec,model.level,model.r*0)
    }.items():
        bad[key]=must_refuse(fn)
    return dict(spec=spec['id'],base=model.sha,structure=geometry_stats(model),
                controls={k:dict(sha=v.sha,volume_mm3=v.volume(),
                                 motion_mm=float(np.max(abs(v.r-model.r)))) for k,v in changes.items()},
                combined_matches=True,restore=True,transfer=handed.sha,
                edits=info,negative=bad)
