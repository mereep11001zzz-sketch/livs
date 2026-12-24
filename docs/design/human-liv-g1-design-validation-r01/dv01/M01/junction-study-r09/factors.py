"""第9稿の片側・半量・複合・個別復帰。第8稿固定点の同じ配列から計算。"""
from pathlib import Path
import sys
import json
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE.parent),str(HERE)]
from trial import setup
import junction_control as ctrl
import junction_release as stage
from brow_control import digest


def signature(data):
    return {name:digest(a) for name,a in data.items()}


def run(base,out):
    views,audit=setup(base)
    bpy.ops.wm.open_mainfile(filepath=str(base/'source.blend'),load_ui=False,use_scripts=False)
    former,orig,anchors=stage.inputs(bpy.context.scene,base)
    assert signature(orig)==stage.INITIAL

    def at(selection,c=None,broad=False):
        return stage.calc(former,orig,anchors,ctrl.weights(selection,c),broad)

    def same(a,b):
        for k,v in a.items():
            assert np.array_equal(v,b[k]),k

    def distance(a,b):
        return {k:float(abs(a[k].astype('f8')-b[k]).max()*(1. if k=='Clay' else 1000.)) for k in a}

    meta=dict(base_sha256=stage.BASE,base=stage.INITIAL,units='keys mm, Clay linear',
              trials={},factors={},variants={},combination={},reject=[])
    same(orig,at(()))
    for trial,selection in ctrl.TRIALS.items():
        alt=at(selection,broad=ctrl.broad_test(trial))
        summary=stage.summary(orig,alt)
        meta['trials'][trial]=summary
        if trial in ('HF','HH','PD'):
            where=HERE/'diagnostics' if trial=='PD' else base/'support-study-r08'/'inner'
            expected=json.loads((where/trial/'diagnostic.json').read_text())['keys']
            for name,r in expected.items():
                detail=summary[name]
                assert all(detail[x]==r[x] for x in ('before','after','index_sha256','affected')),(trial,name,detail,r)
    x=orig['Standing'][:,0]
    alltags=ctrl.FACTORS
    for tag in alltags:
        full=at((tag,))
        half=at((),{tag:.5})
        expected={k:(orig[k].astype('f8')+v)*.5 for k,v in full.items()}
        drift=distance(half,expected)
        assert all(t<(.000016 if k!='Clay' else 4.e-8) for k,t in drift.items())
        metrics=meta['factors'][tag]=dict(half_error=drift,pairs={})
        for suffix,other in (('.L',x>=0.),('.R',x<=0.)):
            partial=at((),{tag+suffix:1.})
            for k,v in partial.items():
                assert np.array_equal(v[other],orig[k][other])
            metrics['pairs'][suffix]=stage.summary(orig,partial)
        zeros=at((tag,),{tag:0.})
        same(zeros,orig)
        # 他の全軸を残してこの軸だけ戻す。係数0と指定なしで同一。
        others=tuple(k for k in alltags if k!=tag)
        muted=at(alltags,{tag:0.})
        same(muted,at(others))
        metrics['muted_with_all_others']=signature(muted)
    for combo in (alltags,alltags[:4],alltags[:4]+('brow_value',),('inner_orbit','lower_face','axilla','brow_value'),('inner_orbit','lower_face','axilla'),('inner_orbit','lower_face','axilla','brow_form','brow_value')):
        result=at(combo)
        same(result,at(tuple(reversed(combo))))
        meta['variants']['+'.join(combo)]=signature(result)
    changes={'inner_orbit.L':.82,'axilla.R':.37,'nasal':.24,'nasal.R':1.,'brow_form.R':1.,'brow_value.L':.91}
    mixed=at((),changes)
    same(mixed,at((),dict(reversed(list(changes.items())))))
    meta['combination']=dict(settings=changes,result=stage.summary(orig,mixed))
    for wrong in ({'brow_form.R':1.01},{'nasal':-1.},{'axilla':float('nan')},{'other':.25}):
        try:
            ctrl.weights((),wrong)
        except (ValueError,KeyError) as error:
            meta['reject'].append(dict(name=next(iter(wrong)),error=type(error).__name__))
        else:
            raise AssertionError(wrong)
    same(orig,at(alltags,{k:0. for k in alltags}))
    assert signature(orig)==stage.INITIAL
    meta['all_zero_restore']=signature(orig)
    views.check(base/'source.blend',stage.BASE)
    audit.save_json(out,meta)


if __name__=='__main__':
    base,out=sys.argv[sys.argv.index('--')+1:]
    run(Path(base).resolve(),Path(out).resolve())
