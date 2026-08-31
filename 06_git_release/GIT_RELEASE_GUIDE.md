# Git Repository Release Guide

## 1. Recommended repository identity

Suggested description:

> Vision-based active scanning, relative localisation and sequential docking research prototype for a six-module reconfigurable robot, with key components physically validated on three temporary mobile platforms.

Do not describe the repository as a completed six-robot autonomous docking system.

## 2. Recommended public tree

```text
cybersnake/
├── README.md
├── README.zh-CN.md
├── LICENSE                         # choose explicitly before publication
├── .gitignore
├── pyproject.toml                  # or requirements.txt for the first release
├── configs/
│   ├── aruco.example.yaml
│   ├── fleet.example.yaml
│   └── vehicles/
│       ├── robot_1.example.yaml
│       ├── robot_2.example.yaml
│       └── robot_3.example.yaml
├── src/
│   └── cybersnake/
│       ├── robot/
│       ├── vision/
│       ├── localisation/
│       ├── planning/
│       ├── fleet/
│       └── adapters/
├── scripts/
│   ├── operator/
│   └── diagnostics/
├── tests/
├── examples/
│   ├── selected_evidence/
│   └── sample_observations/
└── docs/
    ├── project_timeline.md
    ├── system_design.md
    ├── algorithm_design.md
    ├── coordinate_frames.md
    ├── vision_localisation.md
    ├── docking_strategy.md
    ├── experiments_and_lessons.md
    ├── known_limitations.md
    ├── future_work.md
    └── power_reconfiguration.md
```

## 3. Mandatory security cleanup

Before the first `git add`:

1. move every private SSH key completely outside the repository;
2. remove real IP addresses, hostnames, usernames and personal absolute paths;
3. replace vehicle connections with command-line arguments, environment variables or ignored local configuration;
4. inspect JSON, JSONL, shell/command launchers and handoff notes for network details;
5. run a secret scanner over both tracked and untracked files;
6. review images and videos for people, location information, screens and credentials.

Never rely on `.gitignore` to protect a secret that has already been committed.

## 4. Suggested `.gitignore`

```gitignore
.DS_Store
*.swp
__pycache__/
*.py[cod]
.venv/
.env
.env.*
!.env.example

# Credentials
*_ed25519
*_ed25519.pub
*_rsa
*.pem

# Local / generated artifacts
vendor/
*.whl
*.bin
*.bgr
*.zip
*.jsonl
*_runs/
scan_photos/
plan_report.json
plan_stdout.json
```

Do not globally ignore all JSON or command scripts: sanitised example configurations and reusable launchers are useful repository assets.

## 5. Refactor strategy

Use two preservation layers:

- **Private raw snapshot:** unchanged historical workspace, including evidence needed for reproducibility and audit.
- **Public research repository:** cleaned, deduplicated, parameterised source plus selected evidence and this closeout documentation.

For the first public version, preserving imports and moving only clearly separable modules is safer than performing a large untested refactor. The responsibility-based `src/cybersnake` layout can follow in a second verified commit.

## 6. Suggested commit sequence

1. `docs: add project scope, timeline and completion boundary`
2. `chore: add gitignore and example configuration`
3. `feat: add validated single-robot vision and control baseline`
4. `feat: add active scan and observation model`
5. `feat: add relative map and centreline planning prototypes`
6. `test: add selected offline examples and regression tests`
7. `docs: add physical experiment evidence and limitations`

## 7. Release checklist

- [ ] public one-line description states six-robot target and three-robot temporary validation;
- [ ] no claim of completed autonomous docking;
- [ ] no credentials or private network details;
- [ ] source dependencies are reproducible without vendored caches;
- [ ] selected media are labelled real experiment, simulation or concept;
- [ ] per-robot configurations are examples, not live machine settings;
- [ ] status matrix matches the README;
- [ ] license has been selected intentionally;
- [ ] a clean clone can run the documented offline tests.

