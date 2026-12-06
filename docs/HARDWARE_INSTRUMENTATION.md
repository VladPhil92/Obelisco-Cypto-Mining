# RC15 — Hardware Instrumentation & Scientific Validation

## Evidence and scope
RC14 baseline 880a61f3c4fc9aac3dee8a27916e98249d481507: 28/28 CI jobs successful, native run 47642287524. A user-provided local acceptance receipt (2026-12-06) reported 12/12 modules, 9/9 fixtures, successful history and backup restore, total wall time 658.08 ms. No raw personal receipt published. One synthetic run, not a physical benchmark or independently verified hardware/energy result. Manual GUI acceptance remains incomplete, clean-machine test and independent review remain pending. Observed missing temperature and wall-power data motivates this release.

RC15 enhances Windows CPU label from read-only registry when available; display adapter discovery uses EnumDisplayDevicesW for attached desktop adapters (not exhaustive installed GPUs, no device identifiers). Linux identifies DRM PCI IDs and temperature channels only from known CPU hwmon drivers coretemp, k10temp and zenpower; raw millidegree values converted to Celsius and checked against broad representability bounds, not safety limits. No aggregate CPU temperature or fabricated watts. Windows direct thermal readings unavailable in this release; no WMI thermal-zone substitution, no driver installation or elevated privileges. OS-reported values are uncalibrated; missing data remains null or empty. Each explicit call is a snapshot, no persistent monitoring or controls. No GPU workload or mining.

Commands for a reviewed analysis-only RC15 build:
    Obelisco.exe instrumentation
    Obelisco.exe instrumentation --measurement PATH_TO_MEASUREMENT.json

Optional operator-declared external meter JSON, illustration only (not recorded physical data):
    {"schema":1,"source":"operator_declared_external_meter","scope":"whole_system_wall","started_at_utc":"2026-12-06T12:00:00Z","ended_at_utc":"2026-12-06T12:10:00Z","energy_wh":5,"temperature_c":null,"temperature_location":null}

Exact keys, strict JSON <=8192 bytes, UTC timestamps to seconds, interval 1–86400 seconds, finite bounded values. Optional temperature with explicit ambient, case_surface or external_cpu_sensor location; not assumed CPU junction temperature. Whole-system mean wall watts = energy Wh * 3600 / seconds. Example 5 Wh over 600 s = 30 W; example only. Source remains operator declared and not calibrated or independently verified. No receipt authentication, live sensor or energy verification. No physical validation or recommendation based on the record. Review inputs for privacy; no network or write by instrumentation command.

Nine unit tests plus native and Wheel/PYZ smoke checks, versioned build and provenance workflows. Existing twelve analysis modules remain, hardware report includes optional snapshot; old reports still readable. RC15 current CI pending. No new runtime dependencies. RC16 will address visualization and bounded interactive monitoring only after RC15 acceptance. All external review, license, physical evidence, OS code signing and operational/commercial gates remain open.

References: Linux kernel hwmon sysfs documentation https://docs.kernel.org/hwmon/sysfs-interface.html and Microsoft EnumDisplayDevicesW documentation https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumdisplaydevicesw .
