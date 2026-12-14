import json, os, traceback
from pathlib import Path
from uuid import uuid4
base = Path(os.environ["LOCALAPPDATA"])/"PauseTrim"
def current(pm):
    p = pm.GetCurrentProject()
    if not p:
        raise RuntimeError("Open a project / Resolveでプロジェクトを開いてください。")
    return p

def verify(tl, spans):
    for kind in ("video","audio"):
        items = tl.GetItemListInTrack(kind,1) or []
        pos = tl.GetStartFrame()
        actual = [(x.GetStart()-pos,x.GetDuration(),x.GetLeftOffset()) for x in items]
        expected = []
        offset = 0
        for l,r in spans:
            expected.append((offset,r-l,l))
            offset += r-l
        if actual != expected:
            raise RuntimeError(f"Timeline mismatch / {kind} 区間不一致 {actual[:3]} / 期待値 {expected[:3]}")
    if tl.GetEndFrame()-tl.GetStartFrame()!=offset:
        raise RuntimeError("Duration mismatch / 全長が一致しません。")
    return offset

def send(pm, project_id, data):
    p = current(pm)
    if p.GetUniqueId()!=project_id:
        raise RuntimeError("Project changed / 接続先のプロジェクトが変わりました。")
    path,v,a,fps,n,cuts = data
    if abs(float(str(p.GetSetting("timelineFrameRate")).split()[0])-fps)>.005:
        raise ValueError(f"Match project frame rate to source / プロジェクトを素材と同じ {fps:.3f} fps にしてください。")
    spans = cuts
    if not spans or spans==[(0,n)]:
        raise ValueError("Select cuts / カット区間を選択してください。")
    pool = p.GetMediaPool()
    clips = pool.ImportMedia([str(path.resolve())])
    if not clips:
        raise RuntimeError("Import failed / 素材の読み込みに失敗しました。")
    clip = clips[0]
    if int(clip.GetClipProperty("Frames"))!=n:
        raise RuntimeError("Frame count mismatch / 素材のフレーム数が一致しません。")
    name = "PauseTrim-"+uuid4().hex[:8]
    infos = [dict(mediaPoolItem=clip,startFrame=l,endFrame=r) for l,r in spans]
    tl = pool.CreateEmptyTimeline(name)
    if not tl:
        raise RuntimeError("Timeline creation failed / タイムラインを作成できませんでした。")
    try:
        if not p.SetCurrentTimeline(tl): raise RuntimeError(name)
        for info in infos:
            if not pool.AppendToTimeline([info]): raise RuntimeError(name)
        length = verify(tl,spans)
    except Exception as exc:
        raise RuntimeError(f"Timeline created, verification failed / {name} は作成済みですが検証失敗。{exc}") from exc
    return f"{name}  {len(spans)}区間 / {length}フレーム"

def receive(app):
    job = base/'pending.json'
    request = json.loads(job.read_text(encoding='utf8'))
    path = Path(request['path'])
    if not path.is_absolute() or path.suffix.lower() not in ('.mov','.mp4') or path.stat().st_mtime_ns!=request['mtime']:
        raise ValueError('Source changed / 素材が変更されています')
    pm = app.GetProjectManager()
    p = current(pm)
    data = path,None,None,request['fps'],request['frames'],request['spans']
    result = send(pm,p.GetUniqueId(),data)
    job.rename(base/(request['id']+'.done'))
    return p.GetName()+' '+result

if __name__=='__main__':
    try:
        result = receive(globals().get("resolve") or bmd.scriptapp("Resolve"))
    except Exception:
        result = traceback.format_exc()
    print(result)
    (base/'result.txt').write_text(result,encoding='utf8')
