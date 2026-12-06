# RC9 — Installation & Product Delivery

RC8 commit 8538e56d2e7cfed18e05a6fc9aacb163d2c4b261 passed all seven workflows (24 jobs). Native run 47607335389 passed both Windows and Ubuntu 24.04. RC9 provides an explicit developer-side delivery utility, not a standalone installer or GUI wizard. No new runtime dependencies. No automatic startup, shortcuts, registry edits, elevation, network access or process launches by delivery tool.

Use reviewed checkout with Python, only after verifying artifact provenance and archive digest, and extracting the complete package in a separate folder. Obtain the native-inventory.json digest independently through a trusted channel. A matching checksum is not a signature; never use an inventory obtained only from an untrusted archive as proof of authenticity. The utility is intentionally not part of the frozen application.

    python -m tools.delivery --inventory PATH_TO_INVENTORY --inventory-sha256 TRUSTED_DIGEST --version 1.0.0rc9 verify EXTRACTED_OBELISCO
    python -m tools.delivery --inventory PATH_TO_INVENTORY --inventory-sha256 TRUSTED_DIGEST --version 1.0.0rc9 install EXTRACTED_OBELISCO EXISTING_PROGRAM_PARENT
    python -m tools.delivery --inventory PATH_TO_INVENTORY --inventory-sha256 TRUSTED_DIGEST --version 1.0.0rc9 remove EXISTING_PROGRAM_PARENT --confirm

Choose an existing user-owned programs directory separate from all workspace/data directories. Install creates Obelisco-1.0.0rc9 exclusively, refuses existing targets, copies only a verified tree, and rechecks it. Interrupted copy can leave a partial folder for manual inspection; no automatic recursive cleanup. Remove requires exact file inventory match and explicit confirmation; unexpected or altered files stop it before deletion. Only matched file/link entries are unlinked; empty directories are removed. Keep program closed during delivery; filesystem races, hostile local account, lock failures and rollback are not fully addressed. Do not place personal files in program directory. No workspace is selected, opened or recursively deleted by the tool. Manual launch uses the already bundled native application without a separate Python interpreter; optional delivery utility itself requires Python. Existing portable manual extraction remains available.

CI tests the actual extracted native artifact through this install/remove flow and the existing relocated executable smoke, with separate synthetic user data preserved. Six inert unit tests. Current RC9 evidence pending. The inventory is not a full software/license SBOM. Original icon, shortcut, MSI/deb/GUI installer, clean-machine test, license decision, signing and independent audit remain open. Physical mining and energy/economic validation not performed.

RC9 passed all 24 CI jobs. RC10 adds verification of native archive and metadata before extraction; see RELEASE_GOVERNANCE.md. This does not replace independent provenance verification or the extracted tree verification.

RC11 optional graphical interface for this developer-side utility: python -m tools.delivery_gui. See PRODUCT_INTEGRATION.md. Existing CLI remains supported. No new operational capability.
