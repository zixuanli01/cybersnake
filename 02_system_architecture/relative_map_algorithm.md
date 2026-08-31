# Relative Map and Observation-Graph Algorithm

## 1. Goal

The system does not primarily need an absolute global map. It needs a consistent **relative configuration of the robot fleet** that can support centreline generation, slot assignment and docking planning.

## 2. Observation model

When robot `i` observes robot `j`, the vision system produces an edge containing relative geometric information such as:

```text
observer = i
target = j
relative x
relative y
relative yaw
range
```

The fleet can therefore be represented as a directed or bidirectional observation graph.

Example:

```text
Robot 1 ─────> Robot 3
   │              │
   └────> Robot 2 ┘
```

## 3. Anchor-frame map

A robot can be chosen as the anchor, conceptually:

```text
Robot 1 = (0, 0, 0)
```

Relative transforms can then be propagated through the observation graph to estimate the poses of the remaining robots in this common frame.

## 4. Intended pipeline

```text
scan observations
      ↓
filter / validate observations
      ↓
build relative observation graph
      ↓
select anchor frame
      ↓
propagate relative robot poses
      ↓
shared local configuration
      ↓
centreline / slot planning
```

## 5. What was implemented / explored

The project reached practical prototypes for:

- saving scan observations;
- estimating target position from scan heading, marker range and marker-related orientation data;
- generating a relative vehicle map for the three-robot experiment;
- using the resulting geometry to generate centreline-related planning targets.

## 6. What was not completed

The project did **not** complete a fully optimised multi-robot SLAM / pose-graph backend.

In particular, the final system should not be described as having completed:

- nonlinear pose-graph optimisation;
- factor-graph optimisation;
- robust global loop-closure;
- uncertainty-aware fusion across all observations.

Those are possible future extensions.

## 7. Key experimental issue

The original map formulation assumed that a scanning robot could rotate while keeping its translational position effectively fixed.

On the borrowed TurtleBot platforms, nominal in-place turns introduced both yaw error and translational drift. Therefore observations collected at different headings were not guaranteed to share the same scanner origin.

This undermined the simple fusion model and became one of the main reasons the project did not continue forcing a fully autonomous closed-loop global map on the temporary platforms.
