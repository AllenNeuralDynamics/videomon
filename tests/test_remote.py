"""
test_remote.py
"""
import sys
import pytest
from videomon.remote.zro_controller import VideoDevice, main

class TestRemote():

    def test_wse2_req(self, tmpdir):
        """ tests to make sure the wse2 requirements are met """
        output_file = str(tmpdir) + "test.avi"
        vd = VideoDevice(dummy=True)

        vd.add_camera("derp_camera")
        vd.start_display()
        vd.start_record(output_file)
        recording_state = vd.get_state()
        vd.stop_record()
        idle_state = vd.get_state()
        assert recording_state != idle_state

        vd.stop_display()

        actual_file_path = output_file.replace(".avi", "-0.avi")
        dest_file_path = actual_file_path.replace(".avi", "_copy.avi")
        vd.delete_on_copy = True
        vd.copy_arbitrary_file(actual_file_path, dest_file_path)

        pi = vd.platform_info
        assert "version" in pi
        with pytest.raises(SystemExit):
            vd.close()

    def test_main(self, mocker):
        with mocker.patch("videomon.remote.zro_controller.VideoDevice"):
            with mocker.patch("toolbox.Cameras.avt.get_cameras"):
                main()