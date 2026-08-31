# Six-Robot System Design

## 1. Project target

The intended system consists of **six autonomous modular robots** that can disperse, observe one another using onboard sensing, estimate a shared relative configuration, plan a common reassembly geometry, move sequentially, and reconnect into a larger robot structure.

The later **Phase 5 temporary three-robot physical validation** was adopted only after the intended custom mechanical platform could not be delivered in time. It validates parts of this architecture rather than changing the final system definition.

## 2. High-level workflow

```text
Six stationary robot modules
        ↓
Active rotational scanning
        ↓
Inter-robot relative observations
        ↓
Shared relative configuration / local map
        ↓
Common centreline generation
        ↓
Docking-slot assignment
        ↓
Approach-path planning
        ↓
Sequential robot motion
        ↓
Near-dock rescan / correction
        ↓
Mechanical docking and reassembly
```

## 3. Sense-first operating principle

The original multi-robot concept uses a **sense first, move later** strategy.

During the initial scan phase:

- robots remain at their original positions;
- only one robot is the active scanner at a time;
- the active scanner rotates through multiple headings and retains all observations;
- a hidden target may be asked to rotate, sequentially, to expose its marker and then stop;
- another already detected robot becomes the next scanner only when recovery coverage is still incomplete;
- the relative configuration is estimated before the main docking movement begins.

This was chosen to avoid all robots moving simultaneously while the shared configuration is still uncertain.

## 4. Target information exchanged between modules

The ideal observation passed to the planner is not only a marker ID and range. The intended planning-level representation is approximately:

```text
observer_robot_id
target_robot_id
relative_x
relative_y
relative_yaw
distance
timestamp / observation metadata
```

This forms the basis for a multi-robot observation graph.

## 5. Common-centreline reassembly

The target reconfiguration is a common docking centreline, conceptually:

```text
R1 — R2 — R3 — R4 — R5 — R6
```

The planner generates a set of docking slots on this centreline and assigns robots to slots. Each robot then receives an approach target rather than simply driving toward the instantaneous position of another robot.

## 6. Sequential docking

The intended docking process is sequential rather than fully simultaneous.

Reasons include:

1. lower collision risk;
2. lower multi-robot planning complexity;
3. easier supervision and recovery during physical validation;
4. the already assembled structure can become a more stable reference for later modules.

Conceptually:

```text
Robot 1 fixed / anchor
      ↓
Robot 2 approaches and docks
      ↓
Robot 3 approaches and docks
      ↓
...
      ↓
Robot 6 approaches and docks
```

## 7. Coarse-to-fine docking concept

The intended final approach is not a single open-loop motion from the first scan to contact.

A more robust target sequence is:

```text
Scan
  ↓
coarse relative localisation
  ↓
Move
  ↓
Rescan
  ↓
pose correction
  ↓
fine approach
  ↓
mechanical alignment / docking
```

This `Scan → Move → Rescan` idea was part of the intended system design, but was not fully demonstrated as a closed-loop six-robot docking sequence in the final TurtleBot validation.

## 8. Physical validation relationship

The temporary three-robot testbed was used to validate key elements of the six-robot design, including:

- onboard camera acquisition;
- ArUco detection;
- approximate range / relative-pose estimation;
- staged rotational scanning;
- safe base motion;
- sequential single-robot movement;
- relative-map and centreline-planning prototypes.

It should be described as **three-robot physical validation of a six-robot target architecture**, not as the final system scale.
