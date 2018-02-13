"""
test_controller.py

"""
import time
import os
import subprocess

import pytest
from zro import Proxy

class TestController():

    def test_recorder_proxy(self):
        from videomon.controller import RecorderProxy

        rp = RecorderProxy(cam_id="dummy",
                           port=10001)
        
        rp.start_display()
        time.sleep(1.0)
        rp.stop_display()

        p = Proxy("localhost:{}".format(rp.port))
        frame = p.next_frame()
        assert frame is not None

        rp.close()

    def test_controller(self):
        from videomon.controller import Controller
        con = Controller()
        con.add_recorder("dummy")
        con.start_display()
        time.sleep(1.0)
        con.stop_display()
        with pytest.raises(SystemExit):
            con.shutdown()


