# Franka Research 3 and Franka Hand

The workcells reference [fr3.usda](fr3.usda), which composes [links.usdc](links.usdc). Both files are required and tracked directly in Git. No model download or ROS installation is needed.

## Placement

- Fixed base at world origin, metres, Z up. The tabletop is at z = 0. The base joint anchors link 0 to the world. To move the base, update its world anchor as well as the link poses.
- Robot root `/World/FR3`, joint scope `/World/FR3/Joints`, TCP `/World/FR3/fr3_hand/fr3_hand_tcp`.
- Arm start angles in degrees are [0, −45, 0, −120, 0, 75, 45]. Both finger drives start at 0.032 m. Command the same opening displacement to both axes. The ROS mimic relation is represented by two independent drives.
- Each instrument is referenced below `/World/Stand`. The stand uses x = 0.48 m by default. The six ChemLab inspection layouts use individual offsets in selection.py. This is a reference point, so clearance to the front surface varies. The negative local Y direction faces the robot. Symmetric items use the same coordinate convention.
- Run `python check_fr3.py` after unpacking all devices. It checks USD composition, joint frames and targets, link masses, base height, placement and conservative link-to-device bounds. It does not run PhysX or prove task reachability.

## Attribution and modifications

Derived from [Franka Robotics franka_description](https://github.com/frankarobotics/franka_description/tree/7aeeddc449edf8d62b594f9e36a81da53e7796f9) at revision 7aeeddc449edf8d62b594f9e36a81da53e7796f9, model robots/fr3/fr3.urdf.xacro with the default white Franka Hand. Copyright 2023–2024 Franka Robotics GmbH. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Modified for LabToolBench on 2026-12-12. The converted OpenUSD layers contain the original visual mesh geometry with simplified display colors, convex hull approximations of the arm and hand collision meshes, finger boxes, mass properties, URDF joint axes and limits, a fixed base, and a hand mount with the empty flange frame folded into the joint. Accelerometer frames were omitted. Angular drive gains, hand drive gains, initial poses and the workcell layout are project defaults for simulation. Validate the gains and contacts in Isaac Sim before policy evaluation.
