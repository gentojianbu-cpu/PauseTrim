import json, math, re, subprocess, threading
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from queue import Queue

def run(*args):
    p = subprocess.run(args, capture_output=True, encoding="utf8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if p.returncode:
        raise ValueError(p.stderr[-500:])
    return p

def analyze(path, db=-35, minimum=1.2, pad=.2):
    if not (-90 <= db <= -1 and .1 <= minimum <= 600 and 0 <= pad < minimum/2):
        raise ValueError("Invalid threshold, silence or padding / 音量は -90〜-1、無音は0.1〜600秒、余白は無音の半分未満にしてください。")
    streams = json.loads(run("ffprobe","-v","error","-show_streams","-of","json",path).stdout)["streams"]
    video = [s for s in streams if s["codec_type"]=="video"]
    audio = [s for s in streams if s["codec_type"]=="audio"]
    if len(video)!=1 or len(audio)!=1 or audio[0]["channels"]>2:
        raise ValueError("One video and one mono/stereo audio stream required / 映像1本、音声1本（モノまたはステレオ）の素材が必要です。")
    v,a = video[0],audio[0]
    fps = Fraction(v["avg_frame_rate"])
    if fps != Fraction(v["r_frame_rate"]) or fps.denominator not in (1,1001) or not v.get("nb_frames"):
        raise ValueError("Use constant frame rate MP4/MOV with frame count / 固定フレームレートでフレーム数のあるMP4/MOVを選んでください。")
    n = int(v["nb_frames"])
    if abs(float(v.get("start_time",0))-float(a.get("start_time",0))) > 1/float(fps)+.001:
        raise ValueError("Audio and video start times differ / 映像と音声の開始時刻がずれています。")
    log = run("ffmpeg","-nostdin","-nostats","-i",path,"-map","0:a:0","-af",
              f"silencedetect=noise={db}dB:d={minimum}","-f","null","-").stderr
    cuts = []
    start = None
    for event,t in re.findall(r"\[(?:Parsed_)?silencedetect[^\]]*\] silence_(start|end): ([-+.0-9eE]+)",log):
        t = float(t)
        if event=="start":
            start = t
        elif start is not None:
            left = max(0,math.ceil((start+pad)*fps))
            right = min(n,math.floor((t-pad)*fps))
            if right>left:
                cuts.append((left,right,t-start<15 and (right-left)<n-2*math.ceil(pad*fps)))
            start = None
    return path,v,a,float(fps),n,cuts

def keep(n,cuts):
    cursor = 0
    spans = []
    for l,r,selected in sorted(cuts):
        if selected:
            if cursor<l:
                spans.append((cursor,l))
            cursor = max(cursor, r)
    if cursor<n:
        spans.append((cursor,n))
    return spans

def node(parent,key,value=None,**attrs):
    e = ET.SubElement(parent,key,attrs)
    if value is not None:
        e.text = str(value)
    return e

def export(data,out):
    path,v,a,fps,n,cuts = data
    spans = keep(n,cuts)
    if not spans:
        raise ValueError("No video remains / 残す映像がありません。")
    def rate(parent):
        e = node(parent,"rate")
        node(e,"timebase",round(fps))
        node(e,"ntsc","FALSE" if fps.is_integer() else "TRUE")
    def dimensions(e):
        rate(e)
        for key in ("width","height"):
            node(e,key,v[key])
        node(e,"pixelaspectratio","square")
    root = ET.Element("xmeml",version="5")
    seq = node(root,"sequence",id="seq1")
    node(seq,"name",path.stem+" - PauseTrim")
    node(seq,"duration",sum(r-l for l,r in spans))
    rate(seq)
    def timecode(parent):
        tc = node(parent,"timecode")
        node(tc,"string","00:00:00:00")
        node(tc,"frame",0)
        node(tc,"displayformat","NDF")
        rate(tc)
    timecode(seq)
    media = node(seq,"media")
    video = node(media,"video")
    dimensions(node(node(video,"format"),"samplecharacteristics"))
    audio = node(media,"audio")
    node(audio,"numOutputChannels",2)
    tracks = [node(video,"track")]+[node(audio,"track") for _ in range(a["channels"])]
    pos = 0
    for i,(l,r) in enumerate(spans,1):
        for j,track in enumerate(tracks):
            clip = node(track,"clipitem",id=f"clip-{i}-{j}")
            node(clip,"name",path.name)
            node(clip,"duration",n)
            rate(clip)
            for key,val in zip(("start","end","in","out"),(pos,pos+r-l,l,r)):
                node(clip,key,val)
            node(clip,"enabled","TRUE")
            f = node(clip,"file",id="file1")
            if i==1 and j==0:
                node(f,"name",path.name)
                node(f,"pathurl",path.resolve().as_uri().replace("file:///", "file://localhost/"))
                rate(f)
                node(f,"duration",n)
                timecode(f)
                m = node(f,"media")
                dimensions(node(node(m,"video"),"samplecharacteristics"))
                sound = node(m,"audio")
                node(node(sound,"samplecharacteristics"),"samplerate",a["sample_rate"])
                node(sound,"channelcount",a["channels"])
            if j:
                src = node(clip,"sourcetrack")
                node(src,"mediatype","audio")
                node(src,"trackindex",j)
            for k in range(len(tracks)):
                link = node(clip,"link")
                node(link,"linkclipref",f"clip-{i}-{k}")
                node(link,"mediatype","audio" if k else "video")
                node(link,"trackindex",k or 1)
                node(link,"clipindex",i)
        pos += r-l
    ET.indent(root)
    with Path(out).open("xb") as fp:
        fp.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n')
        ET.ElementTree(root).write(fp,encoding="utf-8")


def main(english=False):
    from speech import transcribe, suggestions, subtitles
    from bridge import prepare
    def tr(ja,en):
        return en if english else ja

    win = tk.Tk()
    win.title("PauseTrim 1.0   /   DaVinci Resolve")
    win.geometry("980x575")
    win.minsize(870,420)
    panel = ttk.Frame(win,padding=18)
    panel.pack(fill="both",expand=True)
    top = ttk.Frame(panel)
    top.pack(fill="x")
    fields = []
    for label,value in [(tr("音量 dB","Threshold dB"),"-35"),
                        (tr("無音 秒","Silence s"),"1.2"),(tr("余白 秒","Padding s"),"0.2")]:
        ttk.Label(top,text=label).pack(side="left")
        field = ttk.Entry(top,width=6)
        field.insert(0,value)
        field.pack(side="left",padx=(4,14))
        fields.append(field)
    mode = ttk.Combobox(top,state="readonly",width=17,values=[
        tr("無音のみ","Silence only"),"AI · 日本語","AI · English","AI · Auto"])
    mode.current(0)
    mode.pack(side="left")
    status = tk.StringVar(value=tr("AIモードは初回にWhisper smallを取得し、PC内で音声認識します。",
                                  "AI mode downloads Whisper small on first use. Audio stays on this PC."))
    ttk.Label(panel,textvariable=status).pack(anchor="w",pady=14)
    footer = ttk.Frame(panel)
    footer.pack(side="bottom",fill="x",pady=(12,0))
    ttk.Label(footer,text=tr("クリックで保持／カットを切替","Click a row to keep or cut")).pack(side="left")
    table = ttk.Treeview(panel,columns=("use","type","start","end","text"),show="headings")
    scroll = ttk.Scrollbar(panel,command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y")
    table.pack(fill="both",expand=True)
    for col,title,width in zip(table["columns"],tr(["処理","種類","開始","終了","認識内容"],
                               ["Action","Type","Start","End","Transcript"]),[85,115,105,105,420]):
        table.heading(col,text=title)
        table.column(col,width=width,anchor="w" if col=="text" else "center")
    table.tag_configure("cut",background="#c7efe6",foreground="#064740")
    names = {"silence":tr("無音","Silence"),"repeat":tr("繰り返し","Repeat"),"filler":tr("つなぎ言葉","Filler")}
    state = {}
    results = Queue()

    def plan():
        return (*state["data"][:5],[r[:3] for r in state["rows"]])

    def refresh():
        path,_,_,fps,n,cuts = plan()
        length = sum(b-a for a,b in keep(n,cuts))
        status.set(f"{path.name[:32]}    {n/fps:.2f}s → {length/fps:.2f}s    "
                   +tr(f"候補 {len(cuts)} 件・認識 {len(state['words'])} 語",
                       f"{len(cuts)} suggestions · {len(state['words'])} words"))
        for b in (xml,direct):
            b.configure(state="normal" if 0<length<n else "disabled")
        srt.configure(state="normal" if state["words"] and length else "disabled")

    def draw(i):
        a,b,on,kind,text = state["rows"][i]
        fps = state["data"][3]
        def fmt(f):
            m,s = divmod(round(f/fps,2),60)
            return f"{int(m):02}:{s:05.2f}"
        table.item(str(i),values=(tr("カット","Cut") if on else tr("保持","Keep"),
                   names[kind],fmt(a),fmt(b),text),tags=("cut" if on else "keep",))

    def toggle(event):
        key = table.identify_row(event.y)
        if key and table.identify_region(event.x,event.y)=="cell":
            row = state["rows"][int(key)]
            row[2] = not row[2]
            draw(int(key))
            refresh()
    table.bind("<ButtonRelease-1>",toggle)

    def poll():
        if results.empty():
            win.after(150,poll)
            return
        result = results.get()
        choose.configure(state="normal")
        if isinstance(result,Exception):
            status.set(tr("解析失敗","Analysis failed"))
            messagebox.showerror("PauseTrim",str(result))
            return
        data,words,rows = result
        state.update(data=data,words=words,rows=rows)
        for i in range(len(rows)):
            table.insert("","end",iid=str(i))
            draw(i)
        refresh()

    def open_file():
        file = filedialog.askopenfilename(filetypes=[("Video","*.mp4 *.mov")])
        if not file:
            return
        settings = [e.get() for e in fields]
        index = mode.current()
        table.delete(*table.get_children())
        for b in (choose,xml,srt,direct):
            b.configure(state="disabled")
        status.set(tr("解析中…","Analyzing…"))
        def worker():
            try:
                data = analyze(Path(file),*map(float,settings))
                words = transcribe(file,[None,"ja","en",None][index]) if index else []
                rows = [list(c)+["silence",""] for c in data[-1]]
                rows.extend(map(list,suggestions(words,data[3],data[4])))
                results.put((data,words,sorted(rows)))
            except Exception as err:
                results.put(err)
        threading.Thread(target=worker,daemon=True).start()
        poll()

    def write(ext):
        data = plan()
        file = filedialog.asksaveasfilename(initialfile=data[0].stem+"-PauseTrim."+ext,
                    defaultextension="."+ext,filetypes=[(ext.upper(),"*."+ext)],confirmoverwrite=False)
        if not file:
            return
        try:
            if ext=="xml":
                export(data,file)
            else:
                text = subtitles(state["words"],keep(data[4],data[5]),data[3])
                if not text:
                    raise ValueError(tr("残る字幕がありません","No captions remain"))
                with open(file,"x",encoding="utf-8-sig") as out:
                    out.write(text)
            status.set(tr("保存しました  ","Saved  ")+Path(file).name)
        except Exception as err:
            messagebox.showerror("PauseTrim",str(err))

    def send():
        try:
            base = prepare(plan())
            result = base/"result.txt"
            before = result.stat().st_mtime_ns if result.exists() else None
            status.set(tr("送信先のResolveで ワークスペース → スクリプト → PauseTrim を実行",
                          "In the destination project, run Workspace → Scripts → PauseTrim"))
            def check():
                if result.exists() and result.stat().st_mtime_ns!=before:
                    messagebox.showinfo("Resolve",result.read_text(encoding="utf8"))
                else:
                    state["timer"] = win.after(1200,check)
            if "timer" in state:
                win.after_cancel(state["timer"])
            check()
        except Exception as err:
            messagebox.showerror("PauseTrim",str(err))

    choose = ttk.Button(top,text=tr("動画を選んで解析","Analyze video"),command=open_file)
    choose.pack(side="right")
    direct = ttk.Button(footer,text=tr("Resolve に送る","Send to Resolve"),command=send)
    xml = ttk.Button(footer,text="XML",command=lambda:write("xml"))
    srt = ttk.Button(footer,text=tr("字幕 SRT","Captions SRT"),command=lambda:write("srt"))
    for b in (direct,xml,srt):
        b.configure(state="disabled")
        b.pack(side="right",padx=4)
    win.mainloop()


if __name__=="__main__":
    import sys
    main("--en" in sys.argv)
