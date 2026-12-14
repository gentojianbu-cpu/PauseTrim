"""Local transcription, review suggestions and edited-time subtitles."""
import re
import unicodedata


def transcribe(path, language, model="small"):
    from faster_whisper import WhisperModel
    try:
        engine = WhisperModel(model, device="cpu", compute_type="int8", local_files_only=True)
    except (OSError, ValueError):
        engine = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _ = engine.transcribe(str(path), language=language, word_timestamps=True,
                                    vad_filter=True, condition_on_previous_text=False)
    return [(w.start, w.end, w.word) for s in segments for w in (s.words or [])
            if w.end > w.start and w.word.strip()]


def suggestions(words, fps, frames):
    tokens = [re.sub(r"[^\wー]", "", unicodedata.normalize("NFKC", w).lower())
              for _, _, w in words]
    fillers = {"um", "uh", "umm", "uhh", "erm", "えー", "えーと", "ええと", "えっと", "あのー"}
    result = []
    i = 0
    while i < len(words):
        kind = "filler" if tokens[i] in fillers else None
        size = 1
        for length in (3, 2):
            if (i+length <= len(words) and "".join(tokens[i:i+length]) in fillers
                    and words[i+length-1][1]-words[i][0] <= 1.5):
                kind, size = "filler", length
                break
        for k in range(min(16, (len(words)-i)//2), 0, -1):
            first = tokens[i:i+k]
            if (len("".join(first)) >= 4 and first == tokens[i+k:i+2*k]
                    and words[i+k][0]-words[i+k-1][1] <= 2
                    and words[i+k-1][1]-words[i][0] <= 10):
                kind, size = "repeat", k
                break
        if kind:
            left = max(0, round(words[i][0]*fps))
            right = min(frames, round(words[i+size-1][1]*fps))
            if right > left:
                result.append((left, right, False, kind,
                               "".join(w for _, _, w in words[i:i+size]).strip()))
        i += size
    return result


def stamp(ms):
    seconds, millis = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def subtitles(words, spans, fps):
    cues = []
    offset = i = 0
    for left, right in spans:
        text = ""
        start = end = 0
        while i < len(words):
            a, b, token = words[i]
            mid = (a+b)*fps/2
            if mid >= right:
                break
            i += 1
            if mid < left:
                continue
            lo = round((offset+max(0,a*fps-left))*1000/fps)
            hi = round((offset+min(right,b*fps)-left)*1000/fps)
            if hi <= lo:
                continue
            if text and (hi-start > 5000 or lo-end > 650 or len(text+token)>42
                         or text.endswith((".", "?", "!", "。", "？", "！"))):
                cues.append((start,end,text))
                text = ""
            if not text:
                start = lo
            text += token
            end = hi
        if text:
            cues.append((start,end,text))
        offset += right-left
    return "".join(f"{j}\n{stamp(a)} --> {stamp(b)}\n{t.strip()}\n\n"
                   for j,(a,b,t) in enumerate(cues,1))
