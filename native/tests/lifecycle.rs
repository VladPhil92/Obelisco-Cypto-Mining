use std::io::{BufRead, BufReader};
use std::process::{Child, Command, Stdio};
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

const BIN: &str = env!("CARGO_BIN_EXE_obelisco-native");

struct Parent(Child);

impl Drop for Parent {
    fn drop(&mut self) {
        if !matches!(self.0.try_wait(), Ok(Some(_))) && self.0.kill().is_ok() {
            let _ = self.0.wait();
        }
    }
}

#[test]
fn probe_is_non_operational() {
    let out = Command::new(BIN).arg("probe").output().unwrap();
    assert!(out.status.success());
    let text = String::from_utf8(out.stdout).unwrap();
    assert!(text.contains("\"mining_backend\":false"));
    assert!(text.contains("\"operational_authorization\":false"));
}

#[test]
fn unknown_command_rejected() {
    let out = Command::new(BIN).arg("unknown").output().unwrap();
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn extra_arguments_rejected() {
    let out = Command::new(BIN)
        .args(["self-test", "unexpected"])
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn cooperative_close_and_reap() {
    let out = Command::new(BIN).arg("self-test").output().unwrap();
    assert!(out.status.success());
    let text = String::from_utf8(out.stdout).unwrap();
    assert!(text.contains("fixture:eof"));
    assert!(text.contains("supervisor:exit-observed"));
}

#[test]
fn fixture_deadline_and_reap() {
    let out = Command::new(BIN).arg("deadline-demo").output().unwrap();
    assert!(out.status.success());
    let text = String::from_utf8(out.stdout).unwrap();
    assert!(text.contains("fixture:deadline"));
    assert!(text.contains("supervisor:exit-observed"));
}

#[test]
fn cooperative_child_reports_eof_after_parent_death() {
    let mut parent = Parent(
        Command::new(BIN)
            .arg("parent-loss-demo")
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap(),
    );
    let output = parent.0.stdout.take().unwrap();
    let (tx, rx) = mpsc::channel();
    let reader = thread::spawn(move || {
        for line in BufReader::new(output).lines() {
            match line {
                Ok(value) => {
                    if tx.send(value).is_err() {
                        break;
                    }
                }
                Err(_) => break,
            }
        }
    });
    assert_eq!(
        rx.recv_timeout(Duration::from_secs(8)).unwrap(),
        "fixture:ready"
    );
    parent.0.kill().unwrap();
    assert!(!parent.0.wait().unwrap().success());
    assert_eq!(
        rx.recv_timeout(Duration::from_secs(8)).unwrap(),
        "fixture:eof"
    );
    // EOF of stdout confirms no remaining writer in this two-process fixture;
    // this does not prove kernel-level containment of arbitrary descendants.
    assert!(matches!(
        rx.recv_timeout(Duration::from_secs(8)),
        Err(mpsc::RecvTimeoutError::Disconnected)
    ));
    reader.join().unwrap();
}
