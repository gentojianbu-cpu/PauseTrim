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
