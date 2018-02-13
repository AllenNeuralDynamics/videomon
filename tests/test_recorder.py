"""
test_recorder.py

Tests to ensure that a recorder instance can display and record movies.

Uses a "RecorderDummy" instance.

"""
import pytest
import time
import os

from videomon.record import RecorderDummy

@pytest.fixture(scope="module")
def recorder():
    return RecorderDummy(path="../videomon/res/stereo_grasshopper.jpg")

class TestRecorder():

    def test_display(self, recorder):
        recorder.start_display()
        for i in range(50):
            recorder.next_frame()
            time.sleep(0.033)
        recorder.stop_display()

    def test_movie_recording(self, tmpdir, recorder):
        video_path = str(tmpdir) + "test_video.avi"
        recorder.start_record(video_path)
        t = time.clock()
        recorder.reset_frame_clock()
        while (time.clock() - t) < 2.0:
            recorder.next_frame()
        recorder.stop_record()

        # check to make sure video and hdf5 was created
        hdf5_path = video_path.replace(".avi", ".h5")
        assert os.path.isfile(video_path) is True
        assert os.path.isfile(hdf5_path) is True

        # make sure video is larger than minimum avi size
        statinfo = os.stat(video_path)
        assert statinfo.st_size > 8000

        os.remove(video_path)
        os.remove(hdf5_path)

    def test_image_grab(self, recorder):
        img = recorder.next_frame()
        assert img is not None

