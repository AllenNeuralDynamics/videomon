"""

record.py

@author: derricw

Recording layer for AVT video recording.  Allows recording and displaying feed
    from a single AVT camera.

"""
from __future__ import print_function
import time
import os
import socket
import subprocess

import cv2
import h5py
import numpy as np
from tifffile import imsave

from toolbox.Cameras.avt import Camera, LiveMode
from toolbox.misc.timer import timeit
import video_writer


class RecorderAVT(object):
    """
    Simple recorder object.  Uses an AVT camera instance to create movies and
        record frame intervals.
    """

    def __init__(self, index=0, cam_id="", size=(640, 480), offset=(0, 0),
                 port=10001):

        self.index = index
        self.cam_id = cam_id
        self.size = size
        self.offset = offset
        self.port = port

        #get a Camera
        if cam_id:
            self.cam = Camera(cam_id=cam_id, verbose=True)
        else:
            self.cam = Camera(index, verbose=True)

        #setup the Camera
        self._setup_camera()

        #setup the file output
        self.output_movie = None

        #setup display window
        self.display = None

    def _setup_camera(self):
        self.cam.setProperty("Width", self.size[0])
        self.cam.setProperty("Height", self.size[1])
        self.cam.setProperty("OffsetX", self.offset[0])
        self.cam.setProperty("OffsetY", self.offset[1])
        self.cam.setProperty("PixelFormat", "Mono8")

        #setup IO?
        self.cam.setProperty("SyncOutSelector", 'SyncOut1')
        self.cam.setProperty("SyncOutSource", "GPO")

    def start_movie(self, path):
        print("PATH:", path)
        if self.output_movie:
            self.stop_movie()
        temp_path = os.path.splitext(path)[0]
        print("TEMP PATH:", temp_path)
        self.output_movie = MovieFileProxy(temp_path=temp_path,
                                           destination=path,
                                           port=self.port)

        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "Exposing")

    def stop_movie(self):
        self.output_movie.close()
        self.output_movie = None

        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "GPO")

    def start_display(self):
        if not self.display:
            self.display = [cv2.namedWindow(self.cam_id)]

    def stop_display(self):
        cv2.destroyWindow(self.cam_id)
        self.display = None

    #@timeit
    def next_frame(self):
        frame = self.cam.getImage()
        if frame is not None:
            if self.output_movie:
                self.output_movie.add_frame(frame)
            if self.display:
                cv2.imshow(self.cam_id, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    return False
        return frame

    def close(self):
        self.cam.release()
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_movie()


class MovieFileProxy(object):
    """
    Fake movie file.  Just saves tifs in this process but starts an AVI
        writer in another process.
    """
    def __init__(self, temp_path, destination, port=10001):
        
        self.temp_path = temp_path
        self.destination = destination
        self.port = port
        self.frame = 0

        self._setup_subprocess()

    def _setup_subprocess(self):
        exec_str = "python %s %s %s -p %s" % (video_writer.__file__,
                                              self.temp_path,
                                              self.destination,
                                              self.port)
        print(exec_str)
        self.sp = subprocess.Popen(exec_str.split())
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def add_frame(self, frame):
        img_path = "%s%i.tif" % (self.temp_path, self.frame)
        imsave(img_path, frame)
        self.frame += 1

    def close(self):
        self.sock.sendto(str(self.frame), ("localhost", self.port))
        self.sp.wait()


def main():
    r = RecorderAVT(index=0,
                    cam_id="50-0536873740",
                    size=(640, 480),
                    offset=(0, 0),
                    )

    #r.start_display()

    r.start_movie("C:/tmp/test.avi")

    for i in range(5000):
        r.next_frame()

    #r.stop_display()

    r.stop_movie()

    r.close()


if __name__ == '__main__':
    main()
