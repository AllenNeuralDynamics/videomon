"""
video_device.py

Allen Institute for Brain Science

created on 22 Oct 2014

@author: derricw

Tango device for controlling video recorders.

"""

import time
import socket
import subprocess
import os
import logging
from shutil import copyfile

from PyTango.server import server_run
from PyTango.server import Device, DeviceMeta
from PyTango.server import attribute, command
from PyTango import DevState, AttrWriteType
import PyTango

from videomon.controller import Controller


class VideoDevice(Device):

    """
    Tango Video monitoring device class.

    Parameters
    ----------
    None

    Examples
    --------

    >>> from PyTango.server import server_run
    >>> server_run((VideoDevice,))

    """

    __metaclass__ = DeviceMeta

    time = attribute()  # read only is default

    error_handler = attribute(
        dtype=str,
        access=AttrWriteType.READ_WRITE,
        )

    camera_list = attribute(
        dtype=str,
        access=AttrWriteType.READ,
        )

    delete_on_copy = attribute(
        dtype=bool,
        access=AttrWriteType.READ_WRITE,
        )

    is_recording = attribute(
        dtype=bool,
        access=AttrWriteType.READ,
        )

    is_display = attribute(
        dtype=bool,
        access=AttrWriteType.READ,
        )

    controller_started = attribute(
        dtype=bool,
        access=AttrWriteType.READ,
        )

#------------------------------------------------------------------------------
# INIT
#------------------------------------------------------------------------------

    def init_device(self):
        """
        Device constructor.  Automatically run by Tango upon device export.
        """
        self.set_state(DevState.ON)
        self.set_status("READY")
        self.attr_error_handler = ""
        self.attr_delete_on_copy = False

        self._controller = None

        self.attr_is_recording = False
        self.attr_is_display = False
        self.attr_controller_started = False

        self.video_paths = []

        self.cameras = []

        print("Device initialized...")

#------------------------------------------------------------------------------
# Attribute R/W
#------------------------------------------------------------------------------

    def read_time(self):
        return time.time()

    def read_error_handler(self):
        return self.attr_error_handler

    def write_error_handler(self, data):
        self.attr_error_handler = data

    def read_delete_on_copy(self):
        return self.attr_delete_on_copy

    def write_delete_on_copy(self, data):
        self.attr_delete_on_copy = data

    def read_is_recording(self):
        return self.attr_is_recording

    def read_is_display(self):
        return self.attr_is_display

    def read_controller_started(self):
        return self.attr_controller_started

    def read_camera_list(self):
        return str(self.cameras)

