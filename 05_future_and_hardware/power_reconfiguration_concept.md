# Distributed Power Reconfiguration Concept

## 1. Relationship to the TurtleBot software validation

The TurtleBot codebase primarily validates perception, control, scanning, localisation and planning. The power-reconfiguration subsystem belongs to the wider custom modular-robot concept and should be documented separately.

## 2. Intended single-module electronics

The custom module concept included approximately:

- Orange Pi Zero 2W;
- ESP32;
- onboard camera;
- motor driver / ESC;
- custom PCB switching / power board;
- two battery units;
- ArUco marker;
- modular docking structure.

## 3. Distributed battery concept

With six modules and two battery units per module:

```text
6 robots × 2 battery units = 12 battery units
```

The intended system treats these as a distributed energy resource that can be reconfigured after modules dock.

## 4. PCB-controlled switching objective

The power PCB contains multiple controlled switching elements / MOSFET channels intended to support changing electrical topology between available batteries.

Conceptual operating modes include:

- series-oriented configurations for higher voltage capability;
- parallel-oriented configurations for higher current capacity / longer operation at a given voltage, subject to electrical design constraints;
- isolation or bypass of failed battery units where supported by the final switching topology.

## 5. Task-oriented power concept

The purpose is not simply to connect batteries together. It is to allow the reassembled robot to match power configuration to mission requirements, for example:

- distributed low-load exploration;
- combined operation after reassembly;
- higher-power rescue tooling;
- redundancy / fault isolation;
- continuation with a reduced healthy battery set.

## 6. Validation boundary

The available project discussion supports this as an intended architecture and PCB design direction.

It should not be described as a fully validated multi-robot electrical-reconfiguration system unless the final hardware tests provide direct evidence for the specific switching modes and fault-bypass behaviour.
