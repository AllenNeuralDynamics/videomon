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

from toolbox.misc.timer import timeit
import video_writer


class BaseRecorder(object):
    """
    Generic Recorder.
    """
    def __init__(self, *args, **kwargs):
        #setup the Camera
        self._setup_camera()

        #setup the IO
        self._setup_sync()

        #setup the file output
        self.output_movie = None

        #setup display window
        self.display = None

        #track framecount
        self.framecount = 0

        #track frametimes
        self.frametimes = []

    def setup_camera(self):
        """
        This method to be overwritten by extending classes.
        """
        pass

    def start_movie(self, path):
        print("PATH:", path)
        if self.output_movie:
            self.stop_movie()
        temp_path = os.path.splitext(path)[0]
        print("TEMP PATH:", temp_path)
        self.output_movie = MovieFileProxy(temp_path=temp_path,
                                           destination=path,
                                           port=self.port)
        self._start_sync()

    def stop_movie(self):
        self.output_movie.close()
        self.output_movie = None

        self._stop_sync()

    def _stop_sync(self):
        """
        This method to be overwritten by extending class.
        """
        pass

    def _start_sync(self):
        """
        This method to be overwritten by extending class.
        """
        pass

    def _clear_sync(self):
        """
        This method to be overwritten by extending class.
        """
        pass

    def start_display(self):
        if not self.display:
            self.display = [cv2.namedWindow(self.cam_id)]

    def stop_display(self):
        cv2.destroyWindow(self.cam_id)
        self.display = None

    def close(self):
        self.cam.release()
        self._clear_sync()
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_movie()


class RecorderAVT(BaseRecorder):
    """
    Simple recorder object.  Uses an AVT camera instance to create movies and
        record frame intervals.

    Parameters
    ----------
    index : int
        Camera index.  0 is first camera listed by AVT API.
    cam_id : str
        Camera ID string.
    size : tuple
        Image size as (width, height)
    offset : tuple
        Image offset as (x, y)
    port : int
        Port to use for communicating with video writer process.

    Examples
    --------

    >>> rec = RecorderAVT(cam_id="50-12345678", size=(640,480))
    >>> rec.start_movie("C:/test.avi")
    >>> for i in range(120):
    ...     rec.next_frame()
    >>> rec.stop_movie()
    >>> rec.close()

    """

    def __init__(self,
                 index=0,
                 cam_id="",
                 size=None,
                 offset=None,
                 port=10001):

        self.index = index
        self.cam_id = cam_id
        self.size = size
        self.offset = offset
        self.port = port

        super(RecorderAVT, self).__init__()

    def _setup_camera(self):
        #get a Camera
        from toolbox.Cameras.avt import Camera
        if self.cam_id:
            self.cam = Camera(cam_id=self.cam_id, verbose=True)
        else:
            self.cam = Camera(self.index, verbose=True)

        if self.size:
            if self.size[0]:
                self.cam.setProperty("Width", self.size[0])
            if self.size[1]:
                self.cam.setProperty("Height", self.size[1])
        if self.offset:
            self.cam.setProperty("OffsetX", self.offset[0])
            self.cam.setProperty("OffsetY", self.offset[1])
        self.cam.setProperty("PixelFormat", "Mono8")

        #queue the first frame
        #self.cam.queueFrame()

    def _setup_sync(self):
        #setup IO?
        self.cam.setProperty("SyncOutSelector", 'SyncOut1')
        self.cam.setProperty("SyncOutSource", "GPO")

    def _start_sync(self):
        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "Exposing")

    def _stop_sync(self):
        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "GPO")

    def _clear_sync(self):
        pass

    #@timeit
    def next_frame(self):
        # self.cam.retrieveFrame(100)
        # self.cam.queueFrame()
        # frame = self.cam.frame_to_ndarray()
        frame = self.cam.getImage(100)

        self.frametimes.append(time.clock())
        if frame is not None:
            if self.output_movie:
                self.output_movie.add_frame(frame)
            if self.display:
                cv2.imshow(self.cam_id, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    return False
            self.framecount += 1
        return frame


class RecorderWebcam(BaseRecorder):
    """

    """
    def __init__(self,
                 index=0,
                 size=None,
                 port=10001):

        self.index = index
        self.size = size
        self.port = port

        super(RecorderWebcam, self).__init__()

    def _setup_camera(self):
        from toolbox.Cameras.webcam import Camera
        self.cam = Camera(self.index, verbose=True)
        self.cam.queueFrame()

    def _setup_sync(self):
        #from toolbox.IO.nidaq import DigitalOutput
        ## TODO: Don't hardcode this
        #self.do = DigitalOutput('Dev1', 0)
        pass

    def _start_sync(self):
        pass
        #self.do.start()

    def _stop_sync(self):
        pass

    def _clear_sync(self):
        pass
        #self.do.clear()

    def next_frame(self):
        frame = self.cam.retrieveFrame()
        self.cam.queueFrame()

        self.frametimes.append(time.clock())
        if frame is not None:
            if self.output_movie:
                self.output_movie.add_frame(frame)
            if self.display:
                cv2.imshow(self.cam_id, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    return False
            self.framecount += 1
        return frame


class MovieFileProxy(object):
    """

    Fake movie file.  Just saves tifs in this process but starts an AVI
        writer in another process.

    This technique is necessary because for some reason writing AVI files is
        expensive and I can't do it in the same process as I'm aquiring
        camera images without dropping frames.

    Parameters
    ----------
    temp_path : str
        Temporary path for movie frames.
    destination : str
        Destination path for output movie file.
    port : int
        Socket UDP port for communicating with the subprocess.  We use this
        instead of signals because we want to send the video writer the final
        frame number so it knows when to stop.

    Examples
    --------
    >>> mfp = MovieFileProxy("C:/tmp/test", "C:/output/test.avi, port=10001)
    >>> for i in range(120):
    ...     mfp.add_frame(frame)
    >>> mfp.close()

    """
    def __init__(self, temp_path, destination, port=10001):

        self.temp_path = temp_path
        self.destination = destination
        self.port = port
        self.frame = 0

        self._setup_subprocess()

    def _setup_subprocess(self):
        exec_str = "python %s %s %s -p %s -d" % (video_writer.__file__,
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


if __name__ == '__main__':

    import argparse
    import signal
    import sys

    parser = argparse.ArgumentParser()
    parser.add_argument("camera_id", type=str,
                        help="Camera ID")
    parser.add_argument("output_path", type=str,
                        help="Output path for avi.", default="")
    parser.add_argument("-s", "--size", type=str,
                        help="Size of image WxH format", default="")
    parser.add_argument("-d", "--offset", type=str,
                        help="Offset of camera chip, WxH format.", default="")

    args = parser.parse_args()

    if args.size:
        w, h = args.size.lower().split("x")
        size = (int(w), int(h))
    else:
        size = None

    if args.offset:
        x, y = args.offset.lower().split("x")
        offset = (int(x), int(y))
    else:
        offset = None

    # recorder = RecorderAVT(cam_id=args.camera_id,
    #                        size=size,
    #                        offset=offset,)

    recorder = RecorderWebcam(index=args.camera_id)

    def exit(signal, frame):
        recorder.stop_movie()
        recorder.close()
        print("FPS: %f" % (1.0/np.mean(np.diff(recorder.frametimes))))
        sys.exit(0)

    signal.signal(signal.SIGINT, exit)

    if args.output_path:
        recorder.start_movie(args.output_path)

    while 1:
        recorder.next_frame()
