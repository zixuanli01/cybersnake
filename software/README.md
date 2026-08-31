# Software

This directory contains the executable part of the CyberSnake research archive.

```text
software/
├── six_robot_simulation/       # Six-robot active-scanning Monte Carlo model
└── turtlebot_validation/       # Temporary three-robot physical-validation code
```

## Six-robot simulation

This is the algorithm-level target system. It models sequential scanner selection, recovery scans, observation retention and V1/V2 policy comparison. The package is standard-library Python and includes automated tests plus compact representative result artifacts.

## Temporary physical validation

This code covers the borrowed three-robot testbed:

- camera and ArUco streaming;
- OpenCR / motor access and safety;
- WASD and movement primitives;
- fleet observation, relative-map and centreline-planning prototypes;
- platform-specific camera and base adapters.

The physical code is preserved as a research prototype. It is not a claim of completed autonomous docking. Hardware movement scripts must be reviewed against the actual robot configuration before use.

