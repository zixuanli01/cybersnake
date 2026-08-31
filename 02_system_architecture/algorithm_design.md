# Active Scanning, Mapping and Docking Algorithm

## 1. Design objective

The algorithm coordinates six autonomous modular robots using onboard fiducial observations and without an overhead camera. Its purpose is to discover the fleet configuration first, then generate a common reassembly plan, and only then begin large robot motion.

## 2. Core state sequence

```text
INITIALISE
    ↓
SELECT_SCANNER
    ↓
PRIMARY_SCAN
    ↓
CHECK_COVERAGE
    ├── complete ───────────────→ BUILD_MAP
    └── incomplete
            ↓
      EXPOSE_HIDDEN_TAGS
            ↓
        RECOVERY_SCAN
            ↓
      CHECK_COVERAGE
            ├── complete ───────→ BUILD_MAP
            └── incomplete
                    ↓
             SELECT_NEXT_SCANNER
                    └────────────→ PRIMARY_SCAN

BUILD_MAP
    ↓
GENERATE_CENTRELINE
    ↓
ASSIGN_SLOTS
    ↓
PLAN_SEQUENCE
    ↓
MOVE_ONE_ROBOT
    ↓
RESCAN_AND_CORRECT
    ↓
FINE_APPROACH_AND_DOCK
```

## 3. Scanner semantics

At any instant, only one vehicle acts as the active scanner. Non-scanning vehicles remain stationary unless the recovery rule explicitly asks one vehicle to rotate to expose its marker.

The scanner state must retain:

- every robot already scanned;
- every target detected by any completed scan;
- the current observation set for each target;
- scan heading and image metadata;
- which hidden targets have already performed a tag-exposure rotation.

Coverage and expansion failure are distinct concepts:

```text
unobserved targets = all target IDs − detected target IDs
expansion candidates = detected target IDs − scanned robot IDs
```

If no expansion candidate exists, the scan graph cannot grow from the current observations even if some target IDs remain unobserved.

## 4. Primary scan

The mature design uses a relatively central vehicle as the first scanner.

Recorded nominal parameters:

- 360° total scan;
- 15° heading increments;
- 24 headings;
- two frames per heading;
- stop before capture;
- retain observations from all headings.

Duplicate frames help reject transient blur or missed detections. Repeated detections of the same target should be fused using the scan heading, target pose and observation quality rather than counted as new robots.

## 5. Recovery strategy

When the first scan does not detect every expected target:

1. unseen vehicles rotate in place to expose their rear/side marker;
2. the current scanner repeats the scan;
3. if coverage remains incomplete, choose a detected but not-yet-scanned robot as the next scanner;
4. retain all previous observations and add the new scanner's observations;
5. stop when all expected IDs are detected, the scan-session limit is reached, or no valid expansion candidate remains.

The selection baseline retained at the final recorded simulation checkpoint was the simpler farthest-first V1 policy because the more complex V2 score did not establish a reliable improvement in the reported stress test.

## 6. Observation representation

Each successful detection should become a relative observation:

```python
RelativeObservation(
    observer_id,
    target_id,
    x,
    y,
    yaw,
    distance,
    timestamp,
    confidence,
)
```

The observation refers to the target robot body or docking frame after applying the calibrated camera-to-marker and marker-to-body transforms.

## 7. Relative-map construction

Observations form a directed graph. One robot is selected as the anchor at pose `(0, 0, 0)`. Relative transforms are propagated into the anchor frame to obtain an initial fleet map.

The project reached propagation and prototype map generation. A production version should optimise all observations jointly using weighted least squares, robust pose-graph optimisation or a factor graph.

## 8. Centreline and slot planning

The target shape is a common centreline with one pose slot per robot. Planning includes:

1. choose the centreline orientation and position;
2. generate evenly spaced target poses;
3. assign robots to slots using distance and orientation cost;
4. generate collision-conscious polylines or staged approach paths;
5. choose an order that moves one robot at a time.

The temporary three-robot tests used a reference line based on the anchor vehicle's camera/heading geometry. The general six-robot algorithm should keep the line-generation rule configurable.

## 9. Coarse-to-fine execution

The planned final controller is closed loop:

```text
coarse scan and map
→ move toward an approach waypoint
→ stop
→ rescan target / mini-tag
→ update pose
→ slow final approach
→ passive mechanical alignment
→ connection confirmation
```

The project designed this process but did not complete the full autonomous physical loop.

## 10. Simulation evidence boundary

The recorded final design phase used 10,000-scene batches to evaluate detection coverage and scanner recovery. A reported 1.5 m study improved from approximately 91.96% to 98.59% after recovery scans and scanner handoff. A separate 2 m stress test did not show V2 outperforming V1.

These are offline algorithm results. They do not prove physical scan accuracy, platform repeatability or autonomous docking.

