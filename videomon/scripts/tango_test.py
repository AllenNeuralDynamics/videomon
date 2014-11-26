from PyTango import *
import time


dp = DeviceProxy("video_device/VideoDevice/test")

dp.start_controller()

dp.add_recorder("50-0536873380")

dp.start_display()

time.sleep(5)

dp.stop_display()

dp.kill_controller()
