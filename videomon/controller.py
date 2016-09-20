"""
controller.py

@author: derricw

Control layer for AVT video recorders. Allows for control over multiple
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

## TODO: Linux support
DEFAULT_VIDEO_DIR = "C:/videomon/videos"
TEMP_IMG_FOLDER = "C:/videomon/temp"  #duplicated in record.py FIX
for folder in [DEFAULT_VIDEO_DIR, TEMP_IMG_FOLDER]:
    if not os.path.isdir(folder):
        os.makedirs(folder)


class Controller(RemoteObject):

    """
    Controls N video recorders.

    Parameters
    ----------
    camera_ids : list
        A list of AVT camera ID's (str)

    Example
    -------

    >>> from controller import Controller

    >>> con = Controller(['50-0536873740'])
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

        #self.setup_socket()
        super(Controller, self).__init__(rep_port=port)

        if camera_ids:
            for cam_id in camera_ids:
                self.add_recorder(cam_id)

        self.clear_temp_img_folder()

    # def setup_socket(self):
    #     """
    #     Set up a communication socket so I can receive external commands.
    #         Like from, say, a tango device?

    #     This controller can receive commands from essentially any process
    #         capable of sending UDP data.

    #     """
    #     ip = '0.0.0.0'
    #     port = self.port

    #     self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    #     self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    #     self.sock.bind((ip, port))
    #     self.sock.settimeout(0.0)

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

        >>> cam.add_recorder("50-5012387391")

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
            #wait for recorder to finish
            #self._wait_for_completion(120)
        except Exception as e:
            logging.error("Error starting recorder: %s" % e)

    def remove_recorder(self, camera_id):
        pass

    def start_display(self):
        for r in self.recorders:
            r.start_display()

    def stop_display(self):
        for r in self.recorders:
            r.stop_display()

    def start_record(self, path=""):
        self.clear_temp_img_folder()
        if not path:
            dt = datetime.datetime.now()
            path = os.path.join(DEFAULT_VIDEO_DIR,
                                dt.strftime('%y%m%d%H%M%S'))
        for i, r in enumerate(self.recorders):
            new_path = os.path.splitext(path)[0]+"-%i.avi" % i
            r.start_record(new_path)

    def stop_record(self):
        #tell them to stop
        for r in self.recorders:
            r.stop_record()
        #wait on them to finish
        #for r in self.recorders:
        #    self._wait_for_completion(120)
        #self.sock.sendto("#", ("localhost", 9999))

    def run_forever(self):
        #self.sock.sendto("#", ('localhost', 9999))  # send ready signal if tango device is listening
        try:
            while 1:
                #stop = self.check_udp()  # from tango device
                # if stop:
                #     self.shutdown()
                self._check_rep()
                time.sleep(0.001)
        except KeyboardInterrupt:
            self.shutdown()

    # def check_udp(self):
    #     """
    #     Checks for UDP control signals.

    #     TODO: replace this with ZRO because it is ghetto as fuck

    #     0: Stop recording
    #     1<path>: Start recording to the specified path.
    #     2: Start displaying live feed
    #     3: Stop displaying live feed
    #     4: shutdown
    #     5<camera_id>: Add camera recorder.

    #     """
    #     try:
    #         data, addr = self.sock.recvfrom(128)
    #         print(data, addr)
    #         if data[0] == "0":
    #             self.stop_record()
    #         elif data[0] == "1":
    #             self.start_record(data[1:])
    #         elif data[0] == "2":
    #             self.start_display()
    #         elif data[0] == "3":
    #             self.stop_display()
    #         elif data[0] == "4":
    #             self.shutdown()
    #             return 1
    #         elif data[0] == "5":
    #             recorder_str = data[1:]
    #             recorder_list = recorder_str.split(" ")
    #             self.add_recorder(*recorder_list)
    #             #send response to tango device if it is listening
    #             self.sock.sendto("#", ('localhost', 9999))
    #         else:
    #             logging.error("Command not understood by controller: %s" % data)
    #     except socket.error:
    #         pass  # don't care about non-blocking socket errors
    #     return None

    # def _wait_for_completion(self, seconds):
    #     for i in range(seconds):
    #         try:
    #             data, addr = self.sock.recvfrom(128)
    #             if data[0] == "#":
    #                 logging.info("controller -> work complete!")
    #                 return
    #             else:
    #                 raise socket.error("no response...")
    #         except socket.error:
    #             time.sleep(1)
    #     logging.error("controller -> work timed out!")  #fix: should be raise?

    def clear_temp_img_folder(self):
        try:
            for img in os.listdir(TEMP_IMG_FOLDER):
                path = os.path.join(TEMP_IMG_FOLDER, img)
                os.remove(path)
        except WindowsError:
            logging.warning("Couldn't delete some temp image.  Clear folder manually.")

    def shutdown(self):
        for r in self.recorders:
            r.stop_display()
            r.close()
        self.clear_temp_img_folder()
        logging.info("Controller shutting down...")
        # self.sock.shutdown(1)
        # self.sock.close()
        sys.exit(0)


class RecorderProxy(object):
    """
    Fake recorder.  Just sets up a recording subprocess and controls it with
        UDP.

    TODO: replace UDP with something not stupid.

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
        
        #self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.proxy = Proxy("localhost:{}".format(self.port),
                           timeout=20.0,
                           serialization='json')

    def stop_record(self):
        #self.sock.sendto("0", ("localhost", self.port))
        self.proxy.stop_record()

    def start_record(self, filename):
        #self.sock.sendto("1%s" % filename, ("localhost", self.port))
        self.proxy.start_record(filename)

    def start_display(self):
        #self.sock.sendto("2", ("localhost", self.port))
        self.proxy.start_display()

    def stop_display(self):
        #self.sock.sendto("3", ("localhost", self.port))
        self.proxy.stop_display()

    def close(self):
        #self.sock.sendto("4", ("localhost", self.port))
        self.proxy._closing = True

        #self.sp.wait() # can't timeout so we hack one in instead
        t = time.clock()
        while time.clock()-t < 10:
            ret = self.sp.poll()
            if ret is not None:
                break
        self.sp.terminate()

        # self.sock.shutdown(1)
        # self.sock.close()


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
