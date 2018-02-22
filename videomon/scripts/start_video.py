# -*- coding: utf-8 -*-
"""
Created on Mon Apr 11 11:45:53 2016

@author: derricw

Simply scans for AVT cameras and creates a recorder process for each.
"""
import sys
from videomon.controller import Controller

from toolbox.Cameras.avt import get_cameras


def main():
    con = Controller()

    for camera in get_cameras():
        con.add_recorder(camera)

    con.start_display()

    import signal
    def exit(signal, frame):
        con.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, exit)

    con.run_forever()

if __name__ == "__main__":
    main()