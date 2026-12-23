# gundam_hand_description

The four fingers and palm of Hand 2 as a ROS 2 robot model, exported from SolidWorks. No thumb yet.

## Run it on Ubuntu

```bash
mkdir -p ~/ros2_ws/src
ln -s "$(pwd)/ros2/gundam_hand_description" ~/ros2_ws/src/     # from the Robo-Arm folder
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
ros2 launch gundam_hand_description display.launch.py
```

RViz opens with one slider per finger. Each slider is the actuator's travel.

## How it works

URDF can't describe closed linkages, so `scripts/finger_joints.py` works out all seven joints of a finger from its one actuator.
Publish actuator positions in metres on `/actuator_states` to move it from your own code.

For physics simulation, the linkages also need closing constraints in the simulator. This model doesn't add them.

## Good to know

- Weights assume solid PA6 for printed parts. The actuator's weight is an estimate.
- x points to the fingertips, y to the index finger, z to the back of the hand.
- To rebuild after a CAD change, run `python tools/export_ros2.py` on Windows, then `python tools/check_ros2.py`.
