# Iteration 8

[Design review and bench checklist](index.html) · [Bench cost](bench.html) · [Shopping list](Shopping.csv) · [Animation](animation/Hand%20Iteration%208.mp4)

Open `solidworks/Hand Iteration 8.SLDASM` with its adjacent parts intact. The 166 components include 93 added hardware instances. There are 236 mates. Filter by `Travel -` for the six drives. Default opens at 5° curl and zero roll. Index pinch uses 34.5° index, 28° thumb and 78° roll. Free drag suppresses the travel limits and can enter interference.

Optional Windows control panel with the assembly active in Default and Python with Tk and pywin32 installed

```
python "Hand motion.py"
```

Keep source/handle_paths.json beside the app in its source folder. Use the sliders if screen handles are offset. There is no collision stop. The app demonstrates actuator control. It is not a ROS driver. For a future model use the six joint coordinates in the review and recalibrate the stroke maps from the built mechanism.

The files in this folder apply to the grouped Iteration 8 assembly. When you cite a result, record the commit, assembly configuration and result file. For a physical test, also record the actuator revision and the parts used.

The editable Blender scene and preview are in animation. Reports in results are CAD and simulation evidence. Existing fits and potential interference need physical checks. The assembly represents actuator externals and omits drive internals. This folder is a motion study, not a manufacturing release.
