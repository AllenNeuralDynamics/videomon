# -*- coding: utf-8 -*-
"""
Created on Mon Apr 11 11:45:53 2016

@author: derricw

Simply scans for AVT cameras and creates a recorder process for each.
"""
import sys
import os
from videomon.controller import Controller

con = Controller()

NO_OF_CAMS = 1

os.chdir("..")
print os.getcwd()

for camera in range(NO_OF_CAMS):
    con.add_recorder("dummy")

con.start_display()

import signal
def exit(signal, frame):
    con.shutdown()
    sys.exit(0)

signal.signal(signal.SIGINT, exit)

con.run_forever()