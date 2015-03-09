# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'gui_layout.ui'
#
# Created: Mon Mar 09 16:50:59 2015
#      by: PyQt4 UI code generator 4.9.6
#
# WARNING! All changes made in this file will be lost!

from PyQt4 import QtCore, QtGui

try:
    _fromUtf8 = QtCore.QString.fromUtf8
except AttributeError:
    def _fromUtf8(s):
        return s

try:
    _encoding = QtGui.QApplication.UnicodeUTF8
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig, _encoding)
except AttributeError:
    def _translate(context, text, disambig):
        return QtGui.QApplication.translate(context, text, disambig)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName(_fromUtf8("MainWindow"))
        MainWindow.resize(346, 286)
        self.centralwidget = QtGui.QWidget(MainWindow)
        self.centralwidget.setObjectName(_fromUtf8("centralwidget"))
        self.gridLayout_2 = QtGui.QGridLayout(self.centralwidget)
        self.gridLayout_2.setObjectName(_fromUtf8("gridLayout_2"))
        self.pushButton_record = QtGui.QPushButton(self.centralwidget)
        self.pushButton_record.setMinimumSize(QtCore.QSize(0, 60))
        self.pushButton_record.setText(_fromUtf8(""))
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(_fromUtf8("res/record.png")), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_record.setIcon(icon)
        self.pushButton_record.setIconSize(QtCore.QSize(50, 50))
        self.pushButton_record.setObjectName(_fromUtf8("pushButton_record"))
        self.gridLayout_2.addWidget(self.pushButton_record, 0, 2, 1, 1)
        self.pushButton_display = QtGui.QPushButton(self.centralwidget)
        self.pushButton_display.setMinimumSize(QtCore.QSize(0, 60))
        self.pushButton_display.setText(_fromUtf8(""))
        icon1 = QtGui.QIcon()
        icon1.addPixmap(QtGui.QPixmap(_fromUtf8("res/display.png")), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_display.setIcon(icon1)
        self.pushButton_display.setIconSize(QtCore.QSize(50, 50))
        self.pushButton_display.setObjectName(_fromUtf8("pushButton_display"))
        self.gridLayout_2.addWidget(self.pushButton_display, 0, 1, 1, 1)
        self.pushButton_controller = QtGui.QPushButton(self.centralwidget)
        self.pushButton_controller.setMinimumSize(QtCore.QSize(0, 60))
        self.pushButton_controller.setText(_fromUtf8(""))
        icon2 = QtGui.QIcon()
        icon2.addPixmap(QtGui.QPixmap(_fromUtf8("res/controller.png")), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.pushButton_controller.setIcon(icon2)
        self.pushButton_controller.setIconSize(QtCore.QSize(50, 50))
        self.pushButton_controller.setObjectName(_fromUtf8("pushButton_controller"))
        self.gridLayout_2.addWidget(self.pushButton_controller, 0, 0, 1, 1)
        self.groupBox = QtGui.QGroupBox(self.centralwidget)
        self.groupBox.setObjectName(_fromUtf8("groupBox"))
        self.gridLayout = QtGui.QGridLayout(self.groupBox)
        self.gridLayout.setObjectName(_fromUtf8("gridLayout"))
        self.listWidget_cameras = QtGui.QListWidget(self.groupBox)
        self.listWidget_cameras.setObjectName(_fromUtf8("listWidget_cameras"))
        self.gridLayout.addWidget(self.listWidget_cameras, 0, 0, 1, 3)
        self.pushButton_add = QtGui.QPushButton(self.groupBox)
        self.pushButton_add.setObjectName(_fromUtf8("pushButton_add"))
        self.gridLayout.addWidget(self.pushButton_add, 2, 0, 1, 1)
        self.pushButton_remove = QtGui.QPushButton(self.groupBox)
        self.pushButton_remove.setObjectName(_fromUtf8("pushButton_remove"))
        self.gridLayout.addWidget(self.pushButton_remove, 2, 1, 1, 1)
        self.lineEdit_camera = QtGui.QLineEdit(self.groupBox)
        self.lineEdit_camera.setObjectName(_fromUtf8("lineEdit_camera"))
        self.gridLayout.addWidget(self.lineEdit_camera, 1, 0, 1, 3)
        self.gridLayout_2.addWidget(self.groupBox, 1, 0, 1, 3)
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QtGui.QMenuBar(MainWindow)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 346, 21))
        self.menubar.setObjectName(_fromUtf8("menubar"))
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QtGui.QStatusBar(MainWindow)
        self.statusbar.setObjectName(_fromUtf8("statusbar"))
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(_translate("MainWindow", "Video Monitoring", None))
        self.groupBox.setTitle(_translate("MainWindow", "Cameras", None))
        self.pushButton_add.setText(_translate("MainWindow", "^", None))
        self.pushButton_remove.setText(_translate("MainWindow", "-", None))

