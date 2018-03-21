"""
test_remote.py

"""
import pytest
from videomon.remote.zro_controller import VideoDevice

class TestRemote():

    def test_wse2_req(self):
        """ tests to make sure the wse2 requirements are met """
        vd = VideoDevice(dummy=True)
        pi = vd.platform_info
        assert "version" in pi
        assert hasattr(vd, "get_state")
        with pytest.raises(SystemExit):
            vd.close()