// Records the compiler version, which /health reports as the service's runtime.
fn main() {
    let rustc = std::env::var("RUSTC").unwrap_or_else(|_| "rustc".into());
    let out = std::process::Command::new(rustc).arg("--version").output().expect("rustc --version");
    println!("cargo:rustc-env=RUSTC_VERSION={}", String::from_utf8_lossy(&out.stdout).trim());
}
