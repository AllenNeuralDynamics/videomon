"""
controller.py

@author: derricw

Control layer for AVT video recorders.  Should allow for control over multiple
    cameras.

"""

import socket

from record import RecorderAVT


class Controller(object):
    """

    """

    def __init__(self, camera_ids=None):
        self.recorders = []

        self.setup_socket()

    def setup_socket(self):
        #Set up IP to listen for connection...
        ip = '0.0.0.0'
        port = 10000

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((ip, port))
        self.sock.settimeout(0.0)

    def add_recorder(self, camera_id):
        try:
            self.recorders.append(RecorderAVT(cam_id=camera_id))
        except Exception as e:
            print e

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
            stop = self.check_udp()
            if stop:
                break

    def check_udp(self):
        #print("Checking UDP")
        try:
            data, addr = self.sock.recvfrom(128)
            print data, addr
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
        except Exception, e:
            pass
        return None

    def shutdown(self):
        for r in self.recorders:
            r.stop_display()
            r.close()  # gives weird vimba error but doesn't cause a problem?


if __name__ == '__main__':
    con = Controller()

    con.run_forever()

    con.shutdown()
