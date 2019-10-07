"""

record.py

@author: derricw

Recording layer for AVT video recording.  Allows recording and displaying feed
    from a single AVT camera.

CLI Examples:

    $> record.py 0 test.avi  #start recording on webcam 0, CTRL+C to stop

    $> record.py 50-012345567  test.avi  #record on an AVT camera

Python Examples:

    >>> r = RecorderWebcam(index=0)
    >>> r.start_display()
    >>> r.start_record()
    >>> r.run_forever()  # CTRL+C to stop

"""
from __future__ import print_function
import time
import os
import socket
import subprocess
import sys
import logging
import warnings
import json

warnings.simplefilter("ignore")  #suppress tifffile warnings

import cv2
import numpy as np
try:
    from tifffile import imsave
except ImportError:
    from lib.tifffile import imsave
import h5py

#from toolbox.misc.timer import timeit
from toolbox.misc.display import DisplayWindow
from zro import Proxy, ZroError, RemoteObject

import video_writer

# these are duplicated in controller.
# i'd like to fix that but for some reason it breaks pytest
# when i do that
BASE_DIR = os.path.expanduser("D:/.videomon/")
DEFAULT_CONFIG_DIR = os.path.join(BASE_DIR, "config")
TEMP_IMG_FOLDER = os.path.join(BASE_DIR, "tmp")

#set some nice
try:
    import psutil
    p = psutil.Process(os.getpid())
    p.nice(psutil.HIGH_PRIORITY_CLASS)
except (AttributeError, ImportError):
    print("Don't have psutil, can't set nice.")

for folder in [DEFAULT_CONFIG_DIR]:
    if not os.path.isdir(folder):
        os.makedirs(folder)



