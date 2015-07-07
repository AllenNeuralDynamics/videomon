"""

video_writer.py

Process that generates an AVI file from a sequence of TIF files.

"""

import time
import os
import socket
import sys
import logging

import numpy as np
from lib.tifffile import imread
import cv2
import h5py

from videomon import __version__


class VideoWriter(object):
    """
    Writes a sequence of images to a video.
    """
    def __init__(self, temp_path, destination="", start_index=0,
                 port=10001, display=True, fps=30.0):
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

        #read the first image to get frame size
        i0_filename = "%s_0.tif" % self.prefix
        i0_path = os.path.join(self.folder, i0_filename)

        #in case the first image hasn't been written yet for some reason.
        while 1:
            try:
                i0 = imread(i0_path)
                break
            except IOError:
                pass

        shape = i0.shape
        if i0.ndim == 2:
            #greyscale
            self.frame_size = shape[::-1]
            self.color = False
        elif i0.ndim == 3:
            #color
            self.frame_size = (shape[1], shape[0])
            self.color = True

        self.video = MovieFile(self.destination,
                               self.frame_size,
                               cv2.cv.CV_FOURCC(*"MPEG"),
                               self.fps,
                               self.color)

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", port))
        self.sock.settimeout(0.0)

        if self.display:
            cv2.namedWindow(self.temp_path)
            if self.fps == 30.0:
                cv2.moveWindow(self.temp_path, 0, 0)
            else:
                cv2.moveWindow(self.temp_path, 700, 0)

    def run(self):
        i = self.start_index
        self.stop_index = None
        print("Reading frames at: %s" % self.temp_path)
        print("Writing video to %s" % self.destination)
        print("Video written at {} Hz, {}".format(self.fps, self.frame_size))
        while True:
            try:
                img_filename = "%s_%i.tif" % (self.prefix, i)
                img_path = os.path.join(self.folder, img_filename)
                img = imread(img_path)
                self.video.add_frame(img)
                if self.display:
                    if i % 10 == 0:
                        cv2.imshow(self.temp_path, img)
                        cv2.waitKey(1)
                os.remove(img_path)
                i += 1
            except:
                time.sleep(0.005)
            socket_data = self._check_socket()
            if socket_data is not None:
                self.stop_index = int(socket_data)
            if (self.stop_index is not None) & (self.stop_index <= i):
                print("\nStop index received: {}".format(self.stop_index))
                break
        self.close()

    def close(self):
        cv2.destroyWindow(self.temp_path)
        self.video.to_hdf5()

    def _check_socket(self):
        try:
            data, addr = self.sock.recvfrom(128)
        except socket.error as e:
            return None
        return data




class MovieFile(object):
    """
    Movie file object.  Uses OpenCV to write frames.
    """
    def __init__(self,
                 path,
                 size,
                 fourcc=cv2.cv.CV_FOURCC(*'MPEG'),
                 fps=30.0,
                 color=False,):

        self.path = path
        self.size = size
        self.fourcc = fourcc
        self.fps = fps
        self.color = color

        self.cv2_movie = cv2.VideoWriter(path,
                                         fourcc,
                                         fps,
                                         size,
                                         color,
                                         )

        self.frame_times = []

    def add_frame(self, frame):
        self.cv2_movie.write(frame)
        self.frame_times.append(time.clock())

    def to_hdf5(self, path=None):
        #attempt to close the movie file
        try:
            self.close()
        except Exception as e:
            print("Failed to close avi file.  Is it already closed? %s" % e)
        #save to HDF5
        if path:
            path = path
        else:
            path = os.path.splitext(self.path)[0]+".h5"
        with h5py.File(path, 'w') as f:
            meta = {
                'width': self.size[0],
                'height': self.size[1],
                'frames': len(self.frame_times),
                'filename': self.path,
                'processed_on': "unprocessed",
                'version': __version__,
            }
            meta = np.string_(str(meta))
            f.create_dataset('video_metadata', data=meta)

            with open(self.path, 'rb') as movie_file:
                binary_data = movie_file.read()
                vbuffer = np.string_(binary_data)
                f.create_dataset("movie", data=vbuffer)
        print("HDF5 written: {}".format(path))

    def close(self):
        self.cv2_movie.release()

    def __del__(self):
        self.close()


if __name__ == '__main__':

    import argparse
    import signal

    parser = argparse.ArgumentParser()
    parser.add_argument("temp_path", type=str,
                        help="path to temporary files.")

    parser.add_argument("destination", type=str,
                        help="file path for output video.")

    parser.add_argument("-p", "--udp_port", type=int,
                        help="UDP communication port.", default=10001)
    parser.add_argument("-d", "--display", help="Show video as your write.",
                        action="store_true")
    parser.add_argument("-f", "--fps", type=float, help="FPS for video playback.",
                        default=30.0)

    args = parser.parse_args()

    vw = VideoWriter(args.temp_path, destination=args.destination,
                     port=args.udp_port, display=args.display,
                     fps=args.fps)

    def exit(signal, frame):
        vw.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, exit)

    vw.run()
