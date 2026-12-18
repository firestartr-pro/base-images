# Changelog: php 8.5.13

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 8.5.13-r3 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/php%408.5.13-r3)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 8.5.13-r2 — 2026-12-14 ([#24](https://github.com/firestartr-pro/base-images/pull/24)) · `1118218`

Rebuild of php 8.5.13 on updated Wolfi packages:

- `composer`: 2.11.3-r0 → 2.11.4-r0
- `glibc-2.44-iconv-common`: 2.44-r32 → 2.44-r35
- `glibc-2.44-locale-posix`: 2.44-r32 → 2.44-r35
- `glibc-2.44`: 2.44-r32 → 2.44-r35
- `icu79-data-full`: 79.1-r2 → 79.1-r3
- `ld-linux-2.44`: 2.44-r32 → 2.44-r35
- `libcrypt1-2.44`: 2.44-r32 → 2.44-r35
- `libcurl-openssl4`: 8.23.0-r5 → 8.24.0-r0
- `libicu79`: 79.1-r2 → 79.1-r3
- `libldap-2.6` 2.6.14-r0 (removed)
- `libldap-2.7` 2.7.2-r2 (added)
- `libpq-19`: 19.0-r1 → 19.0-r2
- `ncurses-terminfo-base`: 6.6.20261205-r0 → 6.6.20261212-r0
- `ncurses`: 6.6.20261205-r0 → 6.6.20261212-r0
- `openssl-3.6-libcrypto` 3.6.5-r7 (removed)
- `openssl-3.6-libssl` 3.6.5-r7 (removed)
- `openssl-4.0-libcrypto`: 4.0.4-r0 → 4.0.4-r4
- `openssl-4.0-libssl`: 4.0.4-r0 → 4.0.4-r4
- `sqlite-libs`: 3.54.1-r1 → 3.55.0-r0
- `zlib`: 1.4-r0 → 1.4-r1
- `wolfi-openssl-cbom` 1-r0 (added)
- wolfi-base: `sha256:cc7d4006ee76` → `sha256:bfabb3bc9450`

## 8.5.13-r1 — 2026-12-09 ([#10](https://github.com/firestartr-pro/base-images/pull/10)) · `675fc65`

Rebuild of php 8.5.13 on updated Wolfi packages:

- `ca-certificates-bundle`: 20261020-r1 → 20261118-r0
- `git`: 2.56.1-r3 → 2.56.1-r4
- `glibc-2.44-iconv-common`: 2.44-r31 → 2.44-r32
- `glibc-2.44-locale-posix`: 2.44-r31 → 2.44-r32
- `glibc-2.44`: 2.44-r31 → 2.44-r32
- `ld-linux-2.44`: 2.44-r31 → 2.44-r32
- `libcrypt1-2.44`: 2.44-r31 → 2.44-r32
- `libcurl-openssl4`: 8.23.0-r4 → 8.23.0-r5
- `libpq-19`: 19.0-r0 → 19.0-r1
- `ncurses-terminfo-base`: 6.6.20261128-r0 → 6.6.20261205-r0
- `ncurses`: 6.6.20261128-r0 → 6.6.20261205-r0
- `openssl-4.0-libcrypto`: 4.0.3-r8 → 4.0.4-r0
- `openssl-4.0-libssl`: 4.0.3-r8 → 4.0.4-r0
- `openssl-provider-legacy-allowed`: 4.1.0-r1 → 4.1.1-r0
- wolfi-base: `sha256:f451ed0bb366` → `sha256:cc7d4006ee76`

## 8.5.13-r0 — 2026-12-02 ([#2](https://github.com/firestartr-pro/base-images/pull/2)) · `14d37e5`

- First release in this repository: the same image as in the generic base-images repository, built from pinned Wolfi packages, at revision `r0`.
