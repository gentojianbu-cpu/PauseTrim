import unittest
from pause import keep
from speech import suggestions, subtitles, stamp


class TimelineTests(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(keep(100, [(20, 30, True), (10, 40, True), (40, 55, True),
                                     (70, 80, False)]), [(0, 10), (55, 100)])

    def test_repeat(self):
        words = [(0, .4, "Welcome."), (.6, 1, " Welcome!")]
        self.assertEqual(suggestions(words, 30, 30), [(0, 12, False, "repeat", "Welcome.")])

    def test_filler(self):
        self.assertEqual(suggestions([(0,.2,"ええ"),(.2,.5,"と")],30,30)[0][:4],
                         (0,15,False,"filler"))
        self.assertEqual(suggestions([(0,.3,"um")],30,30)[0][3],"filler")

    def test_edited_subtitles(self):
        words = [(0,.5,"First."),(1,1.2," Um"),(2,2.5," Last.")]
        text = subtitles(words, [(0,30),(60,90)], 30)
        self.assertNotIn("Um",text)
        self.assertIn("00:00:01,000 --> 00:00:01,500",text)
        self.assertEqual(stamp(3601002),"01:00:01,002")

    def test_no_speech(self):
        self.assertEqual(subtitles([],[(0,30)],30),"")
        self.assertEqual(suggestions([],30,30),[])

class MediaTests(unittest.TestCase):
    def test_local_decode_and_xml(self):
        import av
        import numpy as np
        import tempfile
        import xml.etree.ElementTree as ET
        from pathlib import Path
        from media import analyze
        from pause import export
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.mp4"
            with av.open(str(path), "w") as mux:
                video = mux.add_stream("mpeg4", rate=30)
                video.width = video.height = 64
                audio = mux.add_stream("aac", rate=48000)
                audio.layout = "mono"
                for i in range(120):
                    picture = av.VideoFrame.from_ndarray(np.zeros((64,64,3),np.uint8),format="rgb24")
                    mux.mux(video.encode(picture))
                    samples = np.zeros((1,1600),np.float32)
                    if i < 30 or i >= 90:
                        samples[0] = .5*np.sin(np.arange(1600)*.2)
                    sound = av.AudioFrame.from_ndarray(samples,format="fltp",layout="mono")
                    sound.sample_rate = 48000
                    mux.mux(audio.encode(sound))
                mux.mux(video.encode())
                mux.mux(audio.encode())
            data = analyze(path)
            self.assertEqual(data[4],120)
            (l,r,on), = data[5]
            self.assertTrue(on)
            self.assertAlmostEqual(l,36,delta=1)
            self.assertAlmostEqual(r,84,delta=1)
            out = path.with_suffix(".xml")
            export(data,out)
            self.assertEqual(int(ET.parse(out).findtext("sequence/duration")),120-r+l)
            with self.assertRaises(FileExistsError):
                export(data,out)
