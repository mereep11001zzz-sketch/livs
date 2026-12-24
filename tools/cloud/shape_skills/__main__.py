"""CLI for LIVS non-human shape tests. Outputs must be new files or folders."""
import argparse
import json
from pathlib import Path
import sys

from camera import capture
from correct import propose
from generate import change, describe, generate, lock_mask
from geometry import Shape, Refused, geometry_stats, save_json
from judge import assess, decide
from sculpt import edit, footprint, replay, save_layer, transfer


def text(p):
    return json.loads(Path(p).read_text())


def bundle(folder, old, result, operation, report):
    path = Path(folder)
    path.mkdir(parents=True,exist_ok=False)
    old.save(path/'before.npz')
    result.save(path/'after.npz')
    if result.sha!=old.sha:
        selection = (footprint(old,operation)>0 if 'region' in operation
                     else ~lock_mask(old,operation.get('locked',[])))
        save_layer(path/'layer.npz',old,result,operation,selection)
    save_json(path/'result.json',report)


def command(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    choices = p.add_subparsers(dest='task',required=True)
    for name,params in [
        ('generate','spec output'), ('inspect','model'), ('change','model recipe output'),
        ('edit','model recipe output'), ('transfer','model target recipe output'),
        ('replay','model layer output'), ('capture','model output'),
        ('repair','model reference scan output'), ('review','truth trial reference raw corrected output')]:
        sub = choices.add_parser(name)
        for pos in params.split():
            sub.add_argument(pos,type=Path)
        if name=='generate':
            sub.add_argument('--level',type=int,default=5)
        if name=='repair':
            sub.add_argument('--lock',action='append',default=[])
        if name=='capture':
            sub.add_argument('--views',nargs='+',default=['front','west','east'])
            sub.add_argument('--blend',action='store_true')
            sub.add_argument('--reload',type=Path)
        if name=='review':
            sub.add_argument('--visual',type=Path)
    a=p.parse_args(argv)
    if a.task=='generate':
        shape = generate(text(a.spec),a.level)
        shape.save(a.output)
        return dict(sha=shape.sha)
    if a.task=='review':
        old,new = (Shape.load(a.trial/(name+'.npz')) for name in ('before','after'))
        report = assess(Shape.load(a.truth),old,new,text(a.trial/'result.json'),
                        a.reference,a.raw,a.corrected)
        selected,status = decide(old,new,report,text(a.visual) if a.visual else None)
        a.output.mkdir(parents=True,exist_ok=False)
        selected.save(a.output/'selected.npz')
        save_json(a.output/'decision.json',dict(**report,status=status,selected=selected.sha))
        return dict(status=status,selected=selected.sha)
    shape = Shape.load(a.model)
    if a.task=='inspect':
        return dict(sha=shape.sha,regions=describe(shape),**geometry_stats(shape))
    if a.task=='capture':
        job=dict(input=a.model,out=a.output,sensors=['observe','reserve'],
                 save=a.blend,rgb=a.views)
        if a.reload:
            job['reload']=a.reload
        capture([job])
        return text(a.output/'inspection.json')
    if a.task=='replay':
        item = replay(shape,a.layer)
        item.save(a.output)
        return dict(sha=item.sha)
    if a.task=='repair':
        new,report = propose(shape,a.reference,a.scan,a.lock)
        bundle(a.output,shape,new,report.get('operation',{}),report)
        return dict(sha=new.sha,action=report['action'],region=report['region'])
    op = text(a.recipe)
    if a.task=='change':
        new = change(shape,op['handles'],op.get('locked',[]))
    elif a.task=='transfer':
        target = Shape.load(a.target)
        new = transfer(shape,target,op)
        shape = target
    else:
        new = edit(shape,op)
    out = dict(source=shape.sha,candidate=new.sha,recipe=op,
               volume_change_mm3=new.volume()-shape.volume(),
               max_move_mm=float(abs(new.r-shape.r).max()))
    bundle(a.output,shape,new,op,out)
    return out


if __name__=='__main__':
    try:
        print(json.dumps(command(),ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,OSError,KeyError,RuntimeError,OverflowError) as exc:
        print(json.dumps({'refused':str(exc)}),file=sys.stderr)
        sys.exit(2)
