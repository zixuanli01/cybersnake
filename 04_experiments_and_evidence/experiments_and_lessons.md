# Physical Experiments and Engineering Lessons

## 1. Purpose of the physical phase

The physical phase did not attempt to redefine the project as a three-robot system. It used three borrowed, mature mobile platforms to validate core software links after the intended six custom vehicles were unavailable.

The main questions were:

- can each onboard camera acquire usable frames and detect the intended fiducials?
- can the system report ID, range and pose-related quantities?
- can a vehicle stop at scan checkpoints and save evidence?
- can three heterogeneous bases be controlled safely through a common workflow?
- can observations feed a relative-map and centreline-planning prototype?
- can robots execute a one-at-a-time sequence under explicit safety confirmation?

## 2. Vision experiments

Physical work included:

- browser video streams with fiducial overlays;
- highlighted marker boundaries and ID display;
- approximate range and tilt output;
- 10, 20, 30 and 40 cm reference images for one camera;
- longer-range detection tests;
- 30° and 15° checkpoint scans;
- repeated multi-view image capture;
- saved scan JSON and frame evidence.

The tests demonstrated useful detection and approximate relative measurement. They did not establish a single high-accuracy calibration shared by all three cameras.

## 3. Control experiments

The testbed work included:

- Raspberry Pi to OpenCR / base communication;
- safe low-speed motor initialisation;
- zero-velocity stop and watchdog behaviour;
- WASD teleoperation;
- timed / distance-labelled translation primitives;
- parameterised turn primitives;
- segmented turns with pauses;
- forward and inverse action scripts;
- sequential one-robot-at-a-time movement.

The scripts were valuable for integration and demonstration, but most translation and turning primitives remained open loop.

## 4. Relative-map and planning experiments

The project created or exercised prototypes for:

- retaining multi-angle observations;
- converting marker pose toward robot-centre pose;
- estimating other vehicles relative to a scanning vehicle;
- generating an anchor-frame three-vehicle map;
- assigning centreline slots;
- generating staged / polyline approach paths;
- producing plan reports before movement.

These outputs support the architecture, but inconsistent scanner motion prevented a reliable fully autonomous physical map-and-dock loop.

## 5. Critical failure mode: nominal in-place rotation

The mapping design assumed:

```text
scanner translation = 0
scanner yaw changes by the commanded increment
```

The borrowed platforms instead showed:

```text
scanner translation ≠ 0
actual yaw ≠ commanded yaw
```

Representative problem cases included approximately 2–5 cm translation during accumulated turns. Two observations expected to share a scanner origin could therefore imply target centres separated by several centimetres.

## 6. Why this matters mathematically

If scan `k` is interpreted using an assumed scanner pose `T_A_S(k)` while the real scanner has drifted, then the reconstructed target pose

```text
T_A_target(k) = T_A_S(k) × T_S_target(k)
```

inherits both the scanner yaw error and unmodelled scanner translation. Averaging detections cannot remove a systematic error caused by using the wrong scanner transform.

The correct solution is to estimate scanner motion from encoders, IMU or another localisation source, not merely to retune the pixel-to-distance equation.

## 7. Integration incidents and configuration drift

The raw experimental history also contains platform-specific issues:

- different cameras and acquisition stacks;
- different controller initialisation behaviour;
- robot-specific turn compensation;
- historical changes in vehicle numbering / network configuration;
- stale handoff notes and inconsistent baud-rate statements;
- an incorrect firmware concern around a platform with an attached manipulator.

These incidents reinforce the need for versioned per-robot configuration and hardware identity checks. Historical IP addresses, usernames and action scripts must not be treated as permanent vehicle identity.

## 8. Decision at closeout

The team chose not to present manually confirmed scripts or an unstable map as a completed autonomous docking result.

The defensible outcome is:

- core perception and control links physically validated;
- active scanning and sequential motion demonstrated;
- planning and map generation exercised as prototypes;
- platform-induced inconsistency identified;
- full closed-loop docking left incomplete.

## 9. Transferable lesson

The algorithm's ideal requirement—a robot that rotates repeatably about a stable centre—is reasonable for a purpose-built validation platform. The temporary testbed did not satisfy it. Future hardware should therefore be designed or instrumented to meet the motion-model assumption, while the software should still estimate and correct residual motion rather than assume perfection.

