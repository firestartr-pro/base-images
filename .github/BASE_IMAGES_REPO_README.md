# Base images repository

Installed and kept up to date by Firestartr's `base_images_repo` feature: don't edit this file, the
workflows or `scripts/` here, they are overwritten on every feature upgrade. Everything else
(`images/`, `templates/`, `README.md`) is yours.

## 1. Purpose

This repository builds, tests and releases **hardened base images** that `firestartr-pro`'s services
use in their final (runtime) stage, plus a matching build image for their build stage. They replace
public images such as `python:3.15-slim`: distroless, non-root, built from pinned packages,
scanned, and versioned immutably.

It builds **base** images only; application images are out of scope. Each release also has a
**build variant** with the same runtime plus a shell and the language's package manager, for
services' build stages (§4.3).

| Item | Value |
|---|---|
| Repository | `firestartr-pro/base-images`, managed by Firestartr |
| Branch strategy | Trunk-based on `main`; **squash merge** |
| Release registry | `ghcr.io/firestartr-pro/base-images/<image>` |
| Snapshot registry | `ghcr.io/firestartr-pro/base-images-snapshots/<image>` (PR builds and release candidates) |
| First image | `python` 3.15.2 (`images/python/3.15.2`), with its template `templates/python` |

## 2. What the feature installs

| Path | Owner | |
|---|---|---|
| `.github/workflows/` (pr-verify, release, wolfi-update, nightly-scan, snapshot-cleanup) | feature | overwritten on upgrade |
| `scripts/` | feature | overwritten on upgrade |
| `.hadolint.yaml`, `.shellcheckrc`, this file | feature | overwritten on upgrade |
| `images/python/3.15.2/` | you | created once, then yours: the example image, released like any other |
| `templates/python/Dockerfile`, `templates/README.md` | you | created once; one template per image, evolved with it |
| `README.md`, `.gitignore` | you | created once; the release rewrites the images table in `README.md` |

A file that already exists when the feature is installed is kept as it is: a repository created
with an initial README keeps it, and the first release appends an `## Images` section with the
table to it.

Firestartr writes the feature's files without the executable bit, so the workflows and the scripts
call each other through their interpreter: `bash scripts/<name>`, `python3 scripts/release-tool.py`.
Do the same locally.

## 3. Setup

The feature can't create everything the workflows need. Once per repository:

1. **The release bot.** The `docs` job of `release` (CHANGELOG and README commit) and
   `wolfi-update` (update PRs) authenticate as the org's Firestartr **state GitHub App**
   (`fs-<org>-state`, installed on this repository):
   - variable `FS_STATE_CLIENT_ID`: the app's client ID;
   - secret `FS_STATE_PEM_FILE`: the app's private key.

   Set them in the component's Firestartr definition (`providers.github.vars.actions` and
   `secrets.actions`, the key from a secrets definition) or by hand. Without them the images
   are still built, tested and released; only those two jobs fail, saying what's missing.
2. **The `release` environment.** Both jobs run in the `release` environment, which GitHub creates on
   first use. The app may push to `main` without review, so restrict the environment to `main`
   (*Settings → Environments → release → Deployment branches*) and keep the key there, as an
   environment secret instead of a repository one, for full isolation.
3. **Merge settings:** squash merge (the PR description becomes the release notes), auto-merge
   allowed and delete branch on merge.
4. **Package access.** The images are pushed by `GITHUB_TOKEN` and belong to this repository, and
   new packages are private. A service repository's build pulls them with its own `GITHUB_TOKEN`,
   so it needs read access to each package it builds on:
   - **In an enterprise-owned organization, make the packages internal** (each package's settings
     → Change visibility). Any workflow in the enterprise can then pull them, with no
     per-repository grant, while they stay hidden outside it. The organization must allow internal
     packages (organization settings → Packages → Package creation).
   - Otherwise, add each service repository under "Manage Actions access" in each package's
     settings, or make the packages public.
5. **Optional, recommended: protect `main`** (§10.1).

Then publish the first release: *Actions → release → Run workflow* with `contexts`
`images/python/3.15.2`.

## 4. Image requirements

### 4.1 Hardening (mandatory for every run image)

These rules apply to the **run** variant, the one services deploy. The build variant (§4.3) only
exists in build stages and relaxes rule 1.

