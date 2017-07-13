import os
import argparse
import time
import cv2
from zro import Proxy

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("img_folder", type=str, help="folder to put images in")
    parser.add_argument("img_prefix", type=str, help="prefix string for images")
    parser.add_argument("interval", type=float, help="interval")

    args = parser.parse_args()

    IP = "localhost"
    PORT = 10001

    recorder = Proxy("{}:{}".format(IP, PORT))
    
    img_folder = args.img_folder
    img_prefix = args.img_prefix
    interval = args.interval

    if not os.path.isdir(img_folder):
        os.makedirs(img_folder)

    img_index = 0

    def get_img_name(folder, prefix, index):
        filename = "{}_{}.png".format(prefix, index)
        return os.path.join(folder, filename)

    img_path = get_img_name(img_folder, img_prefix, img_index)
    cv2.imwrite(img_path, recorder.next_frame())
    t = time.clock()
    while True:
        while (time.clock() - t) < args.interval:
            time.sleep(0.5)
        t = time.clock()
        img_index += 1
        img_path = get_img_name(img_folder, img_prefix, img_index)
        cv2.imwrite(img_path, recorder.next_frame())
        print("{} written!".format(img_path))
