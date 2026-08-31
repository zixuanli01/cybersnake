# Temporary Three-Robot Physical Validation

This directory preserves the code used to exercise key CyberSnake software links on three borrowed mature mobile platforms after the intended custom six-robot mechanical platform was unavailable.

It is **not** a separate three-robot project and is **not** evidence of completed autonomous docking.

```text
turtlebot_validation/
├── robot_runtime/              # camera, ArUco, OpenCR motor safety and local control
├── fleet_control/              # observation, map, planning and experimental coordinator
├── car1_vision_adapter/        # RAW10 / V4L2 camera-specific adapter
└── car1_docking_experiment/    # single-target search and approach experiment
```

## Safety

The physical control code contains real motor commands. Before use:

1. confirm the exact robot model, controller firmware and wheel orientation;
2. place the robot on blocks for the first motor-direction test;
3. verify stop and watchdog behaviour;
4. use low speeds and a clear test area;
5. replace example configuration with locally calibrated values;
6. keep the local live configuration outside Git.

The original testbed used heterogeneous cameras and base interfaces. Treat all timing, distance and turn constants as platform-specific prototype values.

