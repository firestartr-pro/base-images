# Changelog: node 26.15.0

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 26.15.0-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.0-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 26.15.0-r0 — 2026-12-14 ([#23](https://github.com/firestartr-pro/base-images/pull/23)) · `1ac7775`

- New upstream version: node 26.15.0 (Wolfi `nodejs-26=26.15.0-r0`).

- The build variant includes yarn 1 (classic, `yarn=1.22.22-r9`), for projects with a `yarn.lock`: `yarn install --frozen-lockfile`. The run variant has no yarn.
