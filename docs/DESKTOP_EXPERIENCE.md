# RC6 — Desktop Product Experience

The analysis-only candidate adds an explicit Tk launcher (not an EXE/MSI, system installer or autostart service). It uses the official obsidian/graphite/gold/ivory palette and a textual wordmark; no new icon artwork or font redistribution. The existing web application retains its official logo. Python 3.10+ with graphical Tcl/Tk required. When unavailable, use start for the local web interface.

Verified portable artifact: python obelisco-analysis-1.0.0rc6.pyz launcher
Installed analysis wheel: obelisco-console launcher

The launcher allows selection of an existing directory, or the default user workspace. Read-only diagnostics display local hardware metadata and resource/example status, not physical sensor validation. Preferences are explicit, per-workspace, versioned and bounded to one allowed initial analytical module. Atomic replacement of desktop_preferences.json; invalid files are not replaced on read. User can explicitly save a new preference. No credentials, wallet, automatic execution or network settings. Open laboratory checks resources, initializes absent bundled examples and preserves existing files, closes the launcher and opens the Tk workbench with the selected module. Closing launcher without opening or saving causes no intentional write. No new runtime dependencies. Existing start remains an explicit local foreground web server.

Distribution adds actual Tk widget smoke checks on Python 3.12 Windows/Linux installed wheel, under Xvfb on Linux. These checks exercise diagnostics, preference persistence and launcher transition selection; not the complete desktop workbench or all manual accessibility tests. CI also retains all prior browser and CLI package checks. Current CI pending. RC5 exact commit 61cf823876f9016e6423444021b8122b27666078 passed all 22 jobs.

Native distribution decision: retain Wheel/PYZ for this phase. A Windows native installer or Linux desktop package would require bundling or declaring interpreter/Tk, license review, signing and OS-specific uninstall validation. No binary native installer or application icon produced. Independent security review, physical validation and scientific/economic evidence remain open.
