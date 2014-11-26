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

    def __init__(self, index=0, cam_id="", size=(640, 480), offset=(0, 0)):

        self.index = index
        self.cam_id = cam_id
        self.size = size
        self.offset = offset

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

    def start_movie(self, path):
        if self.output_movie:
            self.stop_movie()
        folder = os.path.dirname(path)
        filename = os.path.basename(path)
        prefix = os.path.splitext(filename)[0]
        self.output_movie = MovieFileProxy(folder=folder,
                                           prefix=prefix,
                                           destination=path)

    def stop_movie(self):
        self.output_movie.close()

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
    def __init__(self, folder, prefix, destination):
        
        self.folder = folder
        self.prefix = prefix
        self.destination = destination
        self.frame = 0

        self._setup_subprocess()

    def _setup_subprocess(self):

        exec_str = "python %s" % (video_writer.__file__)
        print(exec_str)

    def add_frame(self, frame):
        img_path = "%s/%s%i.tif" % (self.folder, self.prefix, self.frame)
        imsave(img_path, frame)
        self.frame += 1

    def close(self):
        pass


def main():
    r = RecorderAVT(index=0,
                    cam_id="50-0536873380",
                    size=(640, 480),
                    offset=(0, 0),
                    )

    r.start_display()

    r.start_movie("C:/tmp/test.avi")

    for i in range(60):
        r.next_frame()

    r.stop_display()

    r.stop_movie()

    r.close()


if __name__ == '__main__':
    main()
