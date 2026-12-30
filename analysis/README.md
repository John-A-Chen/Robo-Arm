# How far does Hand 2 curl?

I used the pin centres in [fingers.json](../ros2/gundam_hand_description/config/fingers.json) and the [Python linkage solver](../ros2/gundam_hand_description/scripts/hand_kinematics.py). Run these from the repository root with Python 3.10+ and MATLAB R2024b.

```sh
python analysis/hand2.py
matlab -batch "cd analysis; checkHand2"
```

[hand2.py](hand2.py) writes [101 samples per finger](hand2.csv). I start where the knuckle angle is zero. On the index that already takes 1.19 mm of extension. The last sample is the configured travel limit.

| Finger | Closed pin spacing (mm) | Final extension (mm) | Sum of joint angles at the end |
| --- | ---: | ---: | ---: |
| Index | 82.5 | 22.57 | 296.23° |
| Middle | 82.5 | 24.06 | 295.22° |
| Ring | 82.5 | 22.57 | 296.53° |
| Little | 77.5 | 20.00 | 255.04° |

For the index, 94.98° at the knuckle + 109.67° at the middle joint + 91.57° at the last joint gives about 296° of curl. The initial sum is already about 5°. These are end positions.

[checkHand2.m](checkHand2.m) reconstructs the pin centres by rotating each segment by the cumulative angle up to that joint. It checks the distance between the actuator pins against closed length plus extension, then checks both connecting links against their specified lengths. Across 404 poses the largest discrepancy was below 0.000001 mm. Both calculations use the same dimensions. This checks the maths, leaving collisions, tolerances and loaded motion to check separately.

## Hand 3 actuator study

The later LA-WR comparison used 72 mm closed. Layout B brought that to 45 mm with an 18 mm case and 14 mm stroke. At 600 rpm, a 20-tooth motor gear driving a 22-tooth nut gear on a 0.7 mm lead gives 600 × 20/22 × 0.7 / 60 = 6.36 mm/s unloaded.

Run `matlab -batch "cd analysis; actuator15"` for a **separate 15 mm wide, 15 mm stroke proposal**. [The script](actuator15.m) includes the motor curves, thread friction assumptions and calculator reference. It writes to `out/`. Reversing the gears gains 21% unloaded but only about 7% at 50 N in this model. That force acts along the screw. Heating, friction and case strength still need checking before I change the design.

[Current actuator and thumb](https://john-a-chen.github.io/projects/robo-arm/iteration-8.html#drive)
