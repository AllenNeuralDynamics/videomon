# -*- coding: utf-8 -*-
"""
Created on Mon Apr 11 11:45:53 2016

@author: derricw
"""
import sys
from videomon.controller import Controller

from toolbox.Cameras.avt import get_cameras

con = Controller()

for camera in get_cameras():
    con.add_recorder(camera)
con.add_recorder(0)

con.start_display()

import signal
def exit(signal, frame):
    con.shutdown()
    sys.exit(0)

signal.signal(signal.SIGINT, exit)

con.run_forever()