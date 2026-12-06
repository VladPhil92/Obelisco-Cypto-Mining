# RC11 — Product Integration

RC10 exact commit 26f49f21522d0b3136a5c552b055f2f8a3a4fb17 passed all seven workflows (24 jobs). Native run 47608994682 successful. RC11 adds a graphical delivery assistant from the reviewed source checkout, not a frozen installer, not a signed commercial release.

## Procedure for internal analytical evaluation

1. Review the source, CI results, and independent provenance before downloading. Verify all five native artifact files with tools.release_governance using exact version/commit and independently trusted manifest SHA-256. Checksums alone are not authenticity.
2. Extract the full archive manually into a separate folder, retaining _internal. Keep the program closed during delivery.
3. From the reviewed checkout with Python 3.10+ and Tk, run:
       python -m tools.delivery_gui
4. Select the extracted Obelisco folder, existing user-owned programs parent, native-inventory.json and independently trusted inventory digest. Use Verify for read-only integrity checking. Install and Remove require explicit confirmation displaying the exact versioned target. Each action rechecks inventory; a prior verification is not cached. The assistant does not extract archives, execute binaries, request elevation, create shortcuts, edit registry, or access network.
5. Once independent review permits internal evaluation, open the verified program manually (Obelisco.exe or ./Obelisco). The program's own launcher selects the separate workspace. Do not store personal data in the program folder. Removal rejects changed or extra files, and only unlinks matched entries; empty directories may be removed. Partial copy or failed removal requires manual inspection. Filesystem races remain out of scope. The GUI performs local I/O synchronously, so may temporarily be unresponsive during large verification/copy operations.

Brand palette obsidian, graphite, gold, ivory. Textual wordmark only; no new symbol, original application icon or font redistribution. No automatic desktop shortcut. Existing native app does not need separately installed Python; this optional developer-side assistant requires Python/Tk. No new runtime dependencies.

CI adds six unit tests and actual Tk button interactions with the generated, extracted native bundle on Windows and Ubuntu/Xvfb. Checks verify without writing, cancelled install/remove, confirmed install, refusal to remove an unexpected personal file, successful removal after test fixture cleanup, and preservation of separate workspace. Dialog responses are mocked in CI; manual usability, accessibility, clean-machine tests and signed graphical installer are not established. Native manifest records delivery_gui_smoke_passed; RC11 verifier requires this evidence. Existing gates for complete SBOM, license notices and owner decision, authenticated provenance/signature, independent security review and physical validation stay pending. No mining in CI or package. No public release approval.

RC12 supersedes the synchronous GUI I/O limitation: explicit single worker and active-only result polling; closing and repeated actions blocked while busy. See RUNTIME_ACCEPTANCE.md. Current CI pending.
