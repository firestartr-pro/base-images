# Changelog: python 3.14.11

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 3.14.11-r4 ([#46](https://github.com/firestartr-pro/base-images/pull/46)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r4)

Rebuild of python 3.14.11 on updated Wolfi packages:

- `git`: 2.98.0-r0 → 2.98.0-r1
- `ncurses-terminfo-base`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ncurses`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ngtcp2`: 1.27.0-r0 → 1.27.1-r0
- `openssl-4.0-libcrypto`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `openssl-4.0-libssl`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `python-3.14-base`: 3.14.11_git20261216-r0 → 3.14.11_git20261223-r0
- `python-3.14-runtime`: 3.14.11_git20261216-r0 → 3.14.11_git20261223-r0
- `python-3.14`: 3.14.11_git20261216-r0 → 3.14.11_git20261223-r0
- wolfi-base: `sha256:2784fca8e78c` → `sha256:0832f44406b8`

## 3.14.11-r3 ([#37](https://github.com/firestartr-pro/base-images/pull/37)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r3)

- The build variant includes `git`, for dependencies installed from git URLs.
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 3.14.11-r2 ([#35](https://github.com/firestartr-pro/base-images/pull/35)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r2)

Rebuild of python 3.14.11 on updated Wolfi packages:

- `PQC-MLDSA` 1-r0 (added)
- `PQC-MLKEM` 1-r0 (added)
- `PQC-RFC-10024` 1-r0 (added)
- `PQC-SLHDSA` 1-r0 (added)
- `glibc-2.44-locale-posix`: 2.44-r35 → 2.44-r38
- `glibc-2.44`: 2.44-r35 → 2.44-r38
- `heimdal-libs`: 7.8.0-r56 → 7.9.0-r0
- `krb5-libs`: 1.22.3-r0 → 1.22.5-r0
- `ld-linux-2.44`: 2.44-r35 → 2.44-r38
- `libcrypt1-2.44`: 2.44-r35 → 2.44-r38
- `ncurses-terminfo-base`: 6.6.20261212-r0 → 6.6.20261219-r0
- `ncurses`: 6.6.20261212-r0 → 6.6.20261219-r0
- `nghttp3`: 1.19.0-r1 → 1.20.0-r0
- `ngtcp2`: 1.26.0-r1 → 1.27.0-r0
- `openssl-4.0-libcrypto`: 4.0.4-r4 → 4.0.4-r6
- `openssl-4.0-libssl`: 4.0.4-r4 → 4.0.4-r6
- `python-3.14-base`: 3.14.11_git20261209-r0 → 3.14.11_git20261216-r0
- `python-3.14-runtime`: 3.14.11_git20261209-r0 → 3.14.11_git20261216-r0
- `python-3.14`: 3.14.11_git20261209-r0 → 3.14.11_git20261216-r0
- wolfi-base: `sha256:bfabb3bc9450` → `sha256:08fde33c72c0`

## 3.14.11-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 3.14.11-r0 — 2026-12-14 ([#17](https://github.com/firestartr-pro/base-images/pull/17)) · `a334cf0`

- First release of the Python 3.14 line, at revision `r0`: Python 3.14.11 from pinned Wolfi packages (`python-3.14=3.14.11_git20261209-r0`), for services that can't move to 3.15 yet. `python:3` stays on the newest Python.
