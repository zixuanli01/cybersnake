# Platform and Calibration History

## 1. Early Raspberry Pi vision platform

An early full ArUco pipeline was demonstrated using a Raspberry Pi 4B with an OV5647 camera.

The project used this stage to validate the basic concept of onboard fiducial detection and relative pose estimation.

## 2. Raspberry Pi Zero-class attempt

A smaller Raspberry Pi Zero-class platform was tested but proved insufficiently stable for the intended deployment, so it was not retained as the final preferred compute platform.

## 3. Orange Pi Zero 2W

Orange Pi Zero 2W was later validated and became the intended compact onboard computer for the custom modular robot design.

This platform was part of the planned custom robot architecture together with ESP32, camera, motor control and power-switching electronics.

## 4. Mechanical-platform gate

The original integration plan was:

```text
complete six-robot algorithm and workflow design
        ↓
receive the newly developed modular vehicles
        ↓
deploy the selected onboard compute and camera stack
        ↓
run six-robot closed-loop physical validation
```

The new mechanical platform was not delivered in a sufficiently complete and reliable form. Vehicle quality, unresolved mechanical issues and schedule prevented the planned six-robot physical integration from proceeding. This blocked the intended validation platform, not the six-robot software objective.

## 5. Phase 5 — Temporary Three-Robot Physical Validation

To prevent software and algorithm validation from stopping entirely, three mature mobile robots were temporarily borrowed and used as a substitute testbed.

The three-robot work validated parts of the six-robot pipeline. It was not “three-robot system development” and did not redefine the target system scale.

Relevant practical facts:

- differential-drive motion;
- nominal capability for in-place rotation;
- three different physical cameras rather than a single identical calibrated camera set;
- independently prepared SD cards / system instances;
- different motion-distance and turning behaviour between robots;
- marker mounting was not perfectly identical between units.

These differences matter because the original algorithm assumes repeatable geometry across scans and robots.

## 6. Camera calibration history

### Prototype approximation

Early code used approximate intrinsics, including a horizontal field of view of roughly **53.5°**, and at times assumed zero distortion.

### Physical reference measurements

For the later Car 3 work, reference images were saved at approximately:

- 10 cm;
- 20 cm;
- 30 cm;
- 40 cm.

An effective focal-length approximation was used for range-related validation.

### Required future standard

For a serious multi-robot localisation system, each camera should undergo independent intrinsic calibration, and each marker-to-robot transform should be measured and stored separately.

## 7. Motion calibration history

The TurtleBot validation used open-loop time-based turning and translation in several experiments.

Because different robots produced different real displacements under similar commands, scripts were parameterised and empirical timing compensation was added, especially for Car 3 turning.

The resulting values should be treated as testbed-specific experimental parameters rather than general robot constants.

## 8. Closure implication

The temporary platforms revealed that open-loop nominal in-place turns could include yaw error and centimetre-scale translation. This violated the fixed-scanner assumption used by the simplest multi-view fusion model. The final closure therefore records the platform as a successful component-level validation testbed, but not as evidence of completed autonomous docking.
