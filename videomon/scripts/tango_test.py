from PyTango import *
import time


dp = DeviceProxy("video_device/VideoDevice/test")

dp.set_timeout_millis(30000)

dp.start_controller()

dp.load_config(r"C:\tmp\cam_conf.cfg")

dp.start_display()

time.sleep(5)

dp.stop_display()

dp.kill_controller()