class BaseRecorder(RemoteObject):
    """
    Generic Recorder.  Other recorders inherit this.
    """

    DEFAULT_CONFIG = {
        "camera": {},
        "window": {
            "pos": None,
            "name": None,
            "scale": 1.0,
        },
        "sync": {
            "enabled": False,
            "device": "Dev1",
            "port": 0,
            "line": 0,
        },
        "frame": {
            "fliplr": False,
            "flipud": False,
        },
    }

    def __init__(self, port, **kwargs):
        #setup the Camera
        self._setup_camera()

        #setup the IO
        self._setup_sync()

        #setup_frame
        self._setup_frame()

        #setup control socket
        #self._setup_socket()
        super(BaseRecorder, self).__init__(rep_port=port)
        self._closing = False

        #setup the file output
        self.output_movie = None

        #setup display window
        self.display = None
        #self._window_name = ""

        #track framecount
        self.framecount = 0

        #track frametimes
        self.frametimes = []

        #track camera profile
        self.camera_profile = {}

        #inform controller of setup complete
        #self.sock.sendto("#", ("localhost", 10000))

    def _setup_camera(self):
        """
        This method to be overwritten by extending classes.
        """
        pass

    def _setup_frame(self):
        """
        Configure operations to perform on frames after they're acquired.
        """
        frame_config = self._get_camera_profile(self.cam_id).get('frame', {})
        logging.debug("Frame config: {}".format(frame_config))
        self.fliplr = frame_config.get("fliplr", False)
        self.flipud = frame_config.get("flipud", False)

    def _setup_sync(self):
        """ Overwritten by extending class.
        """
        pass

    def start_record(self, path):
        logging.info("MOVIE PATH: {}".format(path))
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_record()
        filename = os.path.basename(path)
        temp_path = os.path.join(TEMP_IMG_FOLDER, filename)
        temp_path = os.path.splitext(temp_path)[0]
        logging.info("TEMP IMG PATH: {}".format(temp_path))
        self.output_movie = MovieFileProxy(temp_path=temp_path,
                                           destination=path,
                                           port=self.port+100,
                                           fps=self.fps,
                                           )

    def stop_record(self):
        if self.output_movie:
            self.output_movie.close(self.frametimes, self.camera_profile)
            self.output_movie = None
            self.frametimes = []

            self.start_display()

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
            display_config = self._get_camera_profile(self.cam_id)['window']
            window_name = display_config['name']
            window_pos = display_config['pos']
            window_scale = display_config['scale']
            window_name or self.cam_id
            self.display = DisplayWindow(window_name or self.cam_id)
            if window_pos is not None:
                self.display.set_pos(*window_pos)
            self.display.scale = window_scale

    def stop_display(self):
        if self.display:
            self.display.close()
            self.display = None

    def run_forever(self):
        while 1:
            self.next_frame()
            self._check_rep()
            if self._closing:
                self.close()

    def _get_camera_profile(self, cam_id):
        """
        Gets a camera profile if one exists.
        """
        if cam_id:
            config_path = os.path.join(DEFAULT_CONFIG_DIR,
                                       "{}.json".format(cam_id))
            if os.path.isfile(config_path):
                try:
                    with open(config_path, 'r') as f:
                        return json.load(f)
                except Exception as e:
                    logging.warning("Couldn't load camera profile file: {}".format(e))
                    return self.DEFAULT_CONFIG
            else:
                # it it doesn't exist lets make one with default settings
                with open(config_path, 'w') as f:
                    json.dump(self.DEFAULT_CONFIG, f, sort_keys=True, indent=4,
                        separators=(",", ": "))
                    logging.info("Saved default config to @ {}".format(config_path))
                return self.DEFAULT_CONFIG

    def close(self):
        self._clear_sync()
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_record()
        self.cam.release()
        # self.sock.shutdown(1)
        # self.sock.close()
        sys.exit(0)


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

    >>> rec = RecorderAVT(cam_id="50-12345678")
    >>> rec.start_record("C:/test.avi")
    >>> for i in range(120):
    ...     rec.next_frame()
    >>> rec.stop_record()
    >>> rec.close()

    """

    DEFAULT_CONFIG = {
        "camera": {
            "PixelFormat": "Mono8",
            "AcquisitionFrameRateAbs": 60.0,
            "ExposureTimeAbs": 15000,
            "ExposureAuto": "Off",
            "ExposureMode": "Timed",
            "Width": 640,
            "Height": 480,
            "OffsetX": 0,
            "OffsetY": 0,
            "Gain": 0.0,
            "TriggerSource": "FixedRate",
        },
        "window": {
            "pos": None,
            "name": None,
            "scale": 1.0,
        },
        "sync": {
            "enabled": False,
            "device": "Dev1",
            "port": 0,
            "line": 0,
        },
        "frame": {
            "fliplr": False,
            "flipud": False,
        },
    }

    def __init__(self,
                 index=0,
                 cam_id="",
                 size=None,
                 offset=None,
                 port=10001,
                 fliplr=False,
                 fps=60.0,
                 ):

        self.index = index
        self.cam_id = cam_id
        self.offset = offset
        self.port = port
        self.fps = fps

        super(RecorderAVT, self).__init__(self.port)
        # backwards compatible. proper way to flip now is to
        # add to camera config file under "frame"
        self.fliplr = self.fliplr or fliplr

        self._init = False  # what?

    def _setup_camera(self):
        #get a Camera
        try:
            from toolbox.Cameras.avt import Camera
        except Exception as e:
            raise Exception("Failed to import AVT camera. Are the AVT Drivers installed? {}".format(e))
        if self.cam_id:
            self.cam = Camera(cam_id=self.cam_id, verbose=True)
        else:
            self.cam = Camera(self.index, verbose=True)

        profile = self._get_camera_profile(self.cam_id)
        camera_config = profile['camera']
        logging.info("Camera profile: {}".format(camera_config))
        for k, v in camera_config.iteritems():
            self.cam.setProperty(k, v)

        self.camera_profile = profile

        self.fps = self.cam.getProperty("AcquisitionFrameRateAbs")
        if not self.fps:
            # USB CAMERA
            self.fps = self.cam.getProperty("AcquisitionFrameRate")

        super(RecorderAVT, self)._setup_camera()

    def _setup_sync(self):
        """
        ##TODO: make this part of `BaseRecorder`
        """
        self.cam.setProperty("SyncOutSelector", 'SyncOut1')
        self.cam.setProperty("SyncOutSource", "GPO")

        sync_config = self._get_camera_profile(self.cam_id)['sync']
        if sync_config['enabled']:
            try:
                from toolbox.IO.nidaq import DigitalOutput
                line = sync_config['line']
                self.do = DigitalOutput(sync_config['device'],
                                        port=sync_config['port'],
                                        lines=line,)
                self.do.start()
                self.do.writeBit(0, 0)
            except ImportError as e:
                logging.warning("Couldn't import NI toolbox: %s" % e)
                self.do = None
            except Exception as e:
                logging.exception("Couldn't start sync output: %s" % e)
                
                self.do = None
        else:
            self.do = None

    def _start_sync(self):
        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "Exposing")

    def _stop_sync(self):
        #set IO for synchronization
        self.cam.setProperty("SyncOutSource", "GPO")

    def _clear_sync(self):
        if self.do:
            self.do.writeBit(0, 0)
            self.do.clear()

    def start_record(self, path):
        logging.info("MOVIE PATH: {}".format(path))
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_record()
        filename = os.path.basename(path)
        temp_path = os.path.join(TEMP_IMG_FOLDER, filename)
        temp_path = os.path.splitext(temp_path)[0]
        logging.info("TEMP IMG PATH: {}".format(temp_path))
        self.output_movie = MovieFileProxy(temp_path=temp_path,
                                           destination=path,
                                           port=self.port+100,
                                           fps=self.fps,
                                           )

    #@timeit
    def next_frame(self):
        if self.output_movie and self.do:
            self.do.writeBit(0, 1)

        if not self._init:
            self.cam.queueFrame()
            self._init = True

        self.cam.retrieveFrame(1000)
        self.cam.queueFrame()
        frame = self.cam.frame_to_ndarray()

        if self.output_movie and self.do:
            self.do.writeBit(0, 0)

        if frame is not None:
            if self.fliplr:
                frame = np.fliplr(frame)
            if self.flipud:
                frame = np.flipud(frame)
            if self.output_movie:
                self.frametimes.append(time.clock())
                self.output_movie.add_frame(frame)
            if self.display:
                self.display.show(frame)
            self.framecount += 1
        return frame


class RecorderWebcam(BaseRecorder):
    """
    Simple recorder object.  Uses an Webcam camera instance to create movies and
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

    >>> rec = RecorderWebcam(cam_id=0, size=(640,480))
    >>> rec.start_record("C:/test.avi")
    >>> for i in range(120):
    ...     rec.next_frame()
    >>> rec.stop_record()
    >>> rec.close()
    """

    DEFAULT_CONFIG = {
        "camera": {
            "exposure": -8,
            "width": 640,
            "height": 480,
        },
        "window": {
            "pos": None,
            "name": None,
            "scale": 1.0,
        },
        "sync": {
            "enabled": False,
            "device": "Dev1",
            "port": 0,
            "line": 0,
        },
        "frame": {
            "fliplr": False,
            "flipud": False,
        },
    }

    def __init__(self,
                 index=0,
                 size=None,
                 port=10001,
                 fliplr=False,
                ):

        self.index = int(index)
        self.cam_id = str(self.index)
        self.port = port

        super(RecorderWebcam, self).__init__(self.port)

        # backwards compatible. proper way to flip now is to
        # add to camera config file under "frame"
        self.fliplr = self.fliplr or fliplr

    def _setup_camera(self):
        from toolbox.Cameras.webcam import Camera
        self.cam = Camera(self.index, verbose=True)

        camera_config = self._get_camera_profile(self.cam_id)['camera']
        for k, v in camera_config.iteritems():
            self.cam.setProperty(k, v)

        self.cam.queueFrame()

    def _setup_sync(self):
        sync_config = self._get_camera_profile(self.cam_id)['sync']
        if sync_config['enabled']:
            try:
                line = sync_config['line']
                from toolbox.IO.nidaq import DigitalOutput
                self.do = DigitalOutput(sync_config['device'],
                                        port=sync_config['port'],
                                        lines=line,)
                self.do.start()
                self.do.writeBit(line, 0)
            except ImportError as e:
                logging.warning("Couldn't import NI toolbox: %s" % e)
                self.do = None
            except Exception as e:
                logging.warning("Couldn't start sync output: %s" % e)
                self.do = None
        else:
            self.do = None

    def _start_sync(self):
        pass

    def _stop_sync(self):
        pass

    def _clear_sync(self):
        if self.do:
            self.do.writeBit(0, 0)
            self.do.clear()

    def start_record(self, path):
        logging.info("Starting movie at {}".format(path))
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_record()
        filename = os.path.basename(path)
        temp_path = os.path.join(TEMP_IMG_FOLDER, filename)
        temp_path = os.path.splitext(temp_path)[0]
        logging.info("TEMP PATH: {}".format(temp_path))
        self.output_movie = MovieFileProxy(temp_path=temp_path,
                                           destination=path,
                                           port=self.port+100,
                                           fps=30.0,)

    def next_frame(self):
        if self.output_movie and self.do:
            self.do.writeBit(0, 1)

        frame = self.cam.retrieveFrame()
        self.cam.queueFrame()

        if self.output_movie and self.do:
            self.do.writeBit(0, 0)

        if frame is not None:
            if self.fliplr:
                frame = np.fliplr(frame)
            if self.flipud:
                frame = np.flipud(frame)
            if self.output_movie:
                self.frametimes.append(time.clock())
                self.output_movie.add_frame(frame)
            if self.display:
                self.display.show(frame)
            self.framecount += 1
        return frame


class RecorderDummy(BaseRecorder):
    """ A recorder that just plays two frames from a sample image of a grasshopper.
    """
    def __init__(self,
                 path="",
                 port=10001,
                 fps=30.0,
                 ):
        self.port = port
        self.cam_id = "dummy"
        self.fps = fps
        super(RecorderDummy, self).__init__(self.port)
        current_dir = os.path.dirname(__file__)
        dummy_img = os.path.join(current_dir, "res/stereo_grasshopper.jpg")
        base_img = cv2.imread(path or dummy_img)
        if base_img is None:
            raise IOError("Failed to load sample image.")
        shape = base_img.shape
        width = shape[1]
        self.imgs=[base_img[:,0:width/2],
                   base_img[:,width/2:]]

        self._last_frame = 0.0
        
    def next_frame(self):
        while (time.clock() - self._last_frame) < (1.0/self.fps):
            # simulate camera frame rate
            pass
        self.reset_frame_clock()
        frame = self.imgs[self.framecount%2]
        if self.display:
            self.display.show(frame)
        if self.output_movie:
            self.frametimes.append(time.clock())
            self.output_movie.add_frame(frame)
        self.framecount += 1
        return frame

    def reset_frame_clock(self):
        self._last_frame = time.clock()

    def close(self):
        self._clear_sync()
        if self.display:
            self.stop_display()
        if self.output_movie:
            self.stop_record()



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
    >>> mfp = MovieFileProxy("C:/tmp/test", "C:/output/test.avi", port=10001)
    >>> for i in range(120):
    ...     # grab a frame from somewhere
    ...     mfp.add_frame(frame)
    >>> mfp.close()

    """
    def __init__(self,
                 temp_path,
                 destination,
                 port=10001,
                 fps=30.0,
                 fliplr=False,
                 ):

        self.temp_path = temp_path
        self.destination = destination
        self.port = port
        self.fps = fps
        self.frame_index = 0
        self.fliplr = fliplr
        
        self.stack_size = 10
        self._current_stack = None
        self._current_index = 0

        self._setup_subprocess()

    def _setup_subprocess(self):
        exec_str = "python %s %s %s -p %s -f %s -d" % (video_writer.__file__,
                                                       self.temp_path,
                                                       self.destination,
                                                       self.port,
                                                       self.fps,
                                                       )
        self.sp = subprocess.Popen(exec_str.split())
        logging.info("Starting subprocess: {}".format(exec_str))

        self.proxy = Proxy("localhost:{}".format(self.port),
                           timeout=2.0,
                           serialization="json")

    def add_frame(self, frame):
        """
        Adds a frame to the "movie".  The frames are written in stacks of `stack_size`
        """
        if self._current_stack is None:
            self._current_stack = np.zeros(shape=([self.stack_size]+list(frame.shape))
                                           ).astype(frame.dtype)
        self._current_stack[self._current_index%self.stack_size] = frame
        self._current_index += 1
        if self._current_index%self.stack_size == 0:
            img_path = "%s_%i.tif" % (self.temp_path, self.frame_index)
            self._save_img_stack(img_path, self._current_stack)
            #print("FRAME INDEX: {}".format(self.frame_index))
        #print(self._current_index)

    def _save_img_stack(self, path, img_stack):
        imsave(path, img_stack)
        with open(path, 'a') as f:
            f.flush()
        self.frame_index += 1

    def _flush_frames(self):
        """
        Saves any remaining partial stacks.
        """
        stack_index = self._current_index % self.stack_size
        if stack_index != 0:
            partial_stack = self._current_stack[:stack_index]
            img_path = "%s_%i.tif" % (self.temp_path, self.frame_index)
            self._save_img_stack(img_path, partial_stack)
            logging.debug("Partial stack saved @ {}".format(img_path))

    def close(self, frame_times=[], camera_config={}):
        try:
            self._flush_frames()
        except Exception as e:
            logging.warning("Failed to flush frames. Check video frame count. {}".format(e))
        try:
            self.proxy.stop_index = self.frame_index
        except ZroError as e:
            logging.warning("Failed to send stop index: {}".format(e))
        
        t = time.clock()
        while time.clock()-t < 10:
            ret = self.sp.poll()
            if ret is not None:
                break
        self.sp.terminate()
        
        #add frame intervals
        if frame_times:
            avg_frame_interval = np.mean(np.diff(np.array(frame_times,
                                                          dtype=np.float64)))
            logging.debug("%s -> Avg frame rate: %s" % (self.destination,
                                                1.0/avg_frame_interval))
            frame_intervals = np.diff(frame_times)
            drops = np.where(frame_intervals > 1.0 / self.fps * 1.5)
            drop_intervals = frame_intervals[drops]
            logging.debug("Total frames acquired by camera: {}".format(len(frame_intervals)+1))
            logging.debug("Dropped frames: {}".format(drops))
            logging.debug("Dropped frame intervals: {}".format(drop_intervals))
            name, ext = os.path.splitext(self.destination)
            path = name + ".h5"
            try:
                with h5py.File(path, 'a') as f:
                    frame_intervals = np.diff(np.array(frame_times,
                                                       dtype=np.float64))
                    f.create_dataset("frame_intervals",
                                     data=frame_intervals)
                    config = np.string_(str(camera_config))
                    f.create_dataset("camera_config", data=config)
                logging.debug("Frame intervals and camera configuration saved @ {}".format(path))
            except Exception as e:
                logging.error("Failed to save frame intervals @ {} because: {}".format(path, e))



