# Centreline Planning and Docking Strategy

## 1. Reassembly target

The target configuration is a shared centreline along which modules can dock sequentially.

Conceptually:

```text
slot 1 — slot 2 — slot 3 — slot 4 — slot 5 — slot 6
```

The planning problem is therefore not simply “drive toward another robot”. It is:

1. estimate the current relative robot configuration;
2. generate the target centreline;
3. generate target slots;
4. assign robots to slots;
5. generate collision-conscious approach paths;
6. execute docking in a controlled sequence.

## 2. Slot assignment

A slot represents the desired pose of a robot in the reassembled structure. The planner should account for both position and heading.

Typical planning output should include:

```text
target x
target y
target heading / yaw
approach waypoint(s)
docking order
```

## 3. Sequential movement

The physical validation used a conservative rule: **move one robot at a time**.

This makes the experimental state easier to inspect and reduces the chance that simultaneous motion creates unrecoverable collisions or destroys the current relative reference.

## 4. Approach-path geometry

The three-robot work included centreline slot assignment and polyline / staged approach-path geometry. It also included manually confirmed sequential movement scripts rather than a fully autonomous fleet executor.

## 5. Coarse-to-fine final approach

The intended mature docking process is:

```text
coarse visual localisation
        ↓
planned approach
        ↓
near-dock rescan
        ↓
pose correction
        ↓
slow final approach
        ↓
passive mechanical alignment
        ↓
mechanical / magnetic capture
```

This separates the metre-to-centimetre navigation problem from the final contact problem.

## 6. Mechanical tolerance principle

A key design conclusion from later analysis is that vision should not be required to resolve the final millimetres of docking by itself.

A future docking interface should ideally include:

- funnel or chamfered guides;
- lateral alignment tolerance;
- yaw alignment tolerance;
- magnetic or equivalent capture force;
- a mechanical locking mechanism where required;
- Hall, contact or electrical confirmation of successful connection.

## 7. Validation status

Validated or demonstrated:

- centreline / slot-planning prototypes;
- planned approach paths;
- one-robot-at-a-time physical motion;
- forward and reverse motion sequences;
- manual safety confirmation during execution.

Experimental / incomplete:

- fully automatic scanner selection;
- fully closed-loop centreline execution;
- fully autonomous final docking;
- six-robot physical docking.
