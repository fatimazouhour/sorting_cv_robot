from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'vision_sorting'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'params'), glob('params/*')),
        (os.path.join('share', package_name, 'models'), glob('models/*')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Fatima Zouhour',
    maintainer_email='fatimazouhour@outlook.com',
    description='Vision-guided object sorting with a Niryo Ned',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [ 'pick_place = vision_sorting.pick_place:main',
                            'ned_compat = vision_sorting.ned_compat:main',
                            'teach = vision_sorting.teach:main',
                            'detector = vision_sorting.detector:main',
                            'object_locator = vision_sorting.object_locator:main',
                            'table_calibration = vision_sorting.table_calibration:main',

        ],
    },
)
