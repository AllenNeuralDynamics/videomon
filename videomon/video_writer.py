"""

video_writer.py

Process that generates an AVI file from a sequence of TIF files.

"""

import time
import os
import socket
import sys
import logging
import traceback
import warnings

warnings.simplefilter("ignore")  #suppress tifffile warnings

import numpy as np
from lib.tifffile import imread
import cv2
import h5py

from zro import RemoteObject

from videomon import __version__

#set some nice
try:
    import psutil
    p = psutil.Process(os.getpid())
    p.set_nice(psutil.HIGH_PRIORITY_CLASS)
except (AttributeError, ImportError):
    print("Don't have psutil, can't set nice.")


class VideoWriter(RemoteObject):
    """
    Writes a sequence of images to a video.

    args:
        temp_path (str): temporary path where frames are stored.
        destination (str): output movie path
        start_index (int): frame to start video writing
        port (int): IPC port for socket communication
        display (bool): show the frames as they are written
        fps (float): output video playback fps

    """
    def __init__(self,
                 temp_path,
                 destination="",
                 start_index=0,
                 port=10001,
                 display=True,
                 fps=30.0):

        super(VideoWriter, self).__init__(rep_port=port)
        
        self.temp_path = temp_path
        self.start_index = start_index
        self.folder = os.path.dirname(temp_path)
        if not os.path.isdir(self.folder):
            try:
                os.makedirs(self.folder)
            except:
                logging.warning("Failed to make folder: %s" % self.folder)
        self.prefix = os.path.basename(temp_path)
        self.display = display
        self.fps = fps

        if not destination:
            self.destination = os.path.join(self.folder,
                                            "%s.avi" % self.prefix)
        else:
            self.destination = destination

        self.video = MovieFile(self.destination,
                               self.fps)

        # self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # self.sock.bind(("0.0.0.0", port))
        # self.sock.settimeout(0.0)

        self.to_delete = []

        if self.display:
            index = int(self.temp_path[-1])
            cv2.namedWindow(self.temp_path)
            cv2.moveWindow(self.temp_path, index*640, 0)

    def run(self):
        """
        Collects frames into a movie.

        ##TODO: Clean this up.  It has gotten too long and ridiculous.

        """
        i = self.start_index
        self.stop_index = None
        logging.info("Reading frames at: %s" % self.temp_path)
        logging.info("Writing video to %s" % self.destination)
        logging.info("Video written at {} Hz".format(self.fps))
        while True:
            try:
                img_filename = "%s_%i.tif" % (self.prefix, i)
                img_path = os.path.join(self.folder, img_filename)

                write_success = False
                read_success = False

                if os.path.isfile(img_path):
                    time.sleep(0.01)

                    try:
                        img = imread(img_path)

                        # sometimes multipage tif writing has issues if you try to read it too quickly
                        if(img[-1].max()) <=1:
                            raise IOError("Stack not finished writing.")
                        
                        read_success = True
                    except Exception as e:
                        read_success = False
                        #logging.warning("Failed to read frame {} because of {}.  Will try again.".format(i, e))

                if i % 2 == 0:
                    try:
                        cv2.imshow(self.temp_path, img[-1])
                    except UnboundLocalError:
                        pass
                    except Exception as e:
                        logging.warning("Couldn't display img: {}".format(e))
                    cv2.waitKey(1)

                if i % 10 == 0:
                    self.cleanup_old_frames()

                if read_success:
                    try:
                        self.video.add_frame(img)
                        write_success = True
                        self.to_delete.append(img_path)
                    except Exception as e:
                        write_success = False
                        logging.warning("Failed to add frame {} to movie because of {}.  Will try again.".format(i, e))
                else:
                    write_success = False

                if write_success:
                    i += 1
            except Exception as e:
                #UNCOMMENT THIS IF WHILE LOOP FAILS TO WRITE MOVIES
                traceback.print_exc()
                time.sleep(0.005)
            #socket_data = self._check_socket()
            self._check_rep()

            if self.stop_index:
                logging.info("Stop index received: {}".format(self.stop_index))
            if (self.stop_index is not None) & (self.stop_index == i):
                break
        self.close()

    def cleanup_old_frames(self, finish=False):
        """
        Attempts to clean up old frames.
        """
        try:
            for tif in self.to_delete:
                os.remove(tif)
                self.to_delete.remove(tif)
        except WindowsError as e:
            pass

    def close(self):
        logging.info("Closing video writer @ {}".format(self.temp_path))
        cv2.destroyWindow(self.temp_path)
        self.video.to_hdf5()
        #self.cleanup_old_frames(finish=True)
        # self.sock.shutdown(1)
        # self.sock.close()
        sys.exit(0)

    # def _check_socket(self):
    #     """
    #     TODO: make this ZRO instead of udp
    #     """
    #     try:
    #         data, addr = self.sock.recvfrom(128)
    #     except socket.error as e:
    #         return None
    #     return data


