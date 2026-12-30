# Four-bar robot hand

I wanted to see how much of a finger I could move with one motor. Two crossed four-bars couple the middle and end joints to the knuckle. The awkward bit was getting four motors in the palm and still having somewhere to put the thumb.

[![Hand 3 with the fingers open](cad/Hand%203/Iteration%208/animation/Open.png)](https://john-a-chen.github.io/projects/robo-arm/iteration-8.html)

[Open Iteration 8](cad/Hand%203/Iteration%208/) · [Watch the Blender simulation](cad/Hand%203/Iteration%208/animation/Hand%20Iteration%208.mp4) · [Read the design review](https://john-a-chen.github.io/projects/robo-arm/iteration-8.html)

I printed an earlier index finger. The current hand is still in SolidWorks. The first bench test is one finger and one actuator.

## How I got here

| Hand | Files | What changed |
| --- | --- | --- |
| Hand 1 | [Iteration 1](cad/Hand%201/Iteration%201/) | I planned to pull tendons with servos in the wrist. The biomedical society was already working on a tendon hand and I wanted to try something else. |
| Hand 1 | [Iterations 2–5](cad/Hand%201/Servo%20fingers/) | I worked backwards from [Abdul Wahit et al.](https://www.mdpi.com/1424-8220/20/15/4174) to get the finger moving. I kept changing the links but never worked out a palm I liked with all the servos inside. |
| Hand 2 | [Iteration 6](cad/Hand%202/Iteration%206/) | I redrew the finger around my own hand and modelled the LA-WR linear actuators I found on AliExpress. The [geometry checks](analysis/) show how far each finger can curl. The closed length still dictated the length of the palm. |
| Hand 3 | [Iteration 7](cad/Hand%203/Iteration%207/) | I designed a short screw actuator and tried a DYNAMIXEL layout for thumb roll. The thumb sat too far forward. |
| Hand 3 | [Iteration 8](cad/Hand%203/Iteration%208/) | I turned a sixth copy of the actuator across the palm to roll the thumb. It saves buying a separate servo and gives me one drive to develop and test. |

Some older assemblies still have their working names. Use the folders above for the revision history. Keep the parts with their assemblies and retain [Shared](cad/Shared/) when opening the early fingers.

[Linkage papers and thumb options](https://john-a-chen.github.io/projects/robo-arm/iteration-8.html#papers) · [Actuator design](https://john-a-chen.github.io/projects/robo-arm/actuator.html) · [Pinch and interference checks](https://john-a-chen.github.io/projects/robo-arm/iteration-8.html#pinch)

## Hand 2 tools and early prints

**Try the linkage in a browser:** the [finger calculator](https://john-a-chen.github.io/projects/four-bar.html) needs nothing installed.

**See it in ROS 2:** follow [ros2/gundam_hand_description](ros2/gundam_hand_description/README.md).

**Print:** settings for the first index finger are in [docs/print-log.html](docs/print-log.html). The files in `print/stl/` are from earlier fingers.

**Re-run a strength check:** this checks one link of the finger at 16 N and takes about 10 seconds.

```bash
pip install numpy scipy pillow gmsh scikit-fem
mkdir -p out
python fea/fea_link.py 3 16 out/link1a 1.2 0.5
```

It writes a picture and a results file to `out/`. The last two numbers are the mesh size in mm: smaller is slower and more accurate.
