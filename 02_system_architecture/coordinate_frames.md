# Coordinate Frames and Geometric Conventions

## 1. Why this document matters

The project combines camera measurements, fiducial-marker poses, robot-body positions, a shared anchor frame, planning targets and docking poses. These quantities must not be mixed without explicit transforms.

## 2. Main frames

### Camera frame `C`

Origin at the camera optical centre. Raw vision/PnP output is naturally expressed relative to this frame.

### Marker frame `M`

Attached to the ArUco tag. `solvePnP` estimates the transform between this frame and the camera frame.

### Robot body frame `R`

Attached to a robot reference point, ideally the vehicle centre or another fixed body reference used by planning and control.

### Docking frame `D`

Attached to the physical docking interface or desired contact point. It may differ from the robot body centre.

### Anchor / map frame `A`

A selected robot or shared reference frame used to express the relative configuration of the fleet.

## 3. Marker-to-robot transform

The key relation is conceptually:

```text
T_camera_robot = T_camera_marker × T_marker_robot
```

or, with short frame labels:

```text
T_CR = T_CM × T_MR
```

The exact matrix convention must match the implementation, but the physical point is fixed: a measured marker pose must be converted through the known marker mounting geometry before it is treated as the robot pose.

## 4. Docking-target transform

If the planner targets the docking interface rather than the robot centre, a further known body-to-dock transform is required:

```text
T_camera_dock = T_camera_robot × T_robot_dock
```

This is especially important when a front, rear or side marker is offset from the desired centreline contact point.

## 5. Multi-robot relative observations

For an observation where robot `i` sees robot `j`:

```text
observer frame i
      ↓
relative transform i→j
      ↓
observation graph edge
```

After choosing an anchor frame, individual relative observations can be propagated or optimised to express all robot poses in one shared frame.

## 6. Practical sources of frame error

The following were observed or identified as important error sources:

- marker not mounted at the assumed offset;
- marker yaw / tilt mounting error;
- approximate camera intrinsics;
- different camera parameters between robots;
- robot translation during nominal in-place rotation;
- open-loop yaw error;
- wheel slip and floor-dependent motion.

## 7. Items to verify before future reuse

Before rebuilding the code into a clean public package, the implementation should explicitly document:

- X/Y axis directions for each robot body frame;
- positive yaw convention;
- OpenCV camera-axis convention used by pose estimation;
- exact marker-to-body offsets for each physical robot;
- exact body-to-docking-interface offsets;
- whether transforms are represented as parent-to-child or child-to-parent matrices.

The discussion record supports the existence and importance of these transforms, but the final exact sign convention should be taken from the actual code before publishing it as normative documentation.
