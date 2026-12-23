"""Show the hand in RViz with one slider per finger."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory("gundam_hand_description")
    with open(os.path.join(share, "urdf", "gundam_hand.urdf"), encoding="utf-8") as f:
        hand = f.read()
    return LaunchDescription([
        Node(package="robot_state_publisher", executable="robot_state_publisher", parameters=[{"robot_description": hand}]),
        # the sliders use their own small URDF, so they only show the four actuators
        Node(package="joint_state_publisher_gui", executable="joint_state_publisher_gui",
             arguments=[os.path.join(share, "urdf", "actuators.urdf")],
             remappings=[("joint_states", "actuator_states"), ("robot_description", "actuator_description")]),
        Node(package="gundam_hand_description", executable="finger_joints.py"),
        Node(package="rviz2", executable="rviz2", arguments=["-d", os.path.join(share, "rviz", "display.rviz")]),
    ])
