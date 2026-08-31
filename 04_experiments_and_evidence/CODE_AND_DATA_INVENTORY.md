# Code and Data Asset Inventory

This document summarises the raw development workspace at closeout. It is an inventory, not a recommendation to publish every file.

## 1. Snapshot

The working snapshot contains roughly 100 MB and more than 300 files. Most space is in the development `work` area; operator launchers, action scripts and selected outputs occupy a smaller `outputs` area.

## 2. Main code families

| Area | Purpose | Closeout status |
|---|---|---|
| `robot_minimal_stage` | Camera, OpenCR motor access, safety, ArUco, scan and approach baseline | Core single-robot hardware abilities physically exercised |
| `fleet_readonly` | Read-only polling and common fleet geometry | Useful safe observation layer |
| `fleet_control` | Scan agents, geometry, relative map, planning, motion agents and coordinator | Main multi-robot prototype; not a completed autonomous executor |
| `car1_vision` | RAW10 / V4L2 camera compatibility and ArUco service | Platform-specific adapter work |
| `car1_docking` | Car 1 search / approach experiments | Experimental |
| `car3_visual_baseline` | Picamera2 / ArUco baseline | Partly duplicates the minimal stage |
| `car3_map_frames` | Historical multi-angle frames | Evidence and diagnosis, not all suitable for Git |
| operator scripts | WASD, scan, movement, forward and inverse action sequences | Useful history; must be parameterised before release |

## 3. High-value assets to preserve

- camera and marker-detection code;
- pose-estimation and calibration utilities;
- motor safety, watchdog and stop behaviour;
- scan state-machine logic;
- observation and coordinate-transform code;
- relative-map, centreline, slot and approach-path planners;
- selected representative images, JSON observations and plan visualisations;
- documentation of failed assumptions and platform differences.

## 4. Items to exclude from public Git

- private and project-specific SSH keys;
- real internal IP addresses, usernames and personal absolute paths;
- local virtual environments, caches and bytecode;
- vendored binary wheels where normal dependency installation is possible;
- raw camera binary dumps and empty debug frames;
- duplicated ZIP handoffs and duplicated source directories;
- unreviewed logs and runtime JSONL files;
- unreviewed laboratory photos or video backgrounds;
- stale configurations whose vehicle IDs no longer match the physical platforms.

## 5. Known cleanup decisions

- treat historical Car 2 / Car 3 address swaps as configuration history, not permanent identity;
- reconcile controller baud-rate statements with the code selected for release;
- fix or document action-limit mismatches in coordinator recovery turns;
- keep one canonical copy of shared camera/motor modules;
- convert fleet and vehicle settings to example files plus local ignored overrides;
- retain a small curated evidence set instead of every scan frame.

## 6. Suggested clean package ownership

```text
src/cybersnake/
├── robot/          # low-level motion and safety
├── vision/         # camera, fiducial detection and pose
├── localisation/   # observations, transforms and map
├── planning/       # centreline, slots, paths and sequence
├── fleet/          # clients, scanner state and coordinator
└── adapters/       # camera and base-specific integrations
```

The raw folder layout should be preserved in a private snapshot or release artifact before any responsibility-based source refactor.

