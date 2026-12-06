#![forbid(unsafe_code)]
//! Cooperative inert child-process lifecycle laboratory; not a mining backend.
use std::env;
use std::io::{self, Read, Write};
use std::process::{Child, Command, ExitCode, ExitStatus, Stdio};
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

fn emit(message: &str) -> io::Result<()> {
    let mut out = io::stdout().lock();
    writeln!(out, "{message}")?;
    out.flush()
}

fn fixture(deadline: Duration) -> io::Result<u8> {
    let (sender, receiver) = mpsc::channel();
    thread::spawn(move || {
        let mut byte = [0_u8; 1];
        let _ = sender.send(io::stdin().lock().read(&mut byte));
    });
    emit("fixture:ready")?;
    match receiver.recv_timeout(deadline) {
        Ok(Ok(0)) => {
            emit("fixture:eof")?;
            Ok(0)
        }
        Ok(_) => {
            emit("fixture:unexpected-input-or-error")?;
            Ok(2)
        }
        Err(mpsc::RecvTimeoutError::Timeout) => {
            emit("fixture:deadline")?;
            Ok(3)
        }
        Err(mpsc::RecvTimeoutError::Disconnected) => Ok(2),
    }
}

struct OwnedFixture(Child);

impl OwnedFixture {
    fn start(short_deadline: bool) -> io::Result<Self> {
        // Only self executable and fixed inert modes: no arbitrary commands.
        let arg = if short_deadline {
            "fixture-short"
        } else {
            "fixture-long"
        };
        let child = Command::new(env::current_exe()?)
            .arg(arg)
            .stdin(Stdio::piped())
            .stdout(Stdio::inherit())
            .stderr(Stdio::inherit())
            .spawn()?;
        Ok(Self(child))
    }

    fn close_input(&mut self) {
        drop(self.0.stdin.take());
    }

    fn wait_bounded(&mut self, timeout: Duration) -> io::Result<ExitStatus> {
        let start = Instant::now();
        loop {
            if let Some(status) = self.0.try_wait()? {
                return Ok(status);
            }
            if start.elapsed() >= timeout {
                self.0.kill()?;
                self.0.wait()?;
                return Err(io::Error::new(
                    io::ErrorKind::TimedOut,
                    "fixture exceeded supervisor deadline",
                ));
            }
            thread::sleep(Duration::from_millis(20));
        }
    }
}

impl Drop for OwnedFixture {
    fn drop(&mut self) {
        self.close_input();
        if !matches!(self.0.try_wait(), Ok(Some(_))) && self.0.kill().is_ok() {
            let _ = self.0.wait();
        }
    }
}

fn demo(mode: &str) -> io::Result<u8> {
    let mut child = OwnedFixture::start(mode == "deadline-demo")?;
    if mode == "self-test" {
        child.close_input();
    }
    let status = child.wait_bounded(Duration::from_secs(20))?;
    let expected = if mode == "self-test" { 0 } else { 3 };
    if status.code() != Some(expected) {
        return Err(io::Error::other("unexpected fixture exit status"));
    }
    emit("supervisor:exit-observed")?;
    Ok(0)
}

fn run(args: &[String]) -> io::Result<u8> {
    match args {
        [mode] if mode == "probe" => {
            emit(concat!(
                "{\"schema\":1,\"version\":\"",
                env!("CARGO_PKG_VERSION"),
                "\",\"mode\":\"inert_fixture_only\",",
                "\"mining_backend\":false,\"operational_authorization\":false}"
            ))?;
            Ok(0)
        }
        [mode] if mode == "fixture-long" => fixture(Duration::from_secs(15)),
        [mode] if mode == "fixture-short" => fixture(Duration::from_secs(2)),
        [mode]
            if matches!(
                mode.as_str(),
                "self-test" | "deadline-demo" | "parent-loss-demo"
            ) =>
        {
            demo(mode)
        }
        _ => {
            eprintln!(
                "Usage: obelisco-native probe | self-test | deadline-demo | parent-loss-demo"
            );
            Ok(2)
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args_os()
        .skip(1)
        .map(|arg| arg.to_string_lossy().into_owned())
        .collect();
    match run(&args) {
        Ok(code) => ExitCode::from(code),
        Err(error) => {
            eprintln!("Native fixture error: {error}");
            ExitCode::FAILURE
        }
    }
}
