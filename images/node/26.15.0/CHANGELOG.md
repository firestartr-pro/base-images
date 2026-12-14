# Changelog: node 26.15.0

One entry per released revision, newest first. Written by the release workflow from the pull request description.

## 26.15.0-r0 — 2026-12-14 ([#23](https://github.com/firestartr-pro/base-images/pull/23)) · `1ac7775`

- New upstream version: node 26.15.0 (Wolfi `nodejs-26=26.15.0-r0`).

- The build variant includes yarn 1 (classic, `yarn=1.22.22-r9`), for projects with a `yarn.lock`: `yarn install --frozen-lockfile`. The run variant has no yarn.
