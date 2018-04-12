from setuptools import find_packages, setup

packages = find_packages()

setup(name="videomon",
      version='1.21',
      description="AIBS Python Video Monitoring Package",
      author="derricw",
      author_email="derricw@alleninstitute.org",
      url="http://stash.corp.alleninstitute.org/projects/ENG/repos/videomon/browse",
      packages=packages,
      install_requires=[],
      include_package_data=True,
      package_data={
          "": ['*.png', '*.ico', '*.jpg', '*.jpeg'],
          },
      entry_points = {
            'console_scripts': [
                'start_video=videomon.scripts.start_video:main',
                'video_device=videomon.remote.zro_controller:main',
            ]
      }
      )
