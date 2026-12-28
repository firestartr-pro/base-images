# Changelog: nginx 1.31.11

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 1.31.11-r2 ([#43](https://github.com/firestartr-pro/base-images/pull/43)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/nginx%401.31.11-r2)

Rebuild of nginx 1.31.11 on updated Wolfi packages:

- `glibc-2.44-locale-posix`: 2.44-r38 → 2.44-r39
- `glibc-2.44`: 2.44-r38 → 2.44-r39
- `ld-linux-2.44`: 2.44-r38 → 2.44-r39
- `libcrypt1-2.44`: 2.44-r38 → 2.44-r39
- `openssl-4.0-libcrypto`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `openssl-4.0-libssl`: 4.0.4-r6 → 4.0.5_git20261222-r0
- wolfi-base: `sha256:08fde33c72c0` → `sha256:0832f44406b8`

## 1.31.11-r1 ([#32](https://github.com/firestartr-pro/base-images/pull/32)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/nginx%401.31.11-r1)

Rebuild of nginx 1.31.11 on updated Wolfi packages:

- `PQC-MLDSA` 1-r0 (added)
- `PQC-MLKEM` 1-r0 (added)
- `PQC-RFC-10024` 1-r0 (added)
- `PQC-SLHDSA` 1-r0 (added)
- `glibc-2.44-locale-posix`: 2.44-r35 → 2.44-r38
- `glibc-2.44`: 2.44-r35 → 2.44-r38
- `ld-linux-2.44`: 2.44-r35 → 2.44-r38
- `libcrypt1-2.44`: 2.44-r35 → 2.44-r38
- `libpcre2-8-0`: 10.49-r4 → 10.50-r0
- `openssl-4.0-libcrypto`: 4.0.4-r4 → 4.0.4-r6
- `openssl-4.0-libssl`: 4.0.4-r4 → 4.0.4-r6
- `openssl-provider-legacy-allowed`: 4.1.1-r0 → 4.1.1-r1
- wolfi-base: `sha256:bfabb3bc9450` → `sha256:08fde33c72c0`

## 1.31.11-r0 — 2026-12-14 ([#22](https://github.com/firestartr-pro/base-images/pull/22)) · `d1c4e40`

- New upstream version: nginx 1.31.11 (Wolfi `nginx-mainline=1.31.11-r0`).
