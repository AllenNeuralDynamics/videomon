"""
controller.py

@author: derricw

Control layer for AVT video recorders.  Should allow for control over multiple
    cameras.

"""

import socket
import os

from record import RecorderAVT


class Controller(object):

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

    def __init__(self, camera_ids=None):
        self.recorders = []

        self.setup_socket()

        if camera_ids:
            for cam_id in camera_ids:
                self.add_recorder(cam_id)

    def setup_socket(self):
        """
        Set up a communication socket so I can receive external commands.
            Like from, say, a tango device?

        This controller can receive commands from essentially any process
            capable of sending UDP data.

        """
        ip = '0.0.0.0'
        port = 10000

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((ip, port))
        self.sock.settimeout(0.0)

    def add_recorder(self, camera_id):
        """
        Adds a recorder to the process.

        Each recorder instance is capable of displaying and saving a camera
            feed.

        Parameters
        ----------
        camera_id : str
            AVT ID for a camera.

        Examples
        --------

        >>> cam.add_recorder("50-5012387391")

        """
        try:
            port = 10001 + len(self.recorders)
            self.recorders.append(RecorderAVT(cam_id=camera_id,
                                              port=port))
        except Exception as e:
            print("Error starting recorder: %s" % e)

    def remove_recorder(self, camera_id):
        pass

    def start_display(self):
        for r in self.recorders:
            r.start_display()

    def stop_display(self):
        for r in self.recorders:
            r.stop_display()

    def start_record(self, path):
        for i, r in enumerate(self.recorders):
            path = os.path.splitext(path)[0]+"-%i.avi" % i
            r.start_movie(path)

    def stop_record(self):
        for r in self.recorders:
            r.stop_movie()

    def run_forever(self):
        while 1:
            for r in self.recorders:
                r.next_frame()
            stop = self.check_udp()  # from tango device
            if stop:
                break

    def check_udp(self):
        """
        Checks for UDP control signals.

        0: Stop recording
        1<path>: Start recording to the specified path.
        2: Start displaying live feed
        3: Stop displaying live feed
        4: shutdown
        5<camera_id>: Add camera recorder.

        """
        try:
            data, addr = self.sock.recvfrom(128)
            print(data, addr)
            if data[0] == "0":
                self.stop_record()
            elif data[0] == "1":
                self.start_record(data[1:])
            elif data[0] == "2":
                self.start_display()
            elif data[0] == "3":
                self.stop_display()
            elif data[0] == "4":
                self.shutdown()
                return 1
            elif data[0] == "5":
                self.add_recorder(data[1:])
            else:
                print("Command not understood: %s" % data)
        except socket.error:
            pass  # don't care about non-blocking socket errors
        return None

    def shutdown(self):
        for r in self.recorders:
            r.stop_display()
            r.close()  # gives weird vimba error but doesn't cause a problem?


if __name__ == '__main__':
    con = Controller()

    con.run_forever()

    con.shutdown()
