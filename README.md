# videomon #

AIBS Python Video Monitoring Package

author: Derric Williams
created: Nov 2014

## Setup ##

Dependencies

[OpenCV](http://opencv.org/)

[pymba](https://github.com/morefigs/pymba) - Required for AVT Cameras

[toolbox](stash.corp.alleninstitute.org) - AIBS Hardware Toolbox

Install with:

    $> python setup.py install

## Use ##

Currently only CLI

### Single Camera ###

Start a recorder with:

    $> python record.py <camera_id> <output_path> -s <size> -d <offset>

For example:

	$> python record.py 50-012345678 test.avi -s 640x480 -d 50x50

### Multiple Cameras ###

#### Without Tango ####

Controlling multiple cameras without Tango currently sucks. You have to control the controller (omgwat) using UDP commands. I'll leave figuring out the commands as an excercise for the reader.

Start a controller by running:

    $> python controller.py

#### With Tango ####

Start a tango device using:

	$> python video_device.py <device_name>

Use the tango commands to add cameras, start/stop recording, etc.

## Known Issues ##

![issues](http://i.imgur.com/Idj2H.gif)