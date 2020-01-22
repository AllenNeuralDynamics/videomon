# videomon #

AIBS Python Video Monitoring Package

author: Derric Williams
created: Nov 2014

## Setup ##

Create a virtual environment.

    $ conda create -n videomon python=2
    $ activate videomon

Install videomon.

    $ git clone <videomon>
    $ cd <videomon>
    $ pip install .
    $ conda install h5py=2.8.0
    $ pip install -r requirements.txt

- Install AVT driver AVTVimbaSDK_1.2.1.exe

  - Not required for functionality, but will reduce CPU load: Configure the ethernet port to use the GigE driver.


## Use ##

Currently only a CLI exists. Connect an AVT GigE camera to a local ethernet port and run 

    $> video_device --display

The first time this runs, a hidden directory will be created:  ~/.videomon/

If a camera is found, a config file is created at ~/.videomon/[cameraID]/ . 
If needed, configure the camera settings.


To start a recorder:

    $> python record.py <camera_id> <output_path> -s <size> -d <offset>

For example:

	$> python record.py 50-012345678 test.avi -s 640x480 -d 50x50

### Manual camera control ###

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

