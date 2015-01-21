"""

socket_test.py

Just a quick script to test sending signals to the recorder.

"""

import socket

if __name__ == '__main__':
    
    data = "1C:/tmp/test.avi"
    #data = "4"

    address = ("localhost", 10000)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(data, address)