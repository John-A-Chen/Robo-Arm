#!/usr/bin/env python3
"""Turns the four actuator positions into every joint angle, so the linkages move properly.

Reads  /actuator_states  (sensor_msgs/JointState): index_actuator_joint and so on, 0 (open) upwards, in metres.
Sends  /joint_states     with all 28 joints.
"""
import os
import sys

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import hand_kinematics as hk  # noqa: E402


class FingerJoints(Node):
    def __init__(self):
        super().__init__("finger_joints")
        self.fingers = hk.load(os.path.join(get_package_share_directory("gundam_hand_description"), "config", "fingers.json"))
        self.travel = {name: 0.0 for name in self.fingers}
        self.publisher = self.create_publisher(JointState, "joint_states", 10)
        self.create_subscription(JointState, "actuator_states", self.on_actuators, 10)
        self.create_timer(0.05, self.publish)

    def on_actuators(self, msg):
        for joint, position in zip(msg.name, msg.position):
            finger = joint.removesuffix("_actuator_joint")
            if finger in self.travel:
                self.travel[finger] = position

    def publish(self):
        out = JointState()
        out.header.stamp = self.get_clock().now().to_msg()
        for name, finger in self.fingers.items():
            for joint, value in hk.solve(finger, self.travel[name]).items():
                out.name.append(f"{name}_{joint}_joint")
                out.position.append(value)
        self.publisher.publish(out)


def main():
    rclpy.init()
    try:
        rclpy.spin(FingerJoints())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