1. **No shell, no package manager.** The final stage is `FROM scratch` plus a root filesystem
   assembled from Wolfi packages. `/bin/sh`, busybox and `apk` must not exist in the image.
2. **Non-root.** The image runs as `65532:65532` (`nonroot`) by default.
3. **Read-only root filesystem compatible.** The image must work with `--read-only`; anything
   that writes uses explicitly mounted paths (`/tmp`, caches). Python images set
   `PYTHONDONTWRITEBYTECODE=1`.
4. **Minimal content.** Only the runtime and what it needs: `wolfi-baselayout`,
   `ca-certificates-bundle`, `tzdata` and the language runtime. For a compiled language the run
   variant has no toolchain: it's only in the build variant.
5. **Debugging** uses ephemeral containers (`kubectl debug`), never a shell inside the image.

### 4.2 Sources and pinning

- **Base source: Wolfi packages** (`apk.cgr.dev/chainguard`), installed from
  `cgr.dev/chainguard/wolfi-base` in a builder stage into an empty rootfs. Wolfi packages are free
  and versioned, so images get exact version selection plus Wolfi's fast CVE fixes.
- **Every installed package version is pinned** (`apk add pkg=<version>`), transitive
  dependencies included. `scripts/wolfi-lock` resolves the set from the top-level packages in
  `compose.yaml` (`x-wolfi.packages`) and writes the pins into the Dockerfile. It holds the runtime
  package (`x-wolfi.runtime`) to the folder's version, and with it every package of the same Wolfi
  recipe, listed or pulled in as a dependency. A package of another version of the family is
  replaced by its counterpart. hadolint DL3018 rejects unpinned packages, and the `pins` test
  compares the image's apk database with the Dockerfile pins.
- The `wolfi-base` builder image is pinned by digest in the `FROM` line.
- The apk database (`/lib/apk/db/installed`) and `/etc/os-release` are kept in the image (the
  `apk` binary is not), so Trivy and the SBOM see every package.

### 4.3 Variants

Every release (`<image>@<version>-r<revision>`) is published as two variants, from one
`compose.yaml` and one Dockerfile:

| Variant | compose service / Dockerfile target | Content |
|---|---|---|
| **run** | `run` (the Dockerfile's last stage, so the default) | the runtime of §4.1 |
| **build** | `build` | the run variant's packages, plus `x-wolfi.build-packages` (busybox for a shell and the language's package manager or toolchain, such as `py3.15-pip`), with busybox's applet links created at build time. Nonroot, same workdir, no entrypoint (`CMD ["/bin/sh"]`), no `apk` |

- The build variant's root filesystem is the run variant's plus one `apk add` in a
  `rootfs-build` stage. `scripts/wolfi-lock` resolves both in the same run and refuses a build
  package that would change any runtime pin, so **both variants carry the same runtime**: a
  virtualenv built on `-build` works on the run variant of the same tag.
- Tests: `container-structure-test.build.yaml`, the pin check against the rootfs and
  rootfs-build stages, Dockle and Trivy. The read-only smoke test is for the run variant only.
