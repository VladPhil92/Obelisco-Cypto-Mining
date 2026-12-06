# Native Systems Core v0.9.5

## Scope
Standalone Rust 1.85.1 prototype with no external crates and no unsafe code. It only spawns itself with fixed inert fixture arguments, never accepts paths, external commands, PIDs, network or mining configuration. Not imported by Python, not bundled with its package, not a replacement for its existing supervisor. No mining in CI.

## Behavior
The child waits for EOF on a private input pipe or its own 2/15-second deadline. Normal close drops the parent's writer and observes the child exit. Deadline test holds the writer and observes the child's independent timeout. Parent-loss test kills only the test parent after the fixture announces readiness and checks child EOF report followed by stdout pipe closure. Ordinary supervisor cleanup uses direct child handle, with bounded polling and best-effort termination. The fixture is cooperative; a real miner is not required to read that pipe. These observations do not establish kernel-level containment, reliable arbitrary process-tree termination, or safety after a parent crash. No operational authorization.

## Build and check
From native/ with rustup installed:
    cargo fmt --all -- --check
    cargo clippy --locked --all-targets -- -D warnings
    cargo test --locked --all-targets
    cargo build --locked --release
    cargo run --locked --release -- probe

CI runs on Windows and Ubuntu. No user PC install necessary at this stage. Check exact workflow logs before marking software validated.

## Future design
Evaluate Windows Job Objects and Linux OS-supported lifecycle isolation independently with inert executables, with an explicit design review of handle ownership, race conditions, process trees, permissions and teardown. Retain existing persistent marker and explicit local authorization. Never expose process execution over HTTP. Measure actual overhead before considering Rust deployment. No claims of hardware efficiency improvements from this prototype.
