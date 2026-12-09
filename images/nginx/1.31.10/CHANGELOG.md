# Changelog: nginx 1.31.10

One entry per released revision, newest first. Written by the release workflow from the pull request description.

## 1.31.10-r1 — 2026-12-09 ([#8](https://github.com/firestartr-pro/base-images/pull/8)) · `eeadea7`

Rebuild of nginx 1.31.10 on updated Wolfi packages:

- `ca-certificates-bundle`: 20261020-r1 → 20261118-r0
- `glibc-2.44-locale-posix`: 2.44-r31 → 2.44-r32
- `glibc-2.44`: 2.44-r31 → 2.44-r32
- `ld-linux-2.44`: 2.44-r31 → 2.44-r32
- `libcrypt1-2.44`: 2.44-r31 → 2.44-r32
- `openssl-4.0-libcrypto`: 4.0.3-r8 → 4.0.4-r0
- `openssl-4.0-libssl`: 4.0.3-r8 → 4.0.4-r0
- `openssl-provider-legacy-allowed`: 4.1.0-r1 → 4.1.1-r0
- wolfi-base: `sha256:f451ed0bb366` → `sha256:cc7d4006ee76`

## 1.31.10-r0 — 2026-12-02 ([#2](https://github.com/firestartr-pro/base-images/pull/2)) · `14d37e5`

- First release in this repository: the same image as in the generic base-images repository, built from pinned Wolfi packages, at revision `r0`.
