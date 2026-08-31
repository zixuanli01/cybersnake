# Project Timeline and Design Evolution

This timeline combines the four recorded group-meeting presentations with the later physical-validation history. The presentation record ends before the temporary three-robot work; that later phase is reconstructed from code, experimental artifacts and project discussion.

## Phase 1 — Feasible Two-Robot Docking Baseline

**Primary record:** `Cyber_Snake_Docking_Strategy_V1.pptx`

The first objective was a dependable two-robot demonstration rather than a globally optimal multi-robot system.

```text
detect target
→ align heading
→ approach in a straight line
→ use mechanical guidance / magnetic capture
→ dock
```

Camera plus QR/AprilTag-style fiducials was selected as the practical perception route. The team already recognised encoder error, wheel error, lighting, occlusion and multi-robot path planning as later risks.

## Phase 2 — Anchor-Based Multi-Robot Docking

**Primary record:** `组会3_AprilTag_多车对接策略 - Repaired.pptx`

The project moved from simple detection to relative pose quantities: ID, lateral offset, range and yaw. It also established that marker pose is not the same as robot-centre or docking-point pose, requiring a fixed geometric transform.

The first multi-robot strategy used an anchor:

```text
anchor performs a 360° scan
→ identify a free module
→ align and approach
→ keep the anchor / assembled chain stable
```

If a marker was not visible, free modules would rotate to expose it, with progressively finer recovery scans. The mechanical interface concept also matured into magnetic holding, mechanical guidance, electrical contacts and connection confirmation.

## Phase 3 — Six-Robot Global Localisation Before Motion

**Primary record:** `03.pptx`

This phase introduced the first major architectural upgrade:

```text
all six robots scan first
→ collect visible marker observations
→ fuse a relative fleet configuration
→ plan paths and order
→ begin docking only after localisation
```

The project therefore changed from “the anchor finds the next robot” to `Scan → Map → Plan → Dock`.

The vision record also changed from AprilTag terminology to ArUco. The surviving presentation history does not document the reason for this change, so the archive records it as an implementation transition rather than inventing a rationale.

At the same time, the smaller Raspberry Pi Zero-class platform showed camera and stability problems, leaving the custom hardware path uncertain.

## Phase 4 — Central Scanner, Recovery Scans and Simulation

**Primary record:** `04.pptx`

The six-robot strategy was refined into a practical active-scanning state machine:

1. choose a relatively central vehicle as the first scanner;
2. rotate through 24 headings at 15° increments;
3. capture two images at each heading;
4. retain all target observations;
5. ask unseen target vehicles to rotate 90° and expose their marker;
6. rescan from the original scanner;
7. if targets remain unseen, select another scanner and repeat;
8. build the map only after scanning is complete;
9. generate a centreline, slots and docking sequence;
10. move one robot at a time.

The scan strategy was evaluated in batches of 10,000 random scenes. In the recorded 1.5 m study, the recovery strategy raised coverage from approximately 91.96% to 98.59%. A 2 m stress test compared a farthest-first V1 policy with a more complex distance/coverage/heading V2 score; the recorded results were about 74.6% and 74.1% respectively. Because V2 did not establish an advantage, V1 remained the justified baseline.

By the end of this phase, Orange Pi Zero 2W had been selected for the planned custom module, fiducial recognition and relative output had been demonstrated, and the six-robot workflow was ready in simulation and design. Formal per-camera calibration, the new vehicle integration, six-robot localisation and autonomous docking were still pending.

## Platform Gate — Waiting for the Custom Modular Vehicles

The original plan was to move directly from the completed six-robot algorithm and workflow design to closed-loop validation on the newly developed modular robot platform.

The mechanical platform, however, was not delivered in a sufficiently complete and reliable form. Vehicle quality, integration readiness and schedule could not support the planned six-robot experiments. The intended six-robot physical validation was therefore paused.

## Phase 5 — Temporary Three-Robot Physical Validation

To avoid stopping software and algorithm validation entirely, three mature mobile robot platforms were temporarily borrowed and used as a substitute testbed.

> The original plan was to validate the six-robot workflow on the newly developed modular robot platform. However, delays and unresolved mechanical issues prevented the new vehicles from becoming available in time for system integration. To continue validating the software and coordination pipeline, three mature mobile robot platforms were temporarily borrowed and used as a substitute experimental testbed. The three-robot experiments therefore served as a physical validation of key perception, control and sequential-motion components rather than a change in the final six-robot system objective.

This phase covered:

- Raspberry Pi camera integration on heterogeneous devices;
- ArUco detection, ID, range and pose-related overlays;
- web streaming and saved scan frames;
- OpenCR / base communication and motion safety;
- 15° and 30° checkpoint scans;
- relative-map and centreline-planning experiments;
- manually confirmed sequential multi-robot movement.

The algorithm did not change from six robots to three. Only the validation platform was reduced temporarily.

## Phase 6 — Engineering Finding and Project Closure

Physical tests exposed a critical mismatch between the algorithm's ideal scan model and the borrowed platforms:

```text
ideal turn:   position fixed, yaw changes
actual turn:  yaw error + x/y translation drift
```

Repeated open-loop turns produced centimetre-scale displacement, and different robots required different empirical compensation. This made observations from different headings inconsistent in a nominally fixed scanner frame.

The project therefore did not continue to force a fragile fully autonomous docking demonstration. It closed with:

- the six-robot algorithm and workflow preserved;
- scan-policy simulation completed;
- core software links physically exercised on three temporary robots;
- the open-loop platform limitation documented;
- a clear next-generation path based on odometry/IMU fusion, calibrated vision, rescan-based control and passive mechanical alignment.

## Condensed chronology

```text
two-robot direct alignment
        ↓
anchor-based multi-robot docking
        ↓
six robots localise before motion
        ↓
central scanner + recovery scan + simulation
        ↓
six-robot algorithm and workflow complete
        ↓
wait for custom modular vehicles
        ↓
mechanical platform blocked
        ↓
borrow three mature mobile robots
        ↓
validate perception, control, scanning, planning and sequence motion
        ↓
observe open-loop rotation drift
        ↓
stop short of unsupported closed-loop claims
        ↓
project closeout
```

