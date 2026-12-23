# Changelog: node 26.15.1

One entry per released revision, newest first. Written by pr-verify from the pull request description.

## 26.15.1-r2 ([#38](https://github.com/firestartr-pro/base-images/pull/38)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r2)

- No changes to the image: this revision only improves the test of `git` in the build variant.
- npm 12 blocks dependencies from git URLs by default. To use them, set `allow-git=root` in an `.npmrc` copied before `npm ci` (node only). See [Git in builds](https://github.com/firestartr-pro/base-images/blob/main/docs/git-dependencies.md).

## 26.15.1-r1 ([#37](https://github.com/firestartr-pro/base-images/pull/37)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r1)

- The build variant includes `git`, for dependencies installed from git URLs.
- The run variant is unchanged apart from the current Wolfi builds of its packages.

## 26.15.1-r0 ([#33](https://github.com/firestartr-pro/base-images/pull/33)) · [release](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.1-r0)

- New upstream version: node 26.15.1 (Wolfi `nodejs-26=26.15.1-r0`).
