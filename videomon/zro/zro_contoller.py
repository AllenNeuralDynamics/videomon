# -*- coding: utf-8 -*-
"""
Created on Fri Oct 09 15:54:07 2015

@author: svc_flex4
"""

from zro import RemoteObject
from videomon.controller import Controller

class VideoDevice(RemoteObject):
    def __init__(self, rep_port=5000):
        super(VideoDevice, self).__init__(rep_port=rep_port)
        
        self._controller = Controller()
        self.update_interval = 500
        
    def add_camera(self, camera_id, size=None, offset=None, fliplr=False):
        self._controller.add_recorder(camera_id, size, offset, fliplr)
        
    def start_display(self):
        self._controller.start_display()
        
    def stop_display(self):
        self._controller.stop_display()
        
    def start_record(self, path=""):
        self._controller.start_record(path)
        
    def stop_record(self):
        self._controller.stop_record()
        
    def shutdown(self):
        self._controller.shutdown()
        
    def _onclose(self):
        try:
            self.shutdown()
        except SystemExit:
            pass
        
    def _onupdate(self):
        self._controller.check_udp()
        
if __name__ == "__main__":
    vd = VideoDevice(5000)
    vd.run_forever()
        
        
