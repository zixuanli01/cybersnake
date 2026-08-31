# CyberSnake

**A vision-based autonomous localisation, coordination and docking framework for reconfigurable modular robots.**

CyberSnake targets a **six-module autonomous robot system**. The software architecture follows a sense-first workflow: robots actively scan while remaining in place, convert fiducial observations into robot-relative poses, build a shared relative map, generate a common centreline, assign docking slots, and then move sequentially toward reassembly.

The three borrowed mobile robots used near the end of the project were a **temporary physical validation platform**. They did not replace the six-robot objective. They allowed the team to test camera acquisition, ArUco recognition, relative pose estimation, staged scanning, base control, planning prototypes and sequential movement after the intended custom mechanical platform could not be delivered in time.

## Project in one diagram

```text
SIX-ROBOT TARGET SYSTEM

Onboard camera
      ↓
Fiducial detection and relative pose
      ↓
Relative observation graph
      ↓
Anchor-frame fleet map
      ↓
Common-centreline generation
      ↓
Slot assignment and approach planning
      ↓
One robot moves at a time
      ↓
Near-dock rescan and fine approach
      ↓
Mechanical / magnetic docking
      ↓
Reconfigurable robot structure
```

## What the project established

- a six-robot active-scanning and sequential-docking architecture;
- a progression from direct two-robot alignment to `Scan → Map → Plan → Dock`;
- a central-scanner strategy with 15° checkpoints, duplicate images and recovery scans;
- simulation-based comparison of scanner-selection strategies;
- onboard fiducial detection and approximate relative localisation;
- marker-to-robot and robot-to-docking-frame geometry;
- observation-graph, centreline, slot-assignment and approach-path prototypes;
- safe low-speed base control, manual teleoperation and scripted sequential motion on three mature mobile platforms;
- an evidence-backed explanation of why open-loop TurtleBot rotation was insufficient for final closed-loop docking.

## Honest completion boundary

The project did **not** complete six-robot physical reassembly or fully autonomous closed-loop docking. The borrowed platforms introduced yaw error and approximately centimetre-scale translation during nominal in-place turns, violating the fixed-scanner assumption used by the mapping algorithm. The team therefore stopped short of presenting a scripted or unstable sequence as a completed autonomous system.

Recommended public description:

> A six-robot autonomous reconfiguration framework with key perception, control, active-scanning, relative-localisation, planning and sequential-motion components physically validated on three mature mobile robot platforms; full closed-loop autonomous docking remains future work.

## Code included

- [Six-robot simulation](software/six_robot_simulation/README.md) — active scanner selection, recovery scans, V1/V2 comparison, compact results and 20 passing automated tests.
- [Temporary three-robot validation](software/turtlebot_validation/README.md) — camera, ArUco, OpenCR/motor safety, fleet observations, relative-map planning and platform adapters.
- [Sanitised example configuration](configs/README.md) — no live IP addresses, usernames, passwords or SSH key paths.
- [Selected evidence](examples/selected_evidence/README.md) — one real scan frame and one explicitly limited prototype relative-map example.

Hardware-control code is a research prototype and must be recalibrated and safety-checked for the actual vehicle before execution.

## Posters and videos

![CyberSnake software poster preview](presentations/final_poster/SURF_software_poster_v2_preview.png)

- [Final SURF project poster (PDF)](presentations/final_poster/Final-POSTER-SURF-2026.pdf)
- [Editable software-team poster (PPTX)](presentations/final_poster/SURF_software_poster_v2_editable.pptx)
- [Rendered software-team poster (PDF)](presentations/final_poster/SURF_software_poster_v2.pdf)
- [CyberSnake project demonstration video](media/videos/CyberSnake_project_demo.mp4)
- [V1 top-down scanner-selection animation](media/videos/v1_topdown_scan_animation.mp4)

The project demonstration is a communication artifact covering the wider project. The scanner animation is a simulation visualisation. Neither is evidence of completed six-robot autonomous physical docking; the verified completion boundary remains the one stated above.

## Archive reading order

1. [CLOSEOUT_SUMMARY.md](01_project_overview/CLOSEOUT_SUMMARY.md) — final outcome and research contribution.
2. [PROJECT_TIMELINE.md](01_project_overview/PROJECT_TIMELINE.md) — six phases from the first docking concept to project closure.
3. [PROJECT_STATUS_MATRIX.md](01_project_overview/PROJECT_STATUS_MATRIX.md) — verified, partial, designed and incomplete capabilities.
4. [SOURCE_RECORDS.md](01_project_overview/SOURCE_RECORDS.md) — the four group-meeting decks and later evidence boundary.
5. [six_robot_system_design.md](02_system_architecture/six_robot_system_design.md) — intended system architecture.
6. [algorithm_design.md](02_system_architecture/algorithm_design.md) — scan, map, planning and docking algorithms.
7. [experiments_and_lessons.md](04_experiments_and_evidence/experiments_and_lessons.md) — physical validation and engineering findings.
8. [future_work.md](05_future_and_hardware/future_work.md) — the path to a reliable next-generation platform.
9. [UPLOAD_TO_GIT.md](UPLOAD_TO_GIT.md) — exactly what belongs in the Git repository and a command template.

The remaining documents provide coordinate-frame, vision, centreline, platform, power-reconfiguration and limitation details. [ARCHIVE_MANIFEST.md](ARCHIVE_MANIFEST.md) gives the complete directory map.

## Repository status

This directory is a **Git-ready closeout snapshot** containing documentation, sanitised source code, tests, example configuration and selected evidence. Raw development files, credentials, private network settings, generated binaries and redundant experimental artifacts remain excluded. See [GIT_RELEASE_GUIDE.md](06_git_release/GIT_RELEASE_GUIDE.md).