#------------------------------------------------------------------------------
# Commands
#------------------------------------------------------------------------------

    @command(dtype_in=str, dtype_out=str)
    def echo(self, data):
        """
        For testing. Just echos whatever string you send.
        """
        return data

    @command(dtype_in=str, dtype_out=None)
    def throw(self, msg):
        print("Raising exception:", msg)
        #Send to error handler or sequencing engine

    @command(dtype_in=None, dtype_out=None)
    def start_controller(self):
        """
        Starts a camera controller instance.  A controller can have multiple
            recorders.
        """
        logging.info("Starting controller...")
        self._start_controller()

    @command(dtype_in=None, dtype_out=None)
    def kill_controller(self):
        """
        Kills the camera controller.
        """
        logging.info("Killing controller...")
        self._kill_controller()
        self.cameras = []

    @command(dtype_in=None, dtype_out=None)
    def start_display(self):
        """
        Starts the display.
        """
        self._start_display()

    @command(dtype_in=None, dtype_out=None)
    def stop_display(self):
        """
        Starts the display.
        """
        self._stop_display()

    @command(dtype_in=str, dtype_out=None)
    def start_recording(self, path):
        """
        Starts recording the specified path.  If there are multiple recorders,
            an index (-N) is appended to the file name.
        """
        self._start_recording(path)

        ##TODO: Think of a better way to do this.  Changing the path provided
        # isn't awesome.

        #SAVE H5 AND AVI FOR NOW. PROBABLY ONLY NEED ONE OF THEM
        self.video_paths = [os.path.splitext(path)[0]+"-%i.avi" % i for
                            i in range(len(self.cameras))]
        self.video_paths.extend([os.path.splitext(path)[0]+"-%i.h5" % i for
                                 i in range(len(self.cameras))])


    @command(dtype_in=None, dtype_out=None)
    def stop_recording(self):
        """
        Stops the current recording.
        """
        self._stop_recording()

    @command(dtype_in=str, dtype_out=None)
    def add_recorder(self, cam_id):
        """
        Adds a recorder to the controller.

        cam_id : str
            Format is <cam_id> <size> <offset> <fliplr>

        """
        if cam_id in self.cameras:
            logging.info("Camera already exists: %s" % cam_id)
            return
        else:
            self._add_recorder(cam_id)
            self.cameras.append(cam_id)

    @command(dtype_in=str, dtype_out=None)
    def load_config(self, config_path):
        """
        Loads a configuration file.  Config file is a text file with this
            format:

        <cam_id 1> <size 1> <offset 1> <fliplr 1>
        <cam_id 2> <size 2> <offset 2> <fliplr 2>
        ...
        ...
        TODO: get rid of this in favor of yaml or something
        """
        recorder_list = []
        with open(config_path, 'r') as f:
            recorder_list = f.readlines()
        logging.info("Config_loaded: %s" % recorder_list)
        for recorder in recorder_list:
            recorder = recorder.split(" ")[0] # old style config
            self.add_recorder(recorder)
            time.sleep(0.2)

    @command(dtype_in=str, dtype_out=None)
    def copy_dataset(self, folder):
        """
        Copy a dataset to a specified folder.
        """
        movies = self.video_paths
        if movies:
            for movie in movies:
                fname = os.path.basename(movie)
                dest_path = os.path.join(folder, fname)
                logging.info('Copying dataset:\n %s -> %s' % (movie, dest_path))
                copyfile(movie, dest_path)
                logging.info("... Finished")
                if self.attr_delete_on_copy:
                    os.remove(movie)
                    logging.info("*** Local copy removed ***")

    @command(dtype_in=PyTango.DevVarStringArray, dtype_out=None)
    def copy_arbitrary_file(self, path_tuple):
        """
        Copy an arbitrary file to a specified path.

        (source, destination)

        """
        source, destination = path_tuple
        logging.info('Copying dataset:\n %s -> %s' % (source, destination))
        copyfile(source, destination)
        logging.info("... Finished!")
        if self.attr_delete_on_copy:
            os.remove(source)
            logging.info("*** Local copy removed ***")

#------------------------------------------------------------------------------
# Methods
#------------------------------------------------------------------------------

    def _start_controller(self):
        """
        Starts the camera controller.
        """
        if self._controller:
            self._kill_controller()
        self._controller = Controller()

    def _kill_controller(self):
        """
        Kills the current controller instance.
        """
        if self._controller:
            try:
                self._controller.shutdown()
            except SystemExit:
                pass
        self._controller = None

    def _start_display(self):
        """
        Starts the display.
        """
        if self._controller:
            self._controller.start_display()
        else:
            logging.warning("Failed to start display: Start a controller first.")

    def _stop_display(self):
        """
        Stops the display.
        """
        if self._controller:
            self._controller.stop_display()
        else:
            logging.warning("Failed to stop display: Start a controller first.")

    def _start_recording(self, path):
        """
        Starts a recording.
        """
        if self._controller:
            self._controller.start_record(path)
        else:
            logging.warning("Failed to start recording: Start a controller first.")

    def _stop_recording(self):
        """
        Stops recording.
        """
        if self._controller:
            self._controller.stop_record()
            logging.info("Stopped recording.")
        else:
            logging.warning("Failed to stop recording: Start a controller first.")

    def _add_recorder(self, cam_id):
        """
        Adds a camera to the recorder.
        """
        if self._controller:
            self._controller.add_recorder(cam_id)
            logging.info("Added recorder: {}".format(cam_id))
        else:
            logging.warning("Failed to add recorder {}: Start a controller first.".format(cam_id))



if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    server_run((VideoDevice,))
