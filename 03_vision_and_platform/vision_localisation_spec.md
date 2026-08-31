# Vision and Relative Localisation Specification

## 1. Vision objective

Each module should use its own onboard camera to identify nearby robots and estimate their relative pose without relying on an overhead camera or fixed external localisation infrastructure.

## 2. Fiducial marker configuration

The project used ArUco fiducials with the following recorded configuration:

- dictionary: `DICT_4X4_50`;
- marker size: approximately **60 mm × 60 mm**;
- intended robot IDs: **1–6**;
- experimentally demonstrated recognition range: approximately **10–100 cm** under the tested conditions.

## 3. Core perception pipeline

```text
Camera frame
    ↓
ArUco marker detection
    ↓
Four marker corners
    ↓
Camera intrinsics / distortion model
    ↓
PnP pose estimation
    ↓
Marker pose relative to camera
    ↓
Known marker-to-robot rigid transform
    ↓
Robot / docking-target relative pose
```

The implementation history included OpenCV `solvePnP`, with `SOLVEPNP_IPPE_SQUARE` used in prototype code for square planar markers.

## 4. Planner-level output

The useful output for coordination is ideally:

- target robot ID;
- relative X;
- relative Y;
- relative yaw / heading;
- range;
- observation timestamp or confidence-related metadata.

A simple conceptual data object is:

```python
RelativeObservation(
    observer_id,
    target_id,
    x,
    y,
    yaw,
    distance,
    timestamp,
)
```

## 5. Marker pose is not robot pose

ArUco directly estimates the fiducial marker pose, not necessarily the robot-centre or docking-interface pose.

Therefore the system requires a known rigid transform from marker frame to robot body / docking frame.

```text
camera → marker → robot body / docking point
```

Errors in marker mounting position or orientation propagate directly into the estimated robot pose.

## 6. Prototype camera model

Early prototype work used approximate intrinsics derived from a camera horizontal field of view of roughly **53.5°**, and distortion was at times approximated as zero for fast validation.

This is a prototype shortcut, not a final calibration standard.

For reliable localisation, each physical camera should be calibrated independently because the later three TurtleBot platforms used different cameras and did not behave as an interchangeable calibrated set.

## 7. Hardware evolution relevant to vision

Recorded platform stages include:

- Raspberry Pi 4B + OV5647: early full ArUco pipeline demonstrated;
- Raspberry Pi Zero-class attempt: stability issues prevented it from becoming the final preferred platform;
- Orange Pi Zero 2W: later validated and intended as the compact module computer;
- three borrowed TurtleBot platforms: used for physical multi-robot validation, with non-identical cameras and motion characteristics.

## 8. Validation boundary

The project has real evidence for:

- image acquisition;
- marker detection;
- ID recognition;
- approximate distance estimation;
- relative-pose related measurements;
- saving scan observations.

Full high-accuracy multi-camera calibrated localisation and closed-loop autonomous final docking were not completed as final validated system capabilities.
