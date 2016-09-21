# videomon #

AIBS Python Video Monitoring Package

author: Derric Williams
created: Nov 2014

## Setup ##

Dependencies

[OpenCV](http://opencv.org/)

[pymba](https://github.com/morefigs/pymba) - Required for AVT Cameras

[toolbox](http://stash.corp.alleninstitute.org/projects/ENG/repos/toolbox/browse) - AIBS Hardware Toolbox

[zro](http://stash.corp.alleninstitute.org/projects/ENG/repos/zro/browse)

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

Start a controller with:

   >>> con = Controller()

Add cameras with:

   >>> con.add_recorder(camera_id="50-5012345678")

Start live display for all cameras:

   >>> con.start_display()

Start recording on all cameras:

   >>> con.start_record("test.avi")

Stop recording:

   >>> con.stop_record()

Shut down cameras gracefully:

   >>> con.shutdown()

## Known Issues ##

![issues](http://i.imgur.com/Idj2H.gif)