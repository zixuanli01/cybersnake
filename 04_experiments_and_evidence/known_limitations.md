# Known Experimental Limitations

This document records technical limitations observed or identified during the project. It is not a project reflection.

## 1. Open-loop turning error

Nominal in-place rotation on the borrowed TurtleBot platforms was not repeatable enough for the original scan model.

Observed issues included:

- angular error relative to commanded turn;
- robot-dependent turning behaviour;
- sensitivity to time-based calibration;
- floor / tyre interaction effects.

## 2. Translation during nominal in-place rotation

A critical issue was that rotation also caused non-negligible translational drift.

Observed drift was on the order of **approximately 2–5 cm** in problematic cases.

This breaks the simplifying assumption:

```text
scanner position fixed
scanner yaw changes only
```

## 3. Multi-view inconsistency

Two observations separated by roughly 30° of nominal scanner rotation could imply target-centre estimates differing by around several centimetres, with a representative discrepancy of roughly **5 cm** discussed during testing.

Because the scanner origin itself had moved, simple multi-angle observation fusion became ambiguous.

## 4. Camera calibration limitations

The prototype used approximate intrinsics in some stages. Different borrowed robots also used different cameras.

This introduces systematic range and pose error if measurements are treated as if all cameras shared one calibration.

## 5. Marker mounting error

Any difference between the assumed marker-to-robot transform and the real installation creates robot-position and yaw error.

The borrowed platforms did not provide a perfectly standardised marker installation.

## 6. Wheel slip and motion model error

Open-loop differential-drive motion is affected by:

- wheel slip;
- caster dynamics;
- floor friction;
- battery state;
- individual motor / controller differences.

The result is accumulated pose error during both translation and rotation.

## 7. Human confirmation remained in the loop

The final multi-robot physical sequences used explicit human confirmation and safety gating. They were not a fully autonomous closed-loop execution pipeline.

## 8. Final autonomous docking not completed

The project should not claim completion of fully autonomous three-robot or six-robot closed-loop docking.

A precise statement is:

> Key perception, control, active scanning, relative-localisation, planning and sequential-motion elements of the six-robot concept were physically validated on a three-TurtleBot platform, while full closed-loop docking remained incomplete.

## 9. Implication for future implementation

A future platform should reduce reliance on time-calibrated open-loop turning and should combine:

- calibrated vision;
- wheel odometry;
- optional inertial sensing where practical;
- short-range final-approach sensing;
- passive mechanical alignment;
- connection confirmation.
