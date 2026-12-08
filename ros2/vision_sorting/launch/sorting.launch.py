from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            SetEnvironmentVariable)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    params = PathJoinSubstitution([FindPackageShare('vision_sorting'), 'params'])
    params_file = PathJoinSubstitution([params, 'params.yaml'])
    robot = IfCondition(LaunchConfiguration('robot'))
    driver = PathJoinSubstitution([FindPackageShare('niryo_ned_ros2_driver'),
                                   'launch', 'driver.launch.py'])
    return LaunchDescription([
        DeclareLaunchArgument('camera_url', default_value='http://10.10.10.99:81/stream'),
        DeclareLaunchArgument('taught', default_value=PathJoinSubstitution([params,
                                                                            'taught.yaml'])),
        DeclareLaunchArgument('robot', default_value='true'),
        SetEnvironmentVariable('OPENCV_VIDEOIO_PRIORITY_GSTREAMER', '0'),

        Node(package='image_publisher', executable='image_publisher_node',
             arguments=[LaunchConfiguration('camera_url')],
             parameters=[{'publish_rate': 10.0, 'frame_id': 'camera'}]),
        Node(package='vision_sorting', executable='detector', parameters=[params_file]),
        Node(package='vision_sorting', executable='object_locator', parameters=[params_file]),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(driver), condition=robot,
            launch_arguments={'drivers_list_file': PathJoinSubstitution([params, 'robot.yaml']),
                              'whitelist_params_file': PathJoinSubstitution(
                                  [params, 'whitelist.yaml'])}.items()),
        Node(package='vision_sorting', executable='ned_compat', parameters=[params_file],
             condition=robot),
        Node(package='vision_sorting', executable='pick_place', condition=robot,
             parameters=[params_file, LaunchConfiguration('taught')]),
    ])