if __name__ == '__main__':

    import argparse
    import signal
    import sys

    logging.basicConfig(level=logging.DEBUG,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    parser = argparse.ArgumentParser()
    parser.add_argument("camera_id", type=str,
                        help="Camera ID")
    parser.add_argument("-o", "--output_path", type=str,
                        help="Output path for avi.", default="")
    parser.add_argument("-s", "--size", type=str,
                        help="Size of image WxH format", default="")
    parser.add_argument("-d", "--offset", type=str,
                        help="Offset of camera chip, WxH format.", default="")
    parser.add_argument("-p", "--port", type=int, default=9000,
                        help="Com port for external control.")
    parser.add_argument("-v", "--viewer", help="Start viewer on startup.",
                        action="store_true")
    parser.add_argument("-r", "--reverse", help="Flip image LR.",
                        action="store_true")
    parser.add_argument("-i", "--io", type=str, help="IO config string.",
                        default="")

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
    if args.io:
        dev, port, line = args.io.split("/")
        port, line = int(port), int(line)
    else:
        dev, port, line = "Dev1", 0, 0


    if args.camera_id.isdigit():
        recorder = RecorderWebcam(index=args.camera_id,
                                  port=args.port,
                                  size=size,
                                  fliplr=args.reverse,)
    elif args.camera_id == "dummy":
        recorder = RecorderDummy(port=args.port,)
    else:
        recorder = RecorderAVT(cam_id=args.camera_id,
                               size=size,
                               offset=offset,
                               port=args.port,
                               fliplr=args.reverse,)

    def exit(signal, frame):
        if recorder.output_movie:
            recorder.stop_record()
        recorder.close()
        print("FPS: %f" % (1.0/np.mean(np.diff(recorder.frametimes))))
        sys.exit(0)

    signal.signal(signal.SIGINT, exit)

    if args.viewer:
        recorder.start_display()

    if args.output_path:
        recorder.start_record(args.output_path)

    recorder.run_forever()
