# Robo-Arm: Gundam Hand

A human-size robot hand driven by rigid linkages and visible linear actuators instead of tendons. It started from the four-bar finger in Abdul Wahit et al. (2020) and is being redesigned to beat that finger's range of motion and strength.

![Hand 2 fingers closed](renders/hand2/hand2-hero-closed.png)

## How a finger moves

![One actuator drives all three joints](docs/img/finger-drive.svg)

## First print (3 Dec 2026)

![Timelapse of the first Iteration 6 index finger printing in black PETG](docs/img/print/index-finger-timelapse.gif)

The eight parts of one index finger on a Bambu Lab P1S: black PETG, 0.16 mm adaptive layers, no supports, one frame per layer. Fits and motion are not checked yet. Details are in [docs/print-log.html](docs/print-log.html).

## Where it stands (3 Dec 2026)

- **Fingers:** Iteration 6 / Hand 2. Each finger has three joints coupled by two crossed four-bars (LinkPIP and LinkDIP, 6 mm thick), driven by one LA-WR mini linear actuator on a 15.44 mm lever at the knuckle. The index, middle and ring use S25 actuators and the pinky an S20. The middle and pinky have their own phalanx and link lengths, matched to human proportions.
- **Range (model):** the index, middle and ring reach a 95° knuckle and about 296° of total curl. The paper designed for 285° and measured 225° on its print. The pinky reaches 254°.
- **Strength (model):** the link holes reach PLA yield at 35 to 45 N at the fingertip, against about 17 N for the earlier 2.5 mm links. The 1.0 mm wire pins (about 4 N) are now the weakest part.
- **In progress:** palm, fingertips, thumb (an S10 fits for the curl; the swing drive is still open).
- **Not started:** pins, electronics, firmware, printing the rest of Hand 2, bench tests against the paper.

The plan and status are on [docs/index.html](docs/index.html).

## Documentation

Open these in a browser:

| Page | What it covers |
|---|---|
| [docs/index.html](docs/index.html) | Background, status of every workstream, next steps, plan, actuators and wiring |
| [docs/design.html](docs/design.html) | The finger against Abdul Wahit et al. (2020): mechanism, geometry and SolidWorks sketches, range, FEA, and whether it's stronger |
| [docs/thumb.html](docs/thumb.html) | Next step: thumb layout to scale with LA-WR actuators |
| [docs/print-log.html](docs/print-log.html) | Printing the first index finger: slicing settings, screenshots and timelapse |
| [docs/workspace-3d.html](docs/workspace-3d.html) | All four fingers swept through their curl, in place on the hand |
| [docs/reading-list.html](docs/reading-list.html) | Related hand papers |

Older working pages are in `docs/archive/`. Render colours are placeholders; the parts are meant to be printed in PA6 or a similar nylon.

## Open, print or re-run it

**CAD:** open `cad/Iteration 6/Hand 2.SLDASM` in SolidWorks. There is no firmware yet, so there is nothing to upload.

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

## Repository structure

```
cad/Iteration 1..6     SolidWorks parts and assemblies, one folder per iteration (Hand 2 is in Iteration 6)
cad/Shared             Shared parts: fingertips, the LA-WR mini and Glideforce GF01 actuator libraries
fea/                   Link FEA scripts (gmsh + scikit-fem) and results
renders/hand2/         Blender renders, animation (mp4, gif) and the .blend
docs/                  The pages above (images in docs/img, old pages in docs/archive)
print/                 Files to print (step/ for Hand 2, stl/ from earlier fingers) and the parts list
ros2/                  ROS 2 model of the hand, for RViz on Ubuntu
tools/                 SolidWorks export scripts
src/                   Firmware (not started)
```

## Earlier generations

Gen 1 and Gen 2 were single printed fingers driven by a hobby servo. Gen 1 was the proof of concept, with a limited range and awkward linkage angles. Gen 2 reworked the four-bar ratios for a larger, smoother range. Photos are in `docs/` (`GEN1 compare GEN2.jpg`).

## Reference

Abdul Wahit, M. A., Ahmad, S. A., Marhaban, M. H., Wada, C., & Izhar, L. I. (2020). *3D Printed Robot Hand Structure Using Four-Bar Linkage Mechanism for Prosthetic Application.* Sensors, 20(15), 4174. https://www.mdpi.com/1424-8220/20/15/4174
