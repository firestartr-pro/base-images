# Changelog: python 3.15.3

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 3.15.3-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.15.3-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 3.15.3-r0 — 2026-12-14 ([#25](https://github.com/firestartr-pro/base-images/pull/25)) · `1917897`

- New upstream version: python 3.15.3 (Wolfi `python-3.15=3.15.3_git20261211-r0`).
