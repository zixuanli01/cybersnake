# Media and Evidence Index

This is a logical index of media known from the project discussion. It is not a claim that every item is already copied into this archive folder.

## A. Real experiment video

### 1. Onboard ArUco / first-person vision video

Purpose:
- demonstrates real onboard camera operation;
- shows ArUco detection in motion;
- shows ID / range-style overlay;
- useful as evidence that the vision pipeline is not only a static screenshot.

### 2. Three-robot physical movement / docking-sequence video

Purpose:
- shows the three borrowed robot platforms operating physically;
- demonstrates real multi-robot movement and sequence execution;
- should be labelled as physical validation rather than full autonomous docking if the sequence depends on manual confirmation / fixed scripts.

## B. Real vision evidence

### ArUco detection screenshot

Known content:
- visible target marker;
- ID 1;
- displayed distance around 1 m in one recorded frame;
- centre / detection overlay.

Purpose:
- poster / video evidence of onboard detection at practical range.

### 10 / 20 / 30 / 40 cm calibration reference images

Purpose:
- range-calibration evidence;
- useful for documenting empirical focal-length estimation.

### Multi-angle scan frames

Known sets include:
- historical 12-direction scan frames;
- repeated Car 3 180° scans;
- 15°-increment scans;
- saved raw scan evidence and JSON checkpoints.

Purpose:
- reproducibility and failure diagnosis.

## C. Planning / map evidence

### Relative vehicle map JSON

Purpose:
- stores at least one relative-position estimate from the three-robot workflow.

### Pose-map and approach-path visualisation

Purpose:
- illustrates anchor-frame observations;
- centreline targets;
- planned approach paths.

## D. Hardware / electrical design media

### PCB renders

Known assets include blue / V2-style custom PCB renders with multiple switching devices and connectors.

Purpose:
- show that power reconfiguration was designed at hardware level rather than only verbally proposed.

### Reconfigurable battery topology diagram

Known asset:
- six battery icons in a switch network between positive and negative rails.

Purpose:
- explain conceptual series / parallel / fault-isolation topology.

### Historical robot exploded view

Purpose:
- mechanical / architecture history only;
- should not be presented as the exact final 2026 hardware if it shows older Raspberry Pi hardware or superseded construction.

## E. Concept visualisation assets

### Standard four-wheel modular robot render

Purpose:
- consistent visual identity for concept video / poster;
- not physical validation evidence.

### Distributed exploration / reassembly / rescue concept renders or AI video

Purpose:
- illustrate intended future system behaviour;
- should be labelled `Concept Visualization` or `Future Concept`.

## F. Final communication artifacts

Archive copies should include, when finalised:

- final SURF poster source;
- final poster PDF / JPG;
- final optional project video;
- final presentation / progress deck;
- final public Git repository snapshot / release tag.

Known final communication files in the project media collection include:

- `SURF_software_poster_v2_editable.pptx` — editable software-team poster source;
- `V1.2-Final-POSTER-SURF-2026.pdf` — final poster PDF record;
- `CYBERSNAKE_Scientific_Poster_A1.pptx` — A1 poster source;
- `Video.mp4` and `soft final.mp4` — final / software communication video candidates;
- physical experiment clips and selected PCB / scan images.

These files should be copied into a public repository only after size, privacy, ownership and evidence-label checks.

## G. Group-meeting presentation record

The algorithm-design chronology is documented by four decks:

1. `Cyber_Snake_Docking_Strategy_V1.pptx`;
2. `组会3_AprilTag_多车对接策略 - Repaired.pptx`;
3. `03.pptx`;
4. `04.pptx`.

Their progression is summarised in `PROJECT_TIMELINE.md` and `SOURCE_RECORDS.md`. The decks stop before the later temporary three-robot validation, so they must not be treated as a complete record of the physical phase.

## H. Public-release privacy check

Before publishing any photo or video:

- inspect backgrounds for people and private information;
- remove credentials, QR codes or network details if any;
- avoid exposing SSH usernames / IP addresses;
- distinguish real experiment media from AI concept media.
