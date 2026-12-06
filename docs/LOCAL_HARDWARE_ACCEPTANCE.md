# RC14 — Local analytical acceptance

Baseline e810e832c6a7fa5f260197f5afe80ae3cff03fea: 28/28 jobs, seven workflows passed, both native provenance and delivery verification successful (47641803298). The Hypothesis 6.168.5 pin in main is validated; PR #9 contains conflicting duplicate pins and was not merged. Preserve baseline artifact evidence.

This targeted development adds an explicit local acceptance command to the analysis-only distribution. After independent review and verification of the exact package, from a user-owned directory run:

    Obelisco.exe local-acceptance "C:\Users\YOUR_USER\Documents\ObeliscoAcceptance" --confirm

Linux equivalent: ./Obelisco local-acceptance NEW_DIRECTORY --confirm. Wheel: obelisco-console local-acceptance NEW_DIRECTORY --confirm. Portable PYZ: python PATH_TO_PYZ local-acceptance NEW_DIRECTORY --confirm.

Choose a nonexistent directory with an existing parent. No existing workspace is used or overwritten. The procedure validates bundled resources, copies only the nine bundled synthetic fixtures to the new workspace, executes the twelve allowlisted analytical modules, checks input hashes and logical history, exports a backup and restores it into a separate new folder, compares the entire logical snapshot and saves acceptance.json. Failures may leave a partial directory for manual inspection; do not treat absence of receipt as a pass. No automatic deletion, network, operational modules, mining, stress test or persistent worker. Tests run in normal foreground as an explicit operation.

Receipt records reported OS/architecture/CPU/logical CPUs/RAM, individual module wall time, overall elapsed wall time, fixture count, history/backup results. OS/CPU values are reported by the environment, not independently validated; no serial number, username or explicit workspace path in the receipt. Inspect receipt and supporting reports before sharing. CPU model may be identifying in combination with other data. CI/VM results are not physical measurements, no CPU utilization, measured energy, temperature, hash rate, or profitability claims. Manual GUI/clean-machine acceptance still NOT_RUN. No independent security approval or commercial/operational authorization.

Five new unit tests and package smoke tests for installed wheel, PYZ and native Windows/Linux. Current commit CI pending. Existing version retained (1.0.0rc14) as maintenance/acceptance tooling rather than new product expansion. New build digest differs from frozen baseline; review exact commit and verify its attestations before execution. See LOCAL_ACCEPTANCE.md, DELIVERY_VERIFICATION.md and EXECUTION_PLAN.md. Hito B independent review remains pending; Hito C requires user-run evidence and manual GUI/clean machine checks. D–F remain pending.
