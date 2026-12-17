# Changelog: go 1.27.5

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 1.27.5-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/go%401.27.5-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 1.27.5-r0 — 2026-12-14 ([#19](https://github.com/firestartr-pro/base-images/pull/19)) · `486da52`

- New upstream version: go 1.27.5 (Wolfi `go-1.27=1.27.5-r0`).
