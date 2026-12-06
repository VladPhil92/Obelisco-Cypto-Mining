# RC17 — Scientific measurement & energy evidence

RC16 ceaa26273e32f9d9ce43658ed5ff7e999f858c54: seven workflows, 28/28 jobs passed; native delivery and provenance run 47646496802. RC14 acceptance on user-reported Windows remains the local analytical baseline. RC15/16 have not been independently tested on that user's machine.

RC17 adds a read-only CLI analysis of recorded whole-system wall energy intervals. No new runtime dependencies, no workload, mining, hardware control, networking, live sensor polling, or calibration claims. Existing twelve workbench modules and nine fixtures unchanged. The command does not create or modify a workspace.

    Obelisco.exe measurement-study --example
    Obelisco.exe measurement-study --input PATH_TO_RECORD.json

The explicit example is synthetic. User-provided records may be synthetic or operator_declared_external_meter, never automatically certified. The following is a synthetic illustration only, not a measured observation:

    {"schema":1,"source":"synthetic","scope":"whole_system_wall","intervals":[{"started_at_utc":"2026-01-01T12:00:00Z","ended_at_utc":"2026-01-01T12:10:00Z","energy_wh":5,"energy_error_wh":0.2,"duration_error_seconds":1,"temperature_c":23,"temperature_location":"ambient","temperature_error_c":0.5}]}

Exact keys, strict JSON, max 256000 bytes, 1–120 chronological nonoverlapping intervals. RC15 meter validation for timestamps, energy and temperature location. Absolute energy and duration errors declared per interval; duration error must be smaller than interval. Temperature error required only for a temperature value. Do not use zero to represent unknown instrument error. Obtain bounds from applicable meter specification, range and actual conditions; absent trustworthy error information, do not claim a verified bound. All reports retain source, file digest (for input), per-interval values, covered duration, gap duration, and uncertainty method. Energy lower bound clipped at zero, summed interval lower and upper energy and time limits; nominal mean W = summed Wh * 3600 / summed seconds. Conservative arithmetic envelope = 3600 * lower energy / upper duration, 3600 * upper energy / lower duration. No independence assumption, confidence level or probabilistic uncertainty estimate. Gaps excluded; no extrapolation. Thermal medians and observed point envelopes grouped by location, not time averages or max continuous temperatures. No workload attribution or assessment of mining performance. Accuracy, physical representativeness and calibration remain unverified.

If a suitable external meter is already available, review its manual and use it only as intended, without opening the computer or changing wiring. Record the ordinary observed whole-system interval, UTC start/end, measured energy in Wh, applicable absolute error bounds and optional separate temperature location/value/error. No need to buy a device, collect a workload or change PC settings to test the example.

Twelve unit tests plus actual packaged synthetic smoke (Windows/Linux wheel, PYZ and native builds); native evidence requires measurement_study_smoke_passed. CI pending for this revision. No independent audit or physical evidence yet. User should preserve RC14 and acceptance receipt; next local test requires approved RC17 artifact, verified provenance, review, new separate workspace and explicit user-run evidence. RC18 remains economic evaluation with declared data and independent review; no demonstrated profitability or operational authorization.
