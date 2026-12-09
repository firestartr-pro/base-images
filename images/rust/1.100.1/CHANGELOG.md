# Changelog: rust 1.100.1

One entry per released revision, newest first. Written by the release workflow from the pull request description.

## 1.100.1-r1 — 2026-12-09 ([#12](https://github.com/firestartr-pro/base-images/pull/12)) · `d5092c4`

Rebuild of rust 1.100.1 on updated Wolfi packages:

- `ca-certificates-bundle`: 20261020-r1 → 20261118-r0
- `glibc-2.44-dev`: 2.44-r31 → 2.44-r32
- `glibc-2.44-locale-posix`: 2.44-r31 → 2.44-r32
- `glibc-2.44`: 2.44-r31 → 2.44-r32
- `ld-linux-2.44`: 2.44-r31 → 2.44-r32
- `libcrypt1-2.44`: 2.44-r31 → 2.44-r32
- `libcurl-openssl4`: 8.23.0-r4 → 8.23.0-r5
- `libffi`: 3.8.2-r0 → 3.8.3-r0
- `linux-headers`: 7.3.6-r0 → 7.3.8-r0
- `ncurses-terminfo-base`: 6.6.20261128-r0 → 6.6.20261205-r0
- `ncurses`: 6.6.20261128-r0 → 6.6.20261205-r0
- `openssl-4.0-libcrypto`: 4.0.3-r8 → 4.0.4-r0
- `openssl-4.0-libssl`: 4.0.3-r8 → 4.0.4-r0
- `openssl-provider-legacy-allowed`: 4.1.0-r1 → 4.1.1-r0
- `rust-1.100`: 1.100.1-r0 → 1.100.1-r1
- wolfi-base: `sha256:f451ed0bb366` → `sha256:cc7d4006ee76`

## 1.100.1-r0 — 2026-12-02 ([#2](https://github.com/firestartr-pro/base-images/pull/2)) · `14d37e5`

- First release in this repository: the same image as in the generic base-images repository, built from pinned Wolfi packages, at revision `r0`.
