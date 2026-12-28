# Changelog: java 25.0.5.1

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 25.0.5.1-r5 ([#41](https://github.com/firestartr-pro/base-images/pull/41)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/java%4025.0.5.1-r5)

Rebuild of java 25.0.5.1 on updated Wolfi packages:

- `glibc-2.44-locale-posix`: 2.44-r38 → 2.44-r39
- `glibc-2.44`: 2.44-r38 → 2.44-r39
- `ld-linux-2.44`: 2.44-r38 → 2.44-r39
- `libcrypt1-2.44`: 2.44-r38 → 2.44-r39
- `libnghttp2-14`: 1.71.0-r2 → 1.72.0-r0
- `ncurses-terminfo-base`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ncurses`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ngtcp2`: 1.27.0-r0 → 1.27.1-r0
- `openjdk-25-default-jvm`: 25.0.5.1-r3 → 25.0.5.1-r4
- `openjdk-25-jre-headless`: 25.0.5.1-r3 → 25.0.5.1-r4
- `openjdk-25-jre`: 25.0.5.1-r3 → 25.0.5.1-r4
- `openjdk-25`: 25.0.5.1-r3 → 25.0.5.1-r4
- `openssl-4.0-libcrypto`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `openssl-4.0-libssl`: 4.0.4-r6 → 4.0.5_git20261222-r0
- wolfi-base: `sha256:08fde33c72c0` → `sha256:0832f44406b8`

## 25.0.5.1-r4 ([#30](https://github.com/firestartr-pro/base-images/pull/30)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/java%4025.0.5.1-r4)

Rebuild of java 25.0.5.1 on updated Wolfi packages:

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
- `libjpeg-turbo`: 3.2.1-r1 → 3.2.2-r0
- `ncurses-terminfo-base`: 6.6.20261212-r0 → 6.6.20261219-r0
- `ncurses`: 6.6.20261212-r0 → 6.6.20261219-r0
- `nghttp3`: 1.19.0-r1 → 1.20.0-r0
- `ngtcp2`: 1.26.0-r1 → 1.27.0-r0
- `openssl-4.0-libcrypto`: 4.0.4-r4 → 4.0.4-r6
- `openssl-4.0-libssl`: 4.0.4-r4 → 4.0.4-r6
- wolfi-base: `sha256:bfabb3bc9450` → `sha256:08fde33c72c0`

## 25.0.5.1-r3 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/java%4025.0.5.1-r3)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 25.0.5.1-r2 — 2026-12-14 ([#20](https://github.com/firestartr-pro/base-images/pull/20)) · `50faaa5`

Rebuild of java 25.0.5.1 on updated Wolfi packages:

- `glibc-2.44-locale-posix`: 2.44-r32 → 2.44-r35
- `glibc-2.44`: 2.44-r32 → 2.44-r35
- `ld-linux-2.44`: 2.44-r32 → 2.44-r35
- `libcrypt1-2.44`: 2.44-r32 → 2.44-r35
- `openssl-4.0-libcrypto`: 4.0.4-r0 → 4.0.4-r4
- `zlib`: 1.4-r0 → 1.4-r1
- `wolfi-openssl-cbom` 1-r0 (added)
- wolfi-base: `sha256:cc7d4006ee76` → `sha256:bfabb3bc9450`

## 25.0.5.1-r1 — 2026-12-09 ([#7](https://github.com/firestartr-pro/base-images/pull/7)) · `eeadea7`

Rebuild of java 25.0.5.1 on updated Wolfi packages:

- `ca-certificates-bundle`: 20261020-r1 → 20261118-r0
- `ca-certificates`: 20261020-r1 → 20261118-r0
- `glibc-2.44-locale-posix`: 2.44-r31 → 2.44-r32
- `glibc-2.44`: 2.44-r31 → 2.44-r32
- `java-cacerts`: 20261020-r1 → 20261118-r0
- `ld-linux-2.44`: 2.44-r31 → 2.44-r32
- `libcrypt1-2.44`: 2.44-r31 → 2.44-r32
- `libffi`: 3.8.2-r0 → 3.8.3-r0
- `openjdk-25-default-jvm`: 25.0.5.1-r2 → 25.0.5.1-r3
- `openjdk-25-jre-headless`: 25.0.5.1-r2 → 25.0.5.1-r3
- `openjdk-25-jre`: 25.0.5.1-r2 → 25.0.5.1-r3
- `openjdk-25`: 25.0.5.1-r2 → 25.0.5.1-r3
- `openssl-4.0-libcrypto`: 4.0.3-r8 → 4.0.4-r0
- `openssl-provider-legacy-allowed`: 4.1.0-r1 → 4.1.1-r0
- `ttf-dejavu`: 2.37-r10 → 2.37-r11
- wolfi-base: `sha256:f451ed0bb366` → `sha256:cc7d4006ee76`

## 25.0.5.1-r0 — 2026-12-02 ([#2](https://github.com/firestartr-pro/base-images/pull/2)) · `14d37e5`

- First release in this repository: the same image as in the generic base-images repository, built from pinned Wolfi packages, at revision `r0`.