class MovieFile(object):
    """
    Movie file object.  Uses MovieWiter to write video and can safe it to
        hdf5 with metadata when finished.
    """
    def __init__(self,
                 path,
                 fps=30.0,
                 ):

        self.path = path
        self.fps = fps

        self.movie_writer = MovieWriter(self.path, fps=fps)

    def add_frame(self, frame):
        self.movie_writer.write(frame)

    def to_hdf5(self, path=None):
        #attempt to close the movie file
        try:
            self.close()
        except Exception as e:
            logging.warning("Failed to close avi file.  Is it already closed? %s" % e)
        #save to HDF5
        if path:
            path = path
        else:
            path = os.path.splitext(self.path)[0]+".h5"
        try:
            shape = self.movie_writer.img_type['cv_shape'] or (0,0)
            meta_dict = {
                'width': shape[1],
                'height': shape[0],
                'frames': self.movie_writer.frames_written,
                'filename': self.path,
                'processed_on': "unprocessed",
                'version': __version__,
                'fourcc': self.movie_writer.fourcc,
                'color': self.movie_writer.color,
                'git_commit': getGitCommit("videomon"),
            }
        except Exception as e:
            logging.error("Failed to gather video metadata: {}".format(e))
            return
        try:
            with h5py.File(path, 'w') as f:
                
                meta = np.string_(str(meta_dict))
                f.create_dataset('video_metadata', data=meta)
            logging.info("HDF5 written: {}".format(path))

        except Exception as e:
            logging.error("Failed to write HDF5 metadata file: {}".format(e))
            # dump metadata to json instead of it can be recovered
            # the hdf5 file only contains metadata, so shouldn't we just switch to json anyway?
            import json
            json_path = path.replace(".h5", ".json")
            with open(json_path, 'w') as f:
                json.dump(meta_dict, f)
            logging.error("Metadata dumped @ {}".format(json_path))

    def close(self):
        self.movie_writer.release()

    def __del__(self):
        self.close()

