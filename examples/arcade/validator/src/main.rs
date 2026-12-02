//! validator: the arcade's anti-cheat. GET /validate?game=snake&score=1200&seconds=60 answers
//! whether a score is plausible for the time played. Standard library only.
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;

/// Most points a human can make per second of play, per game.
fn max_points_per_second(game: &str) -> Option<u64> {
    match game {
        "snake" => Some(50),
        "tetris" => Some(400),
        "pong" => Some(2),
        _ => None,
    }
}

fn validate(query: &HashMap<String, String>) -> (bool, String) {
    let game = query.get("game").map(String::as_str).unwrap_or("");
    let Some(rate) = max_points_per_second(game) else {
        return (false, format!("unknown game '{game}'"));
    };
    let number = |key: &str| query.get(key).and_then(|v| v.parse::<u64>().ok());
    let (Some(score), Some(seconds)) = (number("score"), number("seconds")) else {
        return (false, "score and seconds must be whole numbers".into());
    };
    if seconds == 0 {
        return (false, "seconds must be positive".into());
    }
    if score > rate * seconds {
        return (false, format!("{score} points in {seconds}s is more than {rate} points per second"));
    }
    (true, "ok".into())
}

fn parse_query(target: &str) -> (String, HashMap<String, String>) {
    let (path, query) = target.split_once('?').unwrap_or((target, ""));
    let pairs = query
        .split('&')
        .filter_map(|pair| pair.split_once('='))
        .map(|(k, v)| (k.to_string(), v.to_string()))
        .collect();
    (path.to_string(), pairs)
}

fn handle(stream: TcpStream) {
    let mut reader = BufReader::new(&stream);
    let mut request_line = String::new();
    if reader.read_line(&mut request_line).is_err() {
        return;
    }
    // Drain the headers; nothing here needs them.
    let mut line = String::new();
    while reader.read_line(&mut line).map(|n| n > 2).unwrap_or(false) {
        line.clear();
    }
    let target = request_line.split_whitespace().nth(1).unwrap_or("/");
    let (path, query) = parse_query(target);
    let (status, body) = match path.as_str() {
        "/health" => ("200 OK", format!(r#"{{"status":"ok","runtime":"{}"}}"#, env!("RUSTC_VERSION"))),
        "/validate" => {
            let (valid, reason) = validate(&query);
            let reason = reason.replace('"', "'");
            (if valid { "200 OK" } else { "422 Unprocessable Entity" }, format!(r#"{{"valid":{valid},"reason":"{reason}"}}"#))
        }
        _ => ("404 Not Found", r#"{"error":"not found"}"#.to_string()),
    };
    let mut stream = stream;
    let _ = write!(
        stream,
        "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
        body.len()
    );
}

fn main() {
    let addr = std::env::var("LISTEN").unwrap_or_else(|_| "0.0.0.0:8080".into());
    if std::env::args().any(|a| a == "--healthcheck") {
        // The container healthcheck: the image has no curl, so the binary checks itself.
        let port = addr.rsplit(':').next().unwrap_or("8080");
        let ok = TcpStream::connect(format!("127.0.0.1:{port}"))
            .and_then(|mut s| {
                s.write_all(b"GET /health HTTP/1.0\r\n\r\n")?;
                let mut status = String::new();
                BufReader::new(s).read_line(&mut status)?;
                Ok(status.contains(" 200 "))
            })
            .unwrap_or(false);
        std::process::exit(if ok { 0 } else { 1 });
    }
    let listener = TcpListener::bind(&addr).expect("bind");
    println!("validator listening on {addr}");
    for stream in listener.incoming().flatten() {
        thread::spawn(move || handle(stream));
    }
}
