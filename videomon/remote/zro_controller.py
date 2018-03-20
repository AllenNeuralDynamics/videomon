# -*- coding: utf-8 -*-
"""
Created on Fri Oct 09 15:54:07 2015

@author: derricw

ZRO Video monitoring control device.

TODO: Now that Controller is a remote object, this isn't really
    necessary.  The extra functionality that this adds could/should
    be rolled into the `Controller` class.

"""
import logging
import argparse
import os
from shutil import copyfile
from zro import RemoteObject
from videomon.controller import Controller
from videomon import __version__

class VideoDevice(RemoteObject):
    def __init__(self, rep_port=5000, dummy=False):
        self._controller = None
        self.dummy = dummy
        super(VideoDevice, self).__init__(rep_port=rep_port)

    def init(self):
        self.start_controller()
        #self.update_interval = 500
        self.delete_on_copy = True

    def start_controller(self):
        if self._controller:
            self.shutdown()
        self._controller = Controller()
        logging.info("Controller started.")
        
    def add_camera(self, camera_id, size=None, offset=None, fliplr=False,
                   device="Dev1/0/0"):
        if not self.dummy:
            self._controller.add_recorder(camera_id, size, offset, bool(fliplr),
                                        device)
        else:
            logging.info("Dummy controller added a camera: {}".format(camera_id))
        
    def start_display(self):
        self._controller.start_display()
        
    def stop_display(self):
        self._controller.stop_display()
        
    def start_record(self, path=""):
        self._controller.start_record(path)
        
    def stop_record(self):
        self._controller.stop_record()

        self._controller.clear_temp_img_folder()
        
    def shutdown(self):
        """
        Shuts down the controller completely.
        """
        self.update_interval = 0
        try:
            self._controller.shutdown()
        except SystemExit:
            # quitting
            pass
        self._controller = None
        logging.info("Controller stopped.")

    def _onclose(self):
        self.shutdown()

    def load_config(self, config_path):
        """
        Loads a config file.
        """
        recorder_list = []
        with open(config_path, "r") as f:
            recorder_list = f.readlines()
        logging.info("Config loaded: {}".format(recorder_list))
        for r in recorder_list:
            r_params = r.split(" ")
            self.add_camera(*r_params)

    def copy_arbitrary_file(self, source, destination):
        """
        Copy an arbitrary file to a specified path.
        """
        logging.info('Copying dataset:\n %s -> %s' % (source, destination))
        copyfile(source, destination)
        logging.info("... Finished!")
        if self.delete_on_copy:
            try:
                os.remove(source)
            except Exception as e:
                logging.warning("Failed to remove source file.")
                pass
            logging.info("*** Local copy removed ***")

    @property
    def platform_info(self):
        info = super(VideoDevice, self).platform_info
        info['version'] = __version__
        return info

    def get_state(self):
        if self._controller.recording:
            return ("BUSY", "RECORDING")
        else:
            return ("READY", "")

    


def main():
    logging.basicConfig(level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    parser = argparse.ArgumentParser(description="Starts the ZRO remote device.")
    parser.add_argument('--dummy', help="Dummy mode. No real cameras can be added.", action="store_true")
    args = parser.parse_args()

    vd = VideoDevice(5000, dummy=args.dummy)
    from toolbox.Cameras.avt import get_cameras
    cams = get_cameras()
    for cam in cams:
        vd.add_camera(cam)
    vd.run_forever()



        
if __name__ == "__main__":
    main()
