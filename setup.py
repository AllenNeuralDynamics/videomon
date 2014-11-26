from setuptools import find_packages, setup

packages = find_packages()

setup(name="videomon",
      version=0.1,
      description="AIBS Python Video Monitoring Package",
      author="derricw",
      author_email="derricw@alleninstitute.org",
      url="http://stash.corp.alleninstitute.org/projects/ENG/repos/videomon/browse",
      packages=packages,
      requires=['cv2', 'numpy', 'pymba'],
      include_package_data=True,
      package_data={
          "": ['*.png', '*.ico', '*.jpg', '*.jpeg'],
          },
      )
