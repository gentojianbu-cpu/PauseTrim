from pathlib import Path
import os,json,uuid
def prepare(data):
    from pause import keep
    path,v,a,fps,n,cuts=data
    base=Path(os.environ['LOCALAPPDATA'])/'PauseTrim'
    base.mkdir(exist_ok=True)
    job=dict(path=str(path.resolve()),mtime=path.stat().st_mtime_ns,fps=fps,frames=n,spans=keep(n,cuts),id=uuid.uuid4().hex)
    temp=base/(job['id']+'.tmp')
    temp.write_text(json.dumps(job),encoding='utf8')
    temp.replace(base/'pending.json')
    return base
