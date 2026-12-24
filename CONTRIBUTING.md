# Contributing to Firestartr base images

This guide explains how to propose a change to the base images, test it locally, and get it
released.

Contents:
- [Repository structure](#repository-structure)
- [Where to edit](#where-to-edit)
- [Making a change](#making-a-change)
- [Testing locally](#testing-locally)
- [What CI does on a pull request](#what-ci-does-on-a-pull-request)
- [Releases](#releases)
- [Common issues](#common-issues)
- [Style guidelines](#style-guidelines)
- [Security issues](#security-issues)
- [License](#license)
- [Questions](#questions)

## Repository structure

```
base-images/
├── images/<image>/<version>/       # one folder per image and upstream version
│   ├── compose.yaml                # build spec: Wolfi packages (x-wolfi), variants, tag <version>-r<revision>
│   ├── Dockerfile                  # rootfs stages with every package pinned, then FROM scratch
│   ├── container-structure-test*.yaml  # structure tests, run variant and build variant
│   ├── smoke-test.* | smoke/       # read-only, no-capabilities smoke test
│   ├── README.md                   # what the image is and how to use it
│   └── CHANGELOG.md                # written by pr-verify from the PR description, don't edit
├── templates/                      # Dockerfile templates per language (templates/README.md)
├── examples/arcade/                # end-to-end example app on every image family
├── docs/                           # guides (debugging in production, ...)
├── scripts/                        # build, test, lint, wolfi-lock, release: the same scripts CI runs
└── .github/
    ├── workflows/                  # pr-verify, release, nightly-scan, wolfi-update, ...
    └── BASE_IMAGES_REPO_README.md  # how the repository works: requirements, variants, pipelines
```

## Where to edit

- **Images:** edit `images/<image>/<version>/`. A change to an image needs a revision bump (see
  [Making a change](#making-a-change)).
- **Templates, the example and the guides:** edit `templates/`, `examples/` and `docs/`. They
  are released with nothing: no image is built when they change.
- **Workflows, `scripts/`, `.hadolint.yaml`, `.shellcheckrc` and
  `.github/BASE_IMAGES_REPO_README.md`:** don't edit them here. Firestartr's `base_images_repo`
  feature installs them and overwrites them on every upgrade, so a change made only in this
  repository is reverted. Open an issue describing the change: maintainers carry it into the
  feature.
- **`CHANGELOG.md` files and the images table in `README.md`:** pr-verify writes them in your pull
  request, from its description (see below).

Read [`.github/BASE_IMAGES_REPO_README.md`](.github/BASE_IMAGES_REPO_README.md) §4 before changing
an image: the run variant's hardening rules (no shell, no package manager, nonroot, read-only
rootfs, every package pinned) are checked by CI.

## Making a change

1. **Create a branch** in this repository, or in a fork (see
   [pull requests from forks](#pull-requests-from-forks)).
2. **Change an image:** edit its folder, then **bump the revision** in `compose.yaml`
   (`image: ...:3.15.3-r1` → `-r2`). Releases are immutable: the pull request fails if that tag
   already exists. After changing packages, run `bash scripts/wolfi-lock <folder>` to re-pin them.
3. **New upstream patch version:** the weekly `wolfi-update` workflow opens these pull requests
   for you. By hand, copy the folder to the new version (`images/python/3.15.4/`) and set the
   revision to `r0`. Then update the version in `compose.yaml`, both
   `container-structure-test*.yaml` (including the regex-escaped form, `3\\.15\\.4`) and
   `README.md`, and run `bash scripts/wolfi-lock <new folder> --update-base`. Keep smoke tests
   version-agnostic: `wolfi-update` doesn't edit them.
4. **Write the release notes** in the pull request description, under a `## Release notes`
   heading. They become the CHANGELOG entry and the GitHub Release text of **every** image the
   pull request releases. Open one pull request per image when the notes differ.
   pr-verify writes the CHANGELOG entries and the README images table into your branch, as a commit
   by `github-actions`, on every push and every description edit: `git pull` before you push again.
5. **Open the pull request.** CI verifies it (see below), and its comment previews the release
   notes and lists snapshot images you can pull and try.
6. **Squash-merge** once it's approved and green: squash is the only merge method enabled.
   Merging releases the changed images.

## Testing locally

Everything CI does runs locally with the same scripts. Run them with `bash`: Firestartr installs
them without the executable bit.

### Prerequisites

- Docker with buildx and the Compose plugin. On Linux with Docker Engine, also register emulation
  for the other architecture, which `wolfi-lock` runs:
  `docker run --privileged --rm tonistiigi/binfmt --install all`. Docker Desktop includes both.
- `jq` and `python3`
- Every other tool (hadolint, shellcheck, actionlint, zizmor, container-structure-test, Dockle,
  Trivy) runs as a pinned container or a checksum-verified binary

### Build, test and lint

```bash
bash scripts/build images/python/3.15.3        # build both variants (native platform, loaded into Docker)
bash scripts/test  images/python/3.15.3        # run variant: structure, pins, dockle, trivy, smoke
bash scripts/test  images/python/3.15.3 --variant build
bash scripts/lint  images/python/3.15.3        # one folder: hadolint + shellcheck
bash scripts/lint  --all                       # everything, plus actionlint and zizmor on the workflows
bash scripts/wolfi-lock images/python/3.15.3   # re-resolve Wolfi pins (--check to only compare)
```

Uncommitted changes are fine locally: the image's revision label gets a `-dirty` suffix. CI
refuses to push an image built from uncommitted changes.

### Rehearse a release

```bash
docker run -d -p 5001:5000 registry:2
RELEASE_REGISTRY=localhost:5001/base-images SNAPSHOT_REGISTRY=localhost:5001/base-images-snapshots \
  bash scripts/release images/python/3.15.3 --out /tmp/release
```

## What CI does on a pull request

The `pr-verify` workflow runs on every push to a pull request. Its final job, `pr_verify`, is the
required check:

| Job | What it does |
|---|---|
| `plan` | which image folders changed, and whether their revision is already released |
| `lint` | hadolint, shellcheck, actionlint and zizmor; findings appear as annotations |
| `build` | a multi-platform snapshot of each changed image, every variant, pushed as `<tag>-pr<N>` |
| `test` | structure, pins, Dockle, Trivy and the read-only smoke test, per image, variant and platform (`linux/amd64`, `linux/arm64`) |
| `comment` | one comment on the pull request: what will be released, snapshot pulls, check results, release-notes preview |

Trivy fails the build on a CRITICAL vulnerability with a fix available. Accepted zizmor findings
get a `# zizmor: ignore[<audit>] -- <why>` comment inside the flagged step or trigger.

### Pull requests from forks

A fork's pull request gets a read-only token. The `build` job (which pushes snapshots to this
repository's registry) and the `comment` job can't run for it, so they fail. Linting and planning
still run. A maintainer pushes the change to a branch in this repository to run the full
verification before it's merged. pr-verify can't commit the CHANGELOG entries to a fork's branch
either: the maintainer runs `bash scripts/pr-docs origin/main --pr <N> --body-file <(gh pr view <N> --json body --jq .body)`
and pushes the result.

## Releases

On squash-merge to `main`, the `release` workflow, for each changed image folder:
- publishes `<image>:<version>-r<revision>` (and `-build`);
- moves the floating tags (`<version>`, `<minor>`, `<major>`) that it is the newest of;
- creates a GitHub Release with the notes and SBOMs.

Nothing is committed to `main`: the CHANGELOG entry and the README table came with the pull request.

Releases run one at a time, in merge order: merging several pull requests in a row is fine.

## Common issues

- **"is already released: bump the revision"**: the folder's `<version>-r<revision>` exists.
  Increase the revision in `compose.yaml`.
- **An unpinned package or a stale pin**: run `bash scripts/wolfi-lock <folder>` and commit the
  updated `Dockerfile`.
- **`wolfi-lock` refuses a build package**: adding it would change a runtime pin, and both
  variants must carry exactly the same runtime. Find a package that doesn't pull a different
  version of a runtime dependency.
- **Structure tests fail after copying a folder to a new version**: a version string was left
  behind. Look for the regex-escaped forms too (`3\\.15\\.3`, `3\\.15`).
- **`container-structure-test` can't reach Docker on macOS** (`dial unix /var/run/docker.sock`):
  Docker Desktop installed without admin rights only creates the socket in your home. Run the tests
  with `DOCKER_HOST=unix://$HOME/.docker/run/docker.sock`.

## Style guidelines

- Keep the run variant minimal. Every added package needs a reason, and a test when it's
  user-facing.
- Pin everything. Never install from a floating source in a Dockerfile.
- Comments explain *why*, not *what*. Docs are short, concrete and tested: every command in a
  README or guide should work as written.
- One change per pull request, and one image per pull request when the release notes differ.

## Security issues

Please don't report a vulnerability in a public issue. Use **Security → Report a vulnerability**
on this repository to reach the maintainers privately. CVEs in released images are tracked
automatically: the nightly scan opens a `cve-alert` issue when a fixable CRITICAL vulnerability
appears.

## License

This repository is licensed under the [Apache License 2.0](LICENSE). By contributing, you agree
that your contributions are licensed under the same terms.

## Questions

For questions or problems, open an issue on this repository.
