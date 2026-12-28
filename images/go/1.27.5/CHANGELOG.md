# Changelog: go 1.27.5

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 1.27.5-r3 ([#40](https://github.com/firestartr-pro/base-images/pull/40)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/go%401.27.5-r3)

Rebuild of go 1.27.5 on updated Wolfi packages:

- `git`: 2.56.1-r4 → 2.98.0-r1
- `glibc-2.44-iconv-common`: 2.44-r38 → 2.44-r39
- `glibc-2.44-locale-posix`: 2.44-r38 → 2.44-r39
- `glibc-2.44`: 2.44-r38 → 2.44-r39
- `ld-linux-2.44`: 2.44-r38 → 2.44-r39
- `libcrypt1-2.44`: 2.44-r38 → 2.44-r39
- `libnghttp2-14`: 1.71.0-r2 → 1.72.0-r0
- `ncurses-terminfo-base`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ncurses`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ngtcp2`: 1.27.0-r0 → 1.27.1-r0
- `openssl-4.0-libcrypto`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `openssl-4.0-libssl`: 4.0.4-r6 → 4.0.5_git20261222-r0
- wolfi-base: `sha256:08fde33c72c0` → `sha256:0832f44406b8`

## 1.27.5-r2 ([#29](https://github.com/firestartr-pro/base-images/pull/29)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/go%401.27.5-r2)

Rebuild of go 1.27.5 on updated Wolfi packages:

- `PQC-MLDSA` 1-r0 (added)
- `PQC-MLKEM` 1-r0 (added)
- `PQC-RFC-10024` 1-r0 (added)
- `PQC-SLHDSA` 1-r0 (added)
- `glibc-2.44-iconv-common`: 2.44-r35 → 2.44-r38
- `glibc-2.44-locale-posix`: 2.44-r35 → 2.44-r38
- `glibc-2.44`: 2.44-r35 → 2.44-r38
- `heimdal-libs`: 7.8.0-r56 → 7.9.0-r0
- `krb5-libs`: 1.22.3-r0 → 1.22.5-r0
- `ld-linux-2.44`: 2.44-r35 → 2.44-r38
- `libcrypt1-2.44`: 2.44-r35 → 2.44-r38
- `libpcre2-8-0`: 10.49-r4 → 10.50-r0
- `ncurses-terminfo-base`: 6.6.20261212-r0 → 6.6.20261219-r0
- `ncurses`: 6.6.20261212-r0 → 6.6.20261219-r0
- `nghttp3`: 1.19.0-r1 → 1.20.0-r0
- `ngtcp2`: 1.26.0-r1 → 1.27.0-r0
- `openssl-4.0-libcrypto`: 4.0.4-r4 → 4.0.4-r6
- `openssl-4.0-libssl`: 4.0.4-r4 → 4.0.4-r6
- wolfi-base: `sha256:bfabb3bc9450` → `sha256:08fde33c72c0`

## 1.27.5-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/go%401.27.5-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 1.27.5-r0 — 2026-12-14 ([#19](https://github.com/firestartr-pro/base-images/pull/19)) · `486da52`

- New upstream version: go 1.27.5 (Wolfi `go-1.27=1.27.5-r0`).