- The build variant is optional (a web server image may have only `run`).
- `x-wolfi.runtime` (the package whose upstream version is the image's version) is usually in the
  run set. For a compiled language it's the toolchain, so it's only in `build-packages`;
  `wolfi-lock` holds it, and every package of its recipe, to the folder's version wherever it's listed.

### 4.4 Platforms

Configurable per image in `compose.yaml`; **default `linux/amd64` + `linux/arm64`**
(multi-arch manifest).

### 4.5 OCI labels

Declared in each image's Dockerfile (tests fail if any is empty): `vendor`, `authors`, `licenses`,
`title` and `description`. Added automatically by the build script (local and CI): `source`,
`revision` (commit SHA), `ref.name`, `documentation` (link to the image README), `version` and
`created`.

### 4.6 Consumer guidance (documented in each image README)

Kubernetes workloads using these images should set `runAsNonRoot: true`,
`allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]` and
`readOnlyRootFilesystem: true`, mounting `emptyDir` volumes only where the app writes.

### 4.7 Dockerfile templates

`templates/<image>/Dockerfile` are ready-made Dockerfiles for apps on these images, one per image,
so a service doesn't have to write one. Each installs dependencies on the build variant and runs on
the run variant of the same tag, with no `CMD` beyond a neutral default (the command belongs to the
deployment).

- **Two ways to consume one, same file:** copied into the service repo (the build context is the
  service), or built from this repository (the build context is the template folder, a git URL
  `#<ref>:templates/<image>`, and the service's code is the named context `source`).
- **Parameters are build args only, with reserved names:** `BASE_TAG` (the image's tag; default:
  its floating minor), `BASE_REGISTRY` and `WRITABLE_DIRS` (top-level directories owned by
  nonroot, since the runtime has no shell). A new template reuses them and adds only options
  specific to its language.
- **Hardening matches the images:** app files are owned by root, the app runs as nonroot, and the
  result runs with a read-only root filesystem.
- **Versioning:** consumers pin a commit SHA of this repository. Template changes don't trigger an
  image release, and `scripts/lint --all` runs hadolint on them.

## 5. Versioning and tags

- Immutable release tag: **`<version>-r<revision>`**, e.g. `python:3.15.2-r0`.
- Floating tags, moved on each release to the newest revision: `<version>` (`3.15.2`), `<minor>`
  (`3.15`), `<major>` (`3`). The minor and major tags move only if the release is the newest
  version of that line.
- **Variants are a tag suffix** on every one of those tags:
  - run: no suffix, and the same image again as `-run`. A tag without a suffix is always the run
    variant.
  - build: `-build` (`3.15.2-r0-build`, `3.15.2-build`, `3.15-build`, `3-build`).
  - Both variants of a release move together.
  - Tools that read versions from tags (Renovate) treat everything after the first `-` as a
    suffix. For automated updates, use a floating tag pinned by digest (`3.15-build@sha256:...`).
- **Releases are immutable:** publishing a tag that already exists aborts (exit code `17`)
  unless explicitly overridden (§7.3). Every change therefore needs a revision bump.
- One folder **per patch version**: a new upstream patch means a new folder (copied from the
  previous one, revision reset to `0`); changes within the same patch bump the revision in place.

## 6. Local build parity

- `compose.yaml` (Compose Build Specification) is the single build spec for each image: the `run`
  and `build` services (tags, Dockerfile targets), the shared `x-build` block (context, platforms,
  build args), plus the `x-wolfi` extension (runtime package, top-level packages, build-variant
  packages).
- **Build args** go in `x-build.args` and reach the Dockerfile as `ARG <NAME>`. Example:
  `NONROOT_ID` (uid/gid of `nonroot`, default `65532`, which the tests expect).
- `scripts/build` wraps `docker buildx bake` over `compose.yaml`. **CI and developers run the
  same script**, so a local build produces the same image as the release pipeline. Only the
  registry and push flags differ.
- All tools run as pinned container images (hadolint, shellcheck, actionlint, zizmor, Dockle, Trivy) or a
  checksum-verified binary (container-structure-test).
- `scripts/test` runs the structure tests, pin check, Dockle, Trivy and the smoke test locally.
  `scripts/release` rehearses a full release against a local registry (`registry:2`).

## 7. Pipelines

### 7.1 PR verify (on every push to a PR) — check `pr_verify`

For each image folder changed by the PR (`scripts/contexts`). A change that can't change the image
doesn't count: Markdown (`README.md`, `CHANGELOG.md`), or a `compose.yaml` whose resolved config is
the same (comments), when it's the folder's only change.

1. **Lint:** hadolint on every Dockerfile and template, shellcheck on every shell script, and
   actionlint and zizmor (security) on the workflows. Findings appear as PR annotations.
2. **Revision check:** if `<version>-r<revision>` already exists in the release registry, fail.
3. **Build + push snapshot** of every variant to the snapshot registry as
   `<version>-r<rev>[-build]-pr<N>` and `<version>-r<rev>[-build]-pr<N>-<sha>`.
4. **Structure tests** per variant and platform: OCI labels, user `65532`, no `/bin/sh`, busybox or
   `apk` in the run variant, the runtime works, expected env vars set.
5. **Dockle** (CIS Docker benchmark) → annotations.
6. **Trivy:** a fixable CRITICAL vulnerability fails the PR.
7. **Smoke test:** a tiny app (`smoke-test.*`, or an app built on the image under `smoke/`) run with
   `--read-only --cap-drop ALL --security-opt no-new-privileges --user 65532`.
8. **PR comment** (replaced on each push): what the PR will release, `docker pull` commands for the
   snapshots, a **preview of the release notes** and the check results.

### 7.2 Release (on squash-merge to `main`)

For each image folder changed by the merged commit (the same rule as §7.1):

1. Abort with exit `17` if the tag (of either variant) already exists.
2. **Build once** at the merge commit, every variant, with SBOM and provenance attestations, pushed
   as release candidates to the snapshot registry (`<tag>[-build]-rc-<sha>`).
3. **Test** each candidate on every platform (same checks as the PR).
4. **Promote**: copy each candidate to the release registry with the same digest and attestations,
   then delete the candidate tags.
5. Move the floating tags of each variant (§5).
6. Create a **GitHub Release** `<image>@<version>-r<revision>` with the release notes, both variants'
   digests and tags, the pull commands and the SBOMs (SPDX JSON) as assets.
7. Land **one docs commit on `main`**: the release notes (from the PR description's
   `## Release notes`) as the image's `CHANGELOG.md` entry, and the regenerated README images table.
   The state app (§3) commits it to a temporary `docs/release-*` branch (signed by GitHub), waits
   for `pr_verify` there, then fast-forwards `main` to it (`scripts/docs-commit`).

**Firestartr's own commits release nothing.** Firestartr installs and upgrades the feature with
one commit per file (`ci: <component> <feature version>`, by the org's Firestartr app), so an image
folder can be half-written at any of them. Publish what they added by hand (§7.3).

Only one release runs at a time, and GitHub keeps only the newest pending run: merge PRs one by one
and let each release start before the next merge, or re-publish the skipped ones by hand (§7.3).

### 7.3 Manual (re-)publish (`workflow_dispatch` on release)

Inputs: `contexts` (comma-separated image folders), `override_revision` (bool; allows overwriting
an existing revision) and optional `notes_pr` (take the release notes from that PR's description).

Without `notes_pr`, the release notes say who re-published the image by hand. An image version
with no earlier release gets `First release.` instead, e.g. the image this repository starts with.
That also applies to a new image folder pushed to `main` without a PR.

### 7.4 Wolfi update (weekly, Mondays 06:00 UTC, or by hand)

Re-resolves the pins of the newest folder of every image line against Wolfi and opens PRs:

- dependency updates within the same patch → PR bumping the pins and the **revision**;
- new upstream patch → PR adding the **new patch folder** at `r0`.

The PRs go through the normal PR verify → review → squash-merge → release flow.

### 7.5 Nightly security scan

Runs Trivy (CRITICAL, fixable) against the **latest revision of every minor version** in the
README table, both variants, and keeps **one issue per image** in sync: opened or updated with the
CVEs and their fixed versions, closed once a clean revision is released.

### 7.6 Snapshot cleanup

When a PR closes, delete its snapshot tags from the snapshot registry, then the platform and
attestation manifests they leave untagged.

## 8. README images table

Regenerated on every release between the `images-table` markers of `README.md`: **one row per minor
version** of each image (its latest patch and revision), with the pull references, compressed size
per platform, release date, SBOM links, and links to the CHANGELOG, the folder and the README.

## 9. Supply chain of the repository itself

- Third-party GitHub Actions are pinned to full commit SHAs.
- Workflow jobs get the least `permissions` they need. Untrusted values (PR body, plan JSON) reach
  scripts through environment variables, never through `${{ }}` inside `run:`.

## 10. Contribution rules

- Always squash-merge. The PR description becomes the release notes.
- Every change to an image folder bumps the revision, or adds a new patch folder.
- All package versions pinned, all OCI labels set, all PR checks green before merge.

### 10.1 Protection of `main` (recommended)

Firestartr doesn't manage rulesets, so add them by hand in *Settings → Rules → Rulesets*:

| Ruleset | Rules | Bypass |
| --- | --- | --- |
| `main: reviews` | pull request with approvals | the state app (§3), repository admins |
| `main: checks and signatures` | `pr_verify` passes, signed commits, no force-push, no deletion | repository admins |

The app may then push to `main` without a PR, but only commits that passed `pr_verify` and are
signed. Firestartr's own app must be able to write the feature's files to `main` too: add it to the
bypass list of both rulesets.
