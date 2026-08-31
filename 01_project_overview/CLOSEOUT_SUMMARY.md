# Project Closeout Summary

## 1. Project question

CyberSnake investigated how six autonomous modular robots could discover one another using only onboard sensing, estimate a shared relative configuration, plan a common reassembly geometry, and dock sequentially without an overhead localisation system.

The work combined three linked problems:

1. onboard fiducial perception and relative pose;
2. multi-robot active scanning, mapping and motion planning;
3. physical reassembly with mechanical, electrical and power-reconfiguration interfaces.

## 2. Final software architecture

The final design is best described as:

```text
Sense first
  active scan while robot positions remain fixed
        ↓
Build a relative observation graph
  ID + relative X/Y/yaw + metadata
        ↓
Create an anchor-frame fleet map
        ↓
Plan globally
  centreline + slots + assignment + sequence
        ↓
Move sequentially
  one robot at a time
        ↓
Rescan near the target
        ↓
Fine approach and passive mechanical alignment
```

This architecture deliberately separates coarse localisation from the final centimetres of physical docking.

## 3. Main algorithm contribution

The project evolved from a simple two-robot direct-alignment demo into a six-robot active-perception and coordination framework.

Key algorithm elements included:

- selecting a relatively central robot as the first scanner;
- stopping at angular checkpoints and collecting duplicate frames;
- asking unseen target robots to rotate and expose their rear/side marker;
- assigning a new scanner if coverage remained incomplete;
- retaining all observations rather than discarding earlier detections;
- generating an anchor-frame relative configuration;
- generating a common centreline and target slots;
- assigning robots to slots using path-related cost;
- moving only one robot at a time;
- using a planned `Scan → Move → Rescan → Correct → Dock` sequence for future closed-loop execution.

The final simulation stage used large batches of random scenes to compare coverage and scanner-selection policies. A simpler farthest-first policy remained the baseline when the more complex score did not demonstrate a reliable advantage.

## 4. Platform transition

The original plan was to validate the six-robot workflow on the newly developed modular robot platform. However, delays and unresolved mechanical issues prevented the new vehicles from becoming available in time for system integration. To continue validating the software and coordination pipeline, three mature mobile robot platforms were temporarily borrowed and used as a substitute experimental testbed.

The three-robot experiments therefore served as a physical validation of key perception, control and sequential-motion components rather than a change in the final six-robot system objective.

## 5. Physical validation achieved

The temporary testbed provided direct evidence for:

- onboard image acquisition on different camera stacks;
- ArUco marker detection and ID reporting;
- approximate range and pose-related measurements;
- browser video streams with overlays;
- checkpoint-based active rotation and image capture;
- base communication, safe stop, watchdog and low-speed motion;
- manual teleoperation and parameterised motion primitives;
- sequential one-robot-at-a-time movement;
- prototype relative-map, centreline, slot and approach-path outputs.

These results validate key links in the pipeline, but not the complete six-robot closed loop.

## 6. Decisive engineering finding

The borrowed differential-drive platforms did not rotate about a repeatable fixed point under open-loop commands. Nominal in-place turns produced both yaw error and translation drift, observed at approximately centimetre scale and sometimes around 2–5 cm.

This violated the mapping assumption that scan observations at different headings share a common scanner origin. As a result, simple fusion of successive views could produce inconsistent target-centre estimates. The project therefore did not continue forcing an unreliable fully autonomous docking claim on the temporary platform.

## 7. Completion statement

The project successfully produced:

- a coherent six-robot system architecture;
- an implemented and simulated active-scanning strategy;
- planning and localisation prototypes;
- physical validation of core perception, control and sequential-motion elements;
- a documented account of the platform limitations that blocked final closed-loop integration.

It did not produce a fully autonomous six-robot docking demonstration. That boundary is intentional and should remain explicit in publications, portfolios and repository descriptions.

## 8. Recommended next system

A future implementation should combine:

- standardised per-robot camera calibration;
- measured marker-to-body and body-to-dock transforms;
- wheel encoders and IMU-based self-motion estimation;
- optional UWB or network-based coarse awareness;
- pose-graph or factor-graph fusion;
- short-range rescan and closed-loop approach;
- passive mechanical guidance, magnetic capture and contact confirmation.

This would preserve the software architecture while removing the temporary testbed's dominant source of inconsistency.

