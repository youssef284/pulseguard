# ADR 0003: Use a recovery simulator instead of real wearable data

**Status:** Accepted · **Date:** 16 November 2026 (version 0.3.0) · Recorded retrospectively in December 2026

## Context

A student prototype has no patients, devices or ethics approval, and health data is special-category data under GDPR. Demonstrations and evaluation also need deteriorations that happen on cue. Real wearable data through a patient phone app (HealthKit and Health Connect) is planned for later.

## Options considered

1. **Real wearable data from volunteers.** Realistic, but it brings consent and data-protection obligations, and healthy volunteers don't deteriorate on cue.
2. **A public dataset.** Real data, but it would have to match this patient group, and it still couldn't decide when a deterioration happens.
3. **A simulator.** Synthetic patients follow the published step-recovery curve, and some drift off it on purpose.

## Decision

Option 3.

- The simulator replays 42 days for five synthetic patients.
- Three patients drift on purpose, each triggering a different flag: a step plateau, a rising resting heart rate, and a pain flare with poor sleep.
- It runs as its own container and posts each day's readings to the same telemetry API a phone app would use.

## Consequences

- **Good:**
    - Demonstrations and evaluations can be repeated, including seeded replays.
    - No personal data is involved.
    - Replacing the simulator with a phone app needs no change to telemetry.
- **Bad:**
    - The evaluation shows the rules catch the patterns the simulator was designed to produce. It says nothing about clinical accuracy.
    - Real-world problems, such as a watch not being worn or days missing, are not modelled.
