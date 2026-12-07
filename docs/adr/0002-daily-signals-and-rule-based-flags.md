# ADR 0002: Monitor daily recovery signals with explainable rule-based flags

**Status:** Accepted · **Date:** 16 November 2026 (version 0.3.0) · Recorded retrospectively in December 2026

## Context

Version 0.1.0 judged single readings against fixed vital-sign limits: heart rate above 110 was high risk, above 95 moderate risk, and sleep under 5 hours moderate risk.

Version 0.3.0 narrowed the project to the first six weeks at home after a total knee replacement. Recovery there is a trend over weeks, not one abnormal reading. The questions a GP asks are:

- Is this patient walking more each week?
- Could a complication such as an infection be starting?
- Is pain under control?

A GP reviewing many patients needs to see quickly who needs attention and why. There are no real patient outcomes to learn from: all data is synthetic.

## Options considered

1. **Fixed limits on individual readings,** as in version 0.1.0. Simple, but blind to the recovery stage and to the person: a resting heart rate of 75 can be normal for one patient and a worrying rise for another.
2. **Continuous vital signs combined into one risk score** (for example green, amber, red). Rich data and easy to sort by, but hard to collect reliably from consumer devices, and the score hides which signal caused the concern.
3. **A machine-learning risk model on wearable data,** as in Ramkumar et al. (2019). It can find patterns no rule describes, but needs labelled data from real patients, and its output is hard to explain.
4. **Daily signals judged by named rules.** One reading per patient per day, judged against an expected trajectory and the patient's own baseline, with each flag giving its reason.

## Decision

Option 4.

- **Four daily signals:**
    - steps, resting heart rate and sleep hours, from a consumer wearable through HealthKit or Health Connect;
    - a 0–10 pain score, reported by the patient.
- **Three flags**, each returning `clear`, `flagged` or `pending` with a one-line reason such as "Resting HR +14 BPM above baseline for 3 days":
    - **Mobilisation:**
        - the 7-day mean of steps is below the expected band for that recovery week, or there is no weekly gain after day 14;
        - the band follows published consumer-wearable cohorts, which show a trough of about 3,700 steps a day in the first month (Cleveland Clinic, 2026);
        - it is scaled by ×0.85 for patients who walked with a stick before surgery and ×0.70 for a frame.
    - **Complication:**
        - resting heart rate at least 10 BPM above the patient's baseline (the mean of their first three days) on 3 consecutive days;
        - wearable resting heart rate is known to rise with illness (Radin et al., 2020).
    - **Pain:**
        - pain of 7 or more on 3 days, or under 5 hours' sleep with pain of 5 or more on 3 nights;
        - long-term pain is common after knee replacement (Beswick et al., 2012).
- Patients are ranked by number of flags, then by recovery day.

## Consequences

- **Good:**
    - Each signal answers a question the GP actually asks, and every flag explains itself.
    - Baselines are personal rather than population-wide.
    - The rules are deterministic and unit-tested (21 alert-service tests).
    - In 500 seeded replays of each designed deterioration, every one was flagged. In 1,000 replays of normal recoveries, 6.5% of runs raised a false flag, which was 0.2% of patient-days.
- **Bad:**
    - The thresholds are not clinically validated. They are prompts for GP review, not a diagnosis.
    - Step counts from consumer wearables are unreliable for patients using gait aids (Kooner et al., 2024).
    - The complication flag needs three days of data first, and the pain signal depends on daily check-ins.
    - The rules miss any pattern they don't describe. A learned model could later sit alongside them as a second opinion.

## References

Beswick, A.D. et al. (2012) 'What proportion of patients report long-term pain after total hip or knee replacement for osteoarthritis? A systematic review of prospective studies in unselected patients', *BMJ Open*, 2(1), e000435. doi:10.1136/bmjopen-2011-000435.

Cleveland Clinic (2026) *Wearable-device data challenge assumptions about recovery after total knee arthroplasty*. Consult QD, 14 May. Available at: https://consultqd.clevelandclinic.org/wearable-device-data-and-recovery-after-total-knee-arthroplasty (Accessed: 4 December 2026).

Kooner, P. et al. (2024) 'Commercially available activity monitors such as the Fitbit Charge and Apple Watch show poor validity in patients with gait aids after total knee arthroplasty', *Journal of Orthopaedic Surgery and Research*, 19(1), 404. doi:10.1186/s13018-024-04892-9.

Radin, J.M. et al. (2020) 'Harnessing wearable device data to improve state-level real-time surveillance of influenza-like illness in the USA: a population-based study', *The Lancet Digital Health*, 2(2), pp. e85–e93. doi:10.1016/S2589-7500(19)30222-5.

Ramkumar, P.N. et al. (2019) 'Remote patient monitoring using mobile health for total knee arthroplasty: validation of a wearable and machine learning-based surveillance platform', *The Journal of Arthroplasty*, 34(10), pp. 2253–2259. doi:10.1016/j.arth.2019.05.021.
