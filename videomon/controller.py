"""
controller.py

@author: derricw

Control layer for AVT video recorders. Allows for control of multiple
    cameras.

"""

import socket
import os
import subprocess
import datetime
import time
import sys
import logging

from zro import Proxy, RemoteObject

import record

BASE_DIR = os.path.expanduser("~/.videomon/")
DEFAULT_CONFIG_DIR = os.path.join(BASE_DIR, "config")
TEMP_IMG_FOLDER = os.path.join(BASE_DIR, "tmp")
DEFAULT_VIDEO_DIR = os.path.join(BASE_DIR, "videos")

for folder in [DEFAULT_VIDEO_DIR, TEMP_IMG_FOLDER, DEFAULT_CONFIG_DIR]:
    if not os.path.isdir(folder):
        os.makedirs(folder)


class Controller(RemoteObject):

    """
    Controls N video recorders.

    Parameters
    ----------
    port : int (optional)
        Reply port for remote control
    camera_ids : list (optional)
        A list of AVT camera ID's (str)

    Example
    -------

    >>> from controller import Controller

    >>> con = Controller()
    >>> con.add_recorder('50-0536873740')
    >>> con.start_display()
    >>> con.start_movie("C:/tmp/test.avi")

    >>> #record some video

    >>> con.stop_movie()
    >>> con.stop_display()
    >>> con.shutdown()

    """

    def __init__(self, port=10000, camera_ids=None):
        self.recorders = []
        self.port = port

        self.recording = False

        super(Controller, self).__init__(rep_port=port)

        if camera_ids:
            for cam_id in camera_ids:
                self.add_recorder(cam_id)

        self.clear_temp_img_folder()

    def add_recorder(self, camera_id, size=None, offset=None, fliplr=False,
                     sync="Dev1/0/0"):
        """
        Adds a recorder to the process.

        Each recorder instance is capable of displaying and saving a camera
            feed.

        Parameters
        ----------
        camera_id : str
            AVT ID for a camera.
        size : str
            Image size in WxH format
        offset : str
            Image offset in XxY format
        fliplr : bool
            Reverses image left-to-right

        Examples
        --------

        >>> cam.add_recorder("50-5012387391", size="640x480")

        """
        if isinstance(fliplr, str):
            fliplr = eval(fliplr)
        try:
            port = self.port + len(self.recorders) + 1
            self.recorders.append(RecorderProxy(cam_id=camera_id,
                                                port=port,
                                                size=size,
                                                offset=offset,
                                                fliplr=bool(fliplr),
                                                sync=sync))
        except Exception as e:
            logging.error("Error starting recorder: %s" % e)

    def remove_recorder(self, camera_id):
        """
        Not implemented yet.
        """
        raise NotImplementedError("remove_recorder isn't implemented yet.'")

    def start_display(self):
        """ Starts video display in opencv window.
        """
        for r in self.recorders:
            r.start_display()

    def stop_display(self):
        """ Close video display windows (camera is still running.)
        """
        for r in self.recorders:
            r.stop_display()

    def start_record(self, path=""):
        """ Begin a video recording for all streams.
        
        args:
            path (Optional[str]): path to output file.  A camera index will be
                appended to file paths. If no path is supplied, current timestamp
                will be used.
        """
        self.clear_temp_img_folder()
        if not path:
            dt = datetime.datetime.now()
            path = os.path.join(DEFAULT_VIDEO_DIR,
                                dt.strftime('%y%m%d%H%M%S'))
        for i, r in enumerate(self.recorders):
            new_path = os.path.splitext(path)[0]+"-%i.avi" % i
            r.start_record(new_path)
        self.recording = True

    def stop_record(self):
        """ Stop recording on all streams. """
        for r in self.recorders:
            r.stop_record()
        self.recording = False

    def run_forever(self):
        try:
            while 1:
                self._check_rep()
                time.sleep(0.001)
        except KeyboardInterrupt:
            self.shutdown()

    def clear_temp_img_folder(self):
        try:
            for img in os.listdir(TEMP_IMG_FOLDER):
                path = os.path.join(TEMP_IMG_FOLDER, img)
                os.remove(path)
        except WindowsError:
            logging.warning("Couldn't delete some temp image.  Clear folder manually.")

    def shutdown(self):
        """
        Shuts down recorders gracefully.
        """
        for r in self.recorders:
            r.stop_display()
            r.close()
        self._rep_sock.close()
        self.clear_temp_img_folder()
        logging.info("Controller shutting down...")

        sys.exit(0)


class RecorderProxy(object):
    """
    Handles recorder as subprocess.

    TODO: replace all the CLI crap at setup with ZRO function calls.

    """
    def __init__(self,
                 cam_id,
                 port=9001,
                 size=None,
                 offset=None,
                 fliplr=False,
                 sync="Dev1/0/0",
                 ):

        self.cam_id = cam_id
        self.port = port
        self.size = size
        self.offset = offset
        self.port = port
        self.fliplr = fliplr
        self.sync = sync

        self._setup_subprocess()

    def _setup_subprocess(self):
        exec_str = "python %s %s -p %s" % (record.__file__,
                                           self.cam_id,
                                           self.port,
                                           )
        if self.size:
            exec_str += " -s %s" % self.size
        if self.offset:
            exec_str += " -d %s" % self.offset
        if self.sync:
            exec_str += " -i %s" % self.sync
        if self.fliplr:
            exec_str += " --r"

        logging.info("Starting subprocess: {}".format(exec_str))
        self.sp = subprocess.Popen(exec_str.split())
        
        self.proxy = Proxy("localhost:{}".format(self.port),
                           timeout=30.0,
                           serialization='json')

    def stop_record(self):
        self.proxy.stop_record()

    def start_record(self, filename):
        self.proxy.start_record(filename)

    def start_display(self):
        self.proxy.start_display()

    def stop_display(self):
        self.proxy.stop_display()

    def get_frame(self):
        return self.proxy.next_frame()

    def close(self):
        self.proxy._closing = True

        t = time.clock()
        while time.clock()-t < 10:
            ret = self.sp.poll()
            if ret is not None:
                break
        self.sp.terminate()


if __name__ == '__main__':
    
    ## TODO: CLI
    import signal
    logging.basicConfig(level=logging.INFO,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    con = Controller()

    #con.add_recorder("0", sync="Dev2/0/0")
    #con.add_recorder("50-0536873740", "640x480", fliplr=True, sync="Dev2/1/0")

    time.sleep(3)

    #con.start_display()
    #con.start_record("C:/tmp/test_movie.avi")

    def exit(signal, frame):
        con.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, exit)

    con.run_forever()
