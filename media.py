"""Decode in process so the portable distribution needs no FFmpeg executable."""
import math
import av
import numpy as np


def analyze(path, db=-35, minimum=1.2, pad=.2):
    if not (-90 <= db <= -1 and .1 <= minimum <= 600 and 0 <= pad < minimum / 2):
        raise ValueError("Invalid threshold, silence or padding / 音量・無音時間・余白を確認してください")
    with av.open(str(path)) as media:
        if len(media.streams.video) != 1 or len(media.streams.audio) != 1:
            raise ValueError("One video and one audio stream required / 映像・音声各1本が必要です")
        video, audio = media.streams.video[0], media.streams.audio[0]
        rate = video.average_rate
        if not rate or rate != video.base_rate or rate.denominator not in (1, 1001) or not video.frames:
            raise ValueError("Constant frame rate required / 固定fpsの動画を選んでください")
        fps, n = float(rate), video.frames
        if audio.channels not in (1, 2) or not audio.sample_rate:
            raise ValueError("Mono or stereo required / モノまたはステレオのみ")
        def origin(stream):
            return float((stream.start_time or 0) * stream.time_base)
        delta = origin(audio) - origin(video)
        if abs(delta) > 1 / fps + .001:
            raise ValueError("Stream start mismatch / 映像と音声の開始時刻がずれています")
        v = dict(width=video.width, height=video.height)
        a = dict(channels=audio.channels, sample_rate=audio.sample_rate)
        converter = av.AudioResampler(format="fltp", layout=audio.layout, rate=audio.sample_rate)
        limit = 10 ** (db / 20)
        cuts = []
        count = 0
        start = None
        def finish(stop):
            if start is None or (stop-start) < minimum * audio.sample_rate:
                return
            begin = max(0, delta + start/audio.sample_rate)
            end = min(n/fps, delta + stop/audio.sample_rate)
            left, right = math.ceil((begin+pad)*fps), math.floor((end-pad)*fps)
            if left < right:
                cuts.append((left, right, bool(end-begin < 15 and
                            right-left < n-2*math.ceil(pad*fps))))
        for packet in media.decode(audio):
            for frame in converter.resample(packet):
                quiet = np.max(np.abs(frame.to_ndarray()), axis=0) < limit
                for idx in np.flatnonzero(np.diff(quiet, prepend=start is not None)):
                    pos = count + int(idx)
                    if quiet[idx]:
                        start = pos
                    else:
                        finish(pos)
                        start = None
                count += len(quiet)
        if not count:
            raise ValueError("No decodable audio / 音声を読み込めません")
        finish(count)
        return path, v, a, fps, n, cuts
