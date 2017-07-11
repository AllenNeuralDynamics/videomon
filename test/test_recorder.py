"""
test_recorder.py

Tests to ensure that a recorder instance can display and record movies.

Uses a "RecorderDummy" instance.

"""
import unittest
import time
import os
import subprocess

from videomon.record import RecorderDummy
dummy_recorder = RecorderDummy(path="../videomon/res/stereo_grasshopper.jpg")

class TestRecorder(unittest.TestCase):

    def test_display(self):
        dummy_recorder.start_display()
        for i in range(50):
            dummy_recorder.next_frame()
            time.sleep(0.033)
        dummy_recorder.stop_display()

    def test_movie_recording(self):
        video_path = "test_video.avi"
        dummy_recorder.start_record(video_path)
        t = time.clock()
        dummy_recorder.reset_frame_clock()
        while (time.clock() - t) < 5.0:
            dummy_recorder.next_frame()
        dummy_recorder.stop_record()

        # check to make sure video and hdf5 was created
        hdf5_path = video_path.replace(".avi", ".h5")
        self.assertTrue(os.path.isfile(video_path))
        self.assertTrue(os.path.isfile(hdf5_path))

        # make sure video is larger than minimum avi size
        statinfo = os.stat(video_path)
        self.assertTrue(statinfo.st_size > 8000)

        os.remove(video_path)
        os.remove(hdf5_path)

    def test_image_grab(self):
        img = dummy_recorder.next_frame()
        self.assertIsNotNone(img)

    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        dummy_recorder.close()


if __name__ == '__main__':

    suite = unittest.TestLoader().loadTestsFromTestCase(TestRecorder)
    unittest.TextTestRunner(verbosity=3).run(suite)