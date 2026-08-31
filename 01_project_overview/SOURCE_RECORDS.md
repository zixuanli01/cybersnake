# Source Records and Evidence Boundary

## 1. Group-meeting presentation sequence

The following four presentations document the algorithm-design phase in chronological order:

| Folder | Presentation | Main contribution |
|---|---|---|
| `01` | `Cyber_Snake_Docking_Strategy_V1.pptx` | Two-robot direct alignment, camera + fiducial baseline, first docking interface concept |
| `02` | `组会3_AprilTag_多车对接策略 - Repaired.pptx` | AprilTag relative pose, anchor scan, target-exposure recovery, marker-to-docking-point geometry |
| `03` | `03.pptx` | ArUco localisation pipeline, six robots localise before motion, `Scan → Map → Plan → Dock` |
| `04` | `04.pptx` | Orange Pi Zero 2W selection, 15° active scan, recovery scanner strategy, simulation comparison, final workflow |

## 2. Exact presentation cutoff

The four-deck record stops at the point where:

- the six-robot workflow had been designed;
- the active-scan strategy had been simulated;
- scanner-selection approaches had been compared;
- the intended compact vision computer had been selected;
- the team was waiting for the new modular vehicle platform to begin closed-loop physical validation.

The decks do **not** continuously record the later temporary three-robot phase.

## 3. Later evidence sources

The post-presentation history is supported by:

- source code and configuration files from the camera, vision, motion and fleet-control work;
- saved scan frames and calibration images;
- relative-map, planner and action-sequence outputs;
- motion and diagnostic scripts;
- video-stream and physical-motion evidence;
- operator logs and discussion records explaining the platform transition and observed failure modes.

## 4. Evidence labels used by this archive

- **Validated** — direct physical or repeatable software evidence exists.
- **Prototype / Partial** — implemented or exercised, but not reliable or complete enough for a final-system claim.
- **Simulated** — evaluated in offline simulation, not equivalent to physical validation.
- **Designed** — architecture or algorithm was specified but not completed in the final physical system.
- **Blocked** — planned work could not proceed because a dependency, especially the custom mechanical platform, was unavailable.
- **Future work** — explicitly retained as the next architecture rather than presented as a result.

## 5. Historical terminology note

Early presentations use AprilTag terminology, while later presentations and physical code use ArUco. The surviving records do not establish the exact design decision behind the transition. The archive therefore preserves the terminology of each phase and treats `DICT_4X4_50` ArUco with 60 mm markers as the later implemented configuration.

## 6. Public-release rule

Concept illustrations, simulations, real experiments and scripted demonstrations must be labelled separately. A physical sequence that required manual confirmation or fixed scripts is evidence of sequential-motion validation, not evidence of fully autonomous docking.

