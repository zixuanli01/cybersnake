# Project Status Matrix

## Status vocabulary

- **Validated** — direct physical or repeatable software evidence exists.
- **Simulated** — evaluated offline; not a physical-system claim.
- **Partial / Prototype** — implemented or exercised, but incomplete or unreliable.
- **Designed** — architecture is documented but was not completed physically.
- **Blocked** — planned validation could not proceed because the required platform was unavailable.
- **Not completed** — outside the final demonstrated result.

## Algorithm and system design

| Capability | Final status | Evidence / boundary |
|---|---|---|
| Six-robot target architecture | Designed | Stable objective throughout the project |
| Sense-first `Scan → Map → Plan → Dock` workflow | Designed | Established across group-meeting phases 3–4 |
| Central-scanner 15° × 24 scan | Simulated + physical prototype | Two frames per heading in final design; checkpoint scans exercised physically |
| Hidden-target tag-exposure rotation | Simulated / Designed | Recovery state defined; not validated as a reliable six-robot physical routine |
| Scanner handoff / expansion | Simulated | 10,000-scene studies recorded; physical fleet handoff incomplete |
| V1 farthest-first scanner selection | Simulated baseline | Retained when recorded V2 comparison did not show an advantage |
| Observation retention and graph construction | Prototype | Data and code paths exist; no final optimised backend |
| Anchor-frame relative map | Prototype / Partial | Three-robot map-related outputs exist; physical consistency limited by scanner drift |
| Pose-graph / factor-graph optimisation | Not completed | Future work |
| Common-centreline generation | Prototype | Planning output demonstrated offline / experimentally |
| Slot assignment | Prototype | Planning output exists |
| Approach-path generation | Prototype | Staged / polyline paths generated |
| Sequential one-robot-at-a-time policy | Validated as execution pattern | Physical scripts used human confirmation; not a fully autonomous fleet controller |
| `Scan → Move → Rescan → Correct → Dock` | Designed | Mature intended controller, not fully closed-loop validated |

## Vision and localisation

| Capability | Final status | Evidence / boundary |
|---|---|---|
| Camera acquisition | Validated | Multiple Raspberry Pi camera paths exercised |
| ArUco ID detection | Validated | Later configuration used `DICT_4X4_50`, 60 mm markers |
| Approximate 10–100 cm recognition range | Validated under test conditions | Not a universal performance guarantee |
| Browser stream with overlay | Validated | ID/range/tilt-related output and highlighted marker boundary |
| Approximate range estimation | Partial | Useful prototype; per-camera calibration not standardised |
| Relative X/Y/yaw estimation | Partial | Pose-related outputs exercised; heterogeneous cameras and mounts limit accuracy |
| Marker-to-robot rigid transform | Designed + partially used | Exact per-robot transform records require consolidation |
| Independent intrinsic calibration for all robots | Not completed | One platform had reference-distance calibration images; full standard absent |
| Reliable multi-view fusion | Not completed | Open-loop scanner motion invalidated fixed-origin assumption |

## Physical control and validation

| Capability | Final status | Evidence / boundary |
|---|---|---|
| Base / OpenCR communication | Validated | Diagnostics and physical movement evidence |
| Safe low-speed motion, stop and watchdog | Validated | Core single-robot safety path exercised |
| WASD manual operation | Validated | Human-operated |
| Translation and turning primitives | Validated as open-loop primitives | Robot-specific timing / calibration |
| Checkpoint rotation and image capture | Validated as prototype | Angle and position repeatability insufficient for final map fusion |
| Sequential three-robot movement | Validated with human confirmation | Evidence of physical sequence execution, not autonomous docking |
| Fully autonomous multi-robot path execution | Not completed | Coordinator remained experimental |
| Autonomous final docking | Not completed | No defensible complete closed-loop result |
| Six custom modular robots available for integration | Blocked | Mechanical platform not delivered in usable form in time |
| Six-robot physical operation and reassembly | Not completed | Remained the target system |

## Hardware and power architecture

| Capability | Final status | Evidence / boundary |
|---|---|---|
| Orange Pi Zero 2W vision-compute selection | Validated as planned platform | Custom six-robot integration did not follow |
| Modular docking interface concept | Designed | Magnetic/mechanical/electrical elements documented |
| PCB switching network | Designed / hardware-development track | TurtleBot validation did not establish final electrical behaviour |
| Series / parallel battery reconfiguration | Designed | Requires topology-specific hardware validation |
| Fault isolation / bypass | Designed | Must not be claimed without direct final-board evidence |
| Dock/contact confirmation | Designed | Future integrated validation |

## Recommended public status

> A six-robot autonomous reconfiguration framework with active-scanning and planning strategies evaluated in simulation, and key perception, control, relative-localisation and sequential-motion components physically validated on three temporary mature mobile platforms; the custom six-robot platform and full closed-loop autonomous docking were not completed.

