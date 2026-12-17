# Changelog: python 3.14.11

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 3.14.11-r1 ([#26](https://github.com/firestartr-pro/base-images/pull/26)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r1)

- The build variant includes debugging tools, so it can be attached to a running pod as an ephemeral debug container: `curl`, `drill` (DNS), `nc` (netcat-openbsd) and `jq`. See [Debugging in production](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 3.14.11-r0 — 2026-12-14 ([#17](https://github.com/firestartr-pro/base-images/pull/17)) · `a334cf0`

- First release of the Python 3.14 line, at revision `r0`: Python 3.14.11 from pinned Wolfi packages (`python-3.14=3.14.11_git20261209-r0`), for services that can't move to 3.15 yet. `python:3` stays on the newest Python.
