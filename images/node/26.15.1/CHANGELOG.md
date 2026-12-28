# Changelog: node 26.15.1

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 26.15.1-r2 ([#44](https://github.com/firestartr-pro/base-images/pull/44)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r2)

Rebuild of node 26.15.1 on updated Wolfi packages:

- `git`: 2.98.0-r0 → 2.98.0-r1
- `ncurses-terminfo-base`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ncurses`: 6.6.20261219-r0 → 6.6.20261226-r0
- `ngtcp2`: 1.27.0-r0 → 1.27.1-r0
- `npm-12`: 12.2.3-r5 → 12.2.3-r6
- `openssl-4.0-libcrypto`: 4.0.4-r6 → 4.0.5_git20261222-r0
- `openssl-4.0-libssl`: 4.0.4-r6 → 4.0.5_git20261222-r0
- wolfi-base: `sha256:2784fca8e78c` → `sha256:0832f44406b8`

## 26.15.1-r1 ([#37](https://github.com/firestartr-pro/base-images/pull/37)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r1)

- The build variant includes `git`, for dependencies installed from git URLs.
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 26.15.1-r0 ([#33](https://github.com/firestartr-pro/base-images/pull/33)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r0)

- New upstream version: node 26.15.1 (Wolfi `nodejs-26=26.15.1-r0`).
