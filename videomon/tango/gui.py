'''
Created on Oct 18, 2012
@author: derricw
'''

import sys
import os
import datetime
from PyQt4 import QtCore, QtGui
from gui_layout import Ui_MainWindow
from PyTango import DeviceProxy


class MyForm(QtGui.QMainWindow):
    def __init__(self, parent=None):
        QtGui.QWidget.__init__(self, parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self._setup_buttons()
        self._setup_tango()
        self._tick()

        self.update_timer = QtCore.QTimer()
        self.update_timer.timeout.connect(self._tick)
        self.update_timer.start(2000)

    def _setup_tango(self):
        self.dp = DeviceProxy("video_device/VideoDevice/test")

    def _check_tango(self):
        try:
            self.dp.is_recording
            if not self.isEnabled():
                self.setEnabled(True)
            return True
        except:
            if self.isEnabled():
                self.setEnabled(False)
            return False

    def _tick(self):
        tango = self._check_tango()
        if tango:
            self._check_device()

    def _check_device(self):
        if self.dp.is_recording:
            self.ui.pushButton_record.setStyleSheet("background-color:red;")
        else:
            self.ui.pushButton_record.setStyleSheet("")
        if self.dp.is_display:
            self.ui.pushButton_display.setStyleSheet("background-color:rgb(0,255,0);")
        else:
            self.ui.pushButton_display.setStyleSheet("")
        if self.dp.controller_started:
            self.ui.pushButton_controller.setStyleSheet("background-color:rgb(0,255,0);")
        else:
            self.ui.pushButton_controller.setStyleSheet("")
        cams = eval(self.dp.camera_list)
        self.ui.listWidget_cameras.clear()
        if cams:
            self.ui.listWidget_cameras.addItems(cams)


    def _setup_buttons(self):
        self.ui.pushButton_add.clicked.connect(self._add)
        self.ui.pushButton_controller.clicked.connect(self._controller)
        self.ui.pushButton_display.clicked.connect(self._display)
        self.ui.pushButton_record.clicked.connect(self._record)
        self.ui.pushButton_remove.clicked.connect(self._remove)

    def _add(self):
        cam_id = str(self.ui.lineEdit_camera.text())
        self.dp.add_recorder(cam_id)

    def _remove(self):
        pass

    def _controller(self):
        if not self.dp.controller_started:
            self.dp.start_controller()
        else:
            self.dp.kill_controller()

    def _display(self):
        if not self.dp.is_display:
            self.dp.start_display()
        else:
            self.dp.stop_display()

    def _record(self):
        folder = "C:/videomon/movies"
        try:
            os.makedirs(folder)
        except WindowsError:
            pass
        if not self.dp.is_recording:
            filename = datetime.datetime.now().strftime('%y%m%d%H%M%S')+".avi"
            path = os.path.join(folder, filename)
            self.dp.start_recording(path)
        else:
            self.dp.stop_recording()


if __name__ == "__main__":
    app = QtGui.QApplication(sys.argv)
    myapp = MyForm()
    myapp.show()
    sys.exit(app.exec_())
