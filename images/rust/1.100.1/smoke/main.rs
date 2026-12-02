// Smoke test: a tiny app under production constraints, compiled on the build variant (dynamically
// linked against its glibc) and run on the run variant. Standard library only.
//
// scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
// --security-opt no-new-privileges and uid 65532. It serves HTTP on an unprivileged port, calls
// itself, keeps state in a file under /tmp, and finds the image's CA bundle and tzdata.
use std::fs::{self, OpenOptions};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

const LOG: &str = "/tmp/hits.log";

fn check(ok: bool, what: &str) {
    if !ok {
        eprintln!("smoke FAILED: {what}");
        std::process::exit(1);
    }
}

fn status_field(name: &str) -> String {
    let status = fs::read_to_string("/proc/self/status").unwrap_or_default();
    status
        .lines()
        .find(|l| l.starts_with(name))
        .map(|l| l.split_whitespace().nth(1).unwrap_or("").to_string())
        .unwrap_or_default()
}

fn get(path: &str) -> String {
    let mut stream = TcpStream::connect("127.0.0.1:8080").expect("connect");
    // One write: the server answers as soon as it has the headers.
    let request = format!("GET {path} HTTP/1.0\r\nHost: localhost\r\n\r\n");
    stream.write_all(request.as_bytes()).expect("request");
    let mut response = String::new();
    stream.read_to_string(&mut response).expect("response");
    response
}

fn main() {
    check(status_field("Uid:") == "65532" && status_field("Gid:") == "65532", "must run as nonroot");

    let certs = fs::read_to_string("/etc/ssl/certs/ca-certificates.crt").unwrap_or_default();
    check(certs.matches("BEGIN CERTIFICATE").count() > 100, "CA bundle");
    let madrid = fs::read("/usr/share/zoneinfo/Europe/Madrid").unwrap_or_default();
    check(madrid.starts_with(b"TZif"), "tzdata");

    fs::write(LOG, "").expect("write /tmp");
    let listener = TcpListener::bind("127.0.0.1:8080").expect("listen");
    thread::spawn(move || {
        for stream in listener.incoming() {
            let mut stream = stream.expect("accept");
            // Read the whole request head (up to the blank line), so closing the connection after
            // the reply never leaves unread bytes behind (which would reset it).
            let mut reader = BufReader::new(&stream);
            let mut request_line = String::new();
            reader.read_line(&mut request_line).expect("request line");
            let mut header = String::new();
            while reader.read_line(&mut header).map(|n| n > 2).unwrap_or(false) {
                header.clear();
            }
            let path = request_line.split_whitespace().nth(1).unwrap_or("/").to_string();
            let mut log = OpenOptions::new().append(true).open(LOG).expect("open log");
            writeln!(log, "{path}").expect("append");
            let hits = fs::read_to_string(LOG).expect("read log").lines().count();
            let body = format!("{{\"ok\":true,\"hits\":{hits}}}");
            write!(stream, "HTTP/1.0 200 OK\r\nContent-Type: application/json\r\n\r\n{body}").expect("reply");
        }
    });

    let mut last = String::new();
    for _ in 0..3 {
        last = get("/health");
    }
    check(last.starts_with("HTTP/1.0 200") && last.ends_with("{\"ok\":true,\"hits\":3}"), "state");
    check(fs::write("/app/should-fail", "x").is_err(), "writing /app must fail on a read-only root filesystem");

    // A panic unwinds through libgcc_s: it must be there, and catch_unwind must recover.
    // The default hook would print the panic message; this one is expected.
    std::panic::set_hook(Box::new(|_| {}));
    let unwound = std::panic::catch_unwind(|| panic!("expected")).is_err();
    let _ = std::panic::take_hook();
    check(unwound, "unwinding (libgcc_s)");

    println!("smoke ok: glibc binary, unwinding, http, CA bundle, tzdata, files on read-only rootfs as uid 65532");
}
