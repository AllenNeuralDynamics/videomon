"""
test_controller.py

"""
import unittest
import time
import os
import subprocess


class TestController(unittest.TestCase):

    def test_recorder_proxy(self):
        from videomon.controller import RecorderProxy

        rp = RecorderProxy(cam_id="dummy",
                           port=10001)
        
        rp.start_display()
        time.sleep(5.0)
        rp.stop_display()

        from zro import Proxy
        p = Proxy("localhost:{}".format(rp.port))
        frame = p.next_frame()
        self.assertIsNotNone(frame)

        rp.close()

    def test_controller(self):
        from videomon.controller import Controller
        con = Controller()
        con.add_recorder("dummy")
        con.start_display()
        time.sleep(5.0)
        con.stop_display()
        self.assertRaises(con.shutdown(), SystemExit)

    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        pass


if __name__ == '__main__':

    suite = unittest.TestLoader().loadTestsFromTestCase(TestController)
    unittest.TextTestRunner(verbosity=3).run(suite)