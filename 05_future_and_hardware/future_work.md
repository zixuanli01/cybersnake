# Future Work and Next-Generation Architecture

## 1. Immediate objective

Rebuild the physical platform so the six-robot workflow can be evaluated without relying on unobserved open-loop rotation.

## 2. Standardised module hardware

Each module should use a versioned, repeatable hardware stack:

- Orange Pi Zero 2W or a clearly selected equivalent;
- identical camera model and mount;
- encoder-equipped drive base;
- IMU with a documented alignment to the body frame;
- ESP32 or equivalent low-level controller;
- standard motor driver and power board;
- measured marker, robot-centre and docking-interface transforms;
- a repeatable mechanical docking face.

## 3. Multi-layer localisation

The recommended architecture separates localisation roles:

```text
network / optional UWB
→ coarse awareness and target selection

wheel encoders + IMU
→ scanner self-motion and short-term yaw

ArUco / AprilTag
→ inter-robot relative pose and docking target

short-range visual / proximity sensing
→ final approach correction
```

No single sensor needs to solve the entire problem.

## 4. Closed-loop active scan

Replace time-based turn assumptions with:

1. command a target yaw increment;
2. measure actual yaw and translation;
3. stop within a tolerance window;
4. attach the measured scanner pose to every captured frame;
5. fuse observations using the measured pose;
6. retry or reject observations when motion uncertainty is excessive.

This keeps the original scan state machine while removing the fixed-origin shortcut.

## 5. Map optimisation

Upgrade the prototype observation graph to a robust backend:

- per-observation covariance or confidence;
- outlier rejection;
- weighted nonlinear least squares;
- pose-graph or factor-graph optimisation;
- consistency checks around observation cycles;
- recovery when the graph is disconnected.

## 6. Receding-horizon docking

Execute paths in short closed-loop stages:

```text
map
→ choose next robot and slot
→ move to safe waypoint
→ stop and rescan
→ update map
→ approach docking corridor
→ rescan mini-tag
→ slow final approach
→ confirm connection
```

After every successful dock, update the reference structure before moving the next robot.

## 7. Mechanical completion

Vision should guide the robot from roughly metre scale to centimetre scale. The docking face should handle the final tolerance through:

- funnel or chamfer geometry;
- yaw and lateral capture tolerance;
- magnets or electro-permanent magnets;
- load-bearing mechanical locks;
- pogo-pin or copper-pad electrical contacts;
- Hall, contact or electrical continuity confirmation.

## 8. Power-reconfiguration validation

The distributed battery and switching concept should be tested independently before fleet integration:

- verify allowed series and parallel topologies;
- prevent unsafe connection of unequal battery states;
- validate current, voltage and thermal limits;
- validate fault isolation and bypass only where the real topology supports it;
- add interlocks so mechanical contact and electrical switching occur in a safe order.

## 9. Experimental programme

Recommended progression:

1. one robot: calibrated camera and closed-loop 360° scan repeatability;
2. two robots: relative pose and `Move → Rescan → Correct`;
3. three robots: observation graph and sequential centreline formation;
4. six robots in simulation with recorded sensor noise;
5. six custom robots: staged physical localisation;
6. six custom robots: closed-loop sequential docking;
7. electrical connection and power-reconfiguration tests.

Each level should define quantitative acceptance criteria before moving to the next.