class MovieWriter(object):
    """ Simple wrapper for cv2.VideoWriter. OpenCV requires very specific matrix
        shapes for its video writing. This class abstracts away the details of
        ensuring that each frame is shaped appropriately for cv2.VideoWriter.

    args:
        path (str): video path
        fps (float): video playback frames per second

    """
    def __init__(self, path, fps=30.0):
        self.path = path
        self.fps = fps
        self.color = None
        self.fourcc = "XVID"

        self.cv2video = None

        self.img_type = None
        self._frames_written = 0

    @property
    def frames_written(self):
        return self._frames_written

    def write(self, frame):
        """
        Writes a frame to the video.

        args:
            frame (numpy.ndarray): an image or image stack.
        """
        if self.cv2video is None:
            self._init_video(frame)

        frame = self._format_frame(frame)

        for f in frame:
            self.cv2video.write(f)
            self._frames_written += 1

    def release(self):
        """
        Closes the video file.
        """
        if self.cv2video:
            self.cv2video.release()
            self.cv2video = None

            # get the total frames in the video
            vid = cv2.VideoCapture(self.path)
            total_frames = vid.get(cv2.cv.CV_CAP_PROP_FRAME_COUNT)
            vid.release()
            logging.debug("TOTAL FRAMES IN VIDEO FILE: {}".format(total_frames))

    def __del__(self):
        self.release()

    def _init_video(self, frame):
        """
        Gets the format of the input images and create cv2.VideoWriter object
            appropriately.

        args:
            frame (numpy.ndarray): an example frame

        """
        self.img_type = f_type = self.get_image_type(frame)

        self.cv2video = cv2.VideoWriter(filename=self.path,
                                        fourcc=cv2.cv.CV_FOURCC(*self.fourcc),
                                        fps=self.fps,
                                        frameSize=f_type['cv_shape'],
                                        isColor=f_type['color'])

    def get_image_type(self, frame):
        """
        Returns relevant image format details for a frame.
        """
        shape = frame.shape
        dtype = frame.dtype
        dims = frame.ndim

        if dims == 2:
            # single greyscale image
            color = False
            shape = shape[::-1]
            no_frames = 1
        elif dims == 3:
            if shape[2] == 3:
                #single color image
                color = True
                shape = shape[:2][::-1]
                no_frames = 1
            elif shape[2] == 1:
                #single greyscale image with extra dimension of length 1
                color = False
                shape = shape[:2][::-1]
                no_frames = 1
            else:
                #multiple greyscale images
                color = False
                shape = shape[1:][::-1]
                no_frames = shape[0]
        elif dims == 4:
            no_frames = shape[0]
            if shape[3] == 3:
                #multiple color images
                color = True
            elif shape[3] == 1:
                #multiple greyscale images with extra dim of len 1
                color = False
            else:
                raise ValueError("Image shape {} does not match any valid shape.".format(frame.shape))
            shape = shape[1:3][::-1]
        else:
            raise ValueError("Image shape {} does not match any valid shape.".format(frame.shape))

        return {"cv_shape": shape, "color": color, "total_frames": no_frames,
                "frame_shape": frame.shape}

    def _format_frame(self, frame):
        """
        Reshapes a frame to make it fit into a movie.
        """
        if frame.shape[-1] == 1:
            # get rid of extra dimension
            frame = np.squeeze(frame, axis=len(frame.shape)-1)
        if frame.ndim == 2:
            # add index dimension
            frame = frame[np.newaxis,:]
        elif frame.ndim == 3:
            # add index dimension to singleton color images
            if frame.shape[2] == 3:
                # only one color image in stack
                frame = frame[np.newaxis,:]
        return frame


def getGitCommit(package):
    """ Gets git commit for specified package if available. """
    cwd = os.getcwd()
    import subprocess
    if isinstance(package, str):
        import importlib
        try:
            i = importlib.import_module(package)
        except ImportError:
            return None
        folder = os.path.dirname(i.__file__)
    else:
        folder = os.path.dirname(package.__file__)
    os.chdir(folder)
    try:
        short_hash = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"])
    except (subprocess.CalledProcessError, WindowsError):
        os.chdir(cwd)
        return None
    short_hash = short_hash.strip("\n")
    os.chdir(cwd)
    return short_hash
        


if __name__ == '__main__':

    import argparse
    import signal

    logging.basicConfig(level=logging.DEBUG,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    parser = argparse.ArgumentParser()
    parser.add_argument("temp_path", type=str,
                        help="path to temporary files.")

    parser.add_argument("destination", type=str,
                        help="file path for output video.")

    parser.add_argument("-p", "--port", type=int,
                        help="communication port.", default=10001)
    parser.add_argument("-d", "--display", help="Show video as your write.",
                        action="store_true")
    parser.add_argument("-f", "--fps", type=float, help="FPS for video playback.",
                        default=30.0)

    args = parser.parse_args()

    vw = VideoWriter(args.temp_path, destination=args.destination,
                     port=args.port, display=args.display,
                     fps=args.fps)

    def exit(signal, frame):
        #vw.close()
        #sys.exit(0)
        pass

    signal.signal(signal.SIGINT, exit)

    vw.run()
