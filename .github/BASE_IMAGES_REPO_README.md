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
| `README.md`, `.gitignore` | you | created once; pr-verify rewrites the images table in `README.md` |

A file that already exists when the feature is installed is kept as it is: a repository created
with an initial README keeps it, and the first PR appends an `## Images` section with the table
to it.

Firestartr writes the feature's files without the executable bit, so the workflows and the scripts
call each other through their interpreter: `bash scripts/<name>`, `python3 scripts/release-tool.py`.
Do the same locally.

## 3. Setup

The feature can't create everything the workflows need. Once per repository:

1. **Let GitHub Actions open PRs.** `wolfi-update` opens its PRs with `GITHUB_TOKEN`: enable
   *Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and
   approve pull requests* (in the organization's settings first, if it's off there). Without it
   only the weekly update fails. No GitHub App, secret or environment is needed: every workflow
   uses `GITHUB_TOKEN`, and nothing commits to `main` (§7). A workflow's approval can't merge a PR
   on its own as long as `main` requires a code owner's (§10.1).
2. **Merge settings:** squash merge (the PR description becomes the release notes), auto-merge
   allowed and delete branch on merge.
3. **Package access.** The images are pushed by `GITHUB_TOKEN` and belong to this repository, and
   new packages are private. A service repository's build pulls them with its own `GITHUB_TOKEN`,
   so it needs read access to each package it builds on:
   - **In an enterprise-owned organization, make the packages internal** (each package's settings
     → Change visibility). Any workflow in the enterprise can then pull them, with no
     per-repository grant, while they stay hidden outside it. The organization must allow internal
     packages (organization settings → Packages → Package creation).
   - Otherwise, add each service repository under "Manage Actions access" in each package's
     settings, or make the packages public.
4. **Optional, recommended: protect `main`** (§10.1).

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
- **Exception: a runtime line Wolfi doesn't maintain.** Wolfi's free repository keeps only the newest
  line of some runtimes (Node.js 24 stopped getting updates there when 26 became the newest). Such an
  image takes the project's official build instead: `x-upstream` (`source`, `line`) in `compose.yaml`
  in place of `x-wolfi.runtime`. `scripts/upstream-lock` pins its URL and SHA256 per platform in the
  Dockerfile's `ADD --checksum` lines, from checksums signed by the project's release keys. The rest
  of the image is Wolfi packages as usual. Only `nodejs.org` is supported today. Prefer the Wolfi
  package whenever Wolfi maintains the line: Trivy can't see an upstream build (§7.1, §7.5).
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
- **The build variant is also the debug image for production.** Distroless run images have
  nothing to `kubectl exec` into. Attach the build variant of the same release to the running pod
  as an ephemeral container (`kubectl debug --target=<container> --profile=restricted`): same uid,
  no capabilities, and it sees the app's processes, files and network. For that, add the debugging
  tools to `x-wolfi.build-packages`: `curl`, `drill` (DNS), `netcat-openbsd` (`nc`) and `jq` all
  work without capabilities and add little size. A run-only image (`nginx`) is debugged with
  another image's build variant that has the same uid. Full guide: firestartr-pro/base-images
  [`docs/prod-debugging.md`](https://github.com/firestartr-pro/base-images/blob/main/docs/prod-debugging.md).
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
  - **Automated updates:** Dependabot (`package-ecosystem: docker`) understands these tags,
    both an exact `3.15.2-r0-build` and a floating tag pinned by digest (`3.15-build@sha256:...`),
    as long as the consumer writes each `FROM` out: it doesn't resolve `ARG`s in `FROM`. Details:
    firestartr-pro/base-images [`docs/updating-base-images.md`](https://github.com/firestartr-pro/base-images/blob/main/docs/updating-base-images.md).
- **Releases are immutable:** publishing a tag that already exists aborts (exit code `17`)
  unless explicitly overridden (§7.3). Every change to the image therefore needs a revision bump.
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

A folder where only the tests changed (`container-structure-test*.yaml`, `smoke-test.*`, `smoke/`) is
built and tested like the rest, but merging releases nothing: it needs no revision bump and gets no
CHANGELOG entry.

1. **Docs:** the `CHANGELOG.md` entry of every changed image (`<version>-r<revision>`, from the PR
   description's `## Release notes`) and the README images table (§8), by `scripts/pr-docs`. When
   they're out of date, pr-verify commits them to the PR branch (one commit signed by GitHub, by
   `github-actions`). Editing the description re-runs it and rewrites the entry, so `git pull`
   before your next push. That commit only changes Markdown, so the same run goes on verifying the
   images and reports `pr_verify` on it as a commit status: GitHub doesn't run workflows on commits
   made with `GITHUB_TOKEN` (it shows a run awaiting approval instead, which you can ignore). A PR
   from a fork gets no commit (its token is read-only), and `pr_verify` fails until a maintainer
   pushes them:
   `scripts/pr-docs origin/main --pr <N> --body-file <(gh pr view <N> --json body --jq .body)`.
2. **Lint:** hadolint on every Dockerfile and template, shellcheck on every shell script, and
   actionlint and zizmor (security) on the workflows. Findings appear as PR annotations.
3. **Revision check:** if the PR releases the image and `<version>-r<revision>` already exists in the
   release registry, fail.
4. **Build + push snapshot** of every variant to the snapshot registry as
   `<version>-r<rev>[-build]-pr<N>` and `<version>-r<rev>[-build]-pr<N>-<sha>`.
5. **Structure tests** per variant and platform: OCI labels, user `65532`, no `/bin/sh`, busybox or
   `apk` in the run variant, the runtime works, expected env vars set.
6. **Dockle** (CIS Docker benchmark) → annotations.
7. **Trivy:** a fixable CRITICAL vulnerability fails the PR. For a runtime taken from upstream
   (§4.2), a newer security release of its line is a warning (⚠️ in the PR comment), and a download
   whose SHA256 isn't the one in the project's signed checksums fails the PR.
8. **Smoke test:** a tiny app (`smoke-test.*`, or an app built on the image under `smoke/`) run with
   `--read-only --cap-drop ALL --security-opt no-new-privileges --user 65532`.
9. **PR comment** (replaced on each push): what the PR will release, `docker pull` commands for the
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

The CHANGELOG entry and the README table came with the merged PR (§7.1): the release never commits
to `main`.

**Firestartr's own commits release nothing.** Firestartr installs and upgrades the feature with
one commit per file (`ci: <component> <feature version>`, by the org's Firestartr app), so an image
folder can be half-written at any of them. Publish what they added by hand (§7.3).

Only one release runs at a time; the others wait their turn in merge order (`queue: max`, up to
100 waiting).

### 7.3 Manual (re-)publish (`workflow_dispatch` on release)

Inputs: `contexts` (comma-separated image folders), `override_revision` (bool; allows overwriting
an existing revision) and optional `notes_pr` (take the release notes from that PR's description).

Without `notes_pr`, the release notes say who re-published the image by hand. An image version
with no earlier release gets `First release.` instead, e.g. the image this repository starts with.
That also applies to a new image folder pushed to `main` without a PR.

A manual publish writes no `CHANGELOG.md` entry (only PRs do, §7.1). The image this repository
starts with comes with its `First release.` entry already written.

### 7.4 Wolfi update (weekly, Mondays 06:00 UTC, or by hand)

Re-resolves the pins of the newest folder of every image line against Wolfi and opens PRs:

- dependency updates within the same patch → PR bumping the pins and the **revision**;
- new upstream patch → PR adding the **new patch folder** at `r0`. For an image with `x-upstream`
  (§4.2), the new patch is the one its project publishes.

The PRs are opened with `GITHUB_TOKEN` (§3), which runs no workflow until someone approves it, so
`wolfi-update` starts pr-verify on each one itself with `workflow_dispatch`. A PR ignores the check
runs of such a run, so it reports `pr_verify` as a commit status too. Then the PRs go through the
normal review → squash-merge → release flow.

An update whose branch already has a PR (open, merged or closed) is skipped. If a PR can't be
opened, the run fails at the end, and the next run pushes its update over that branch and opens it.
If an upstream project (§4.2) can't be read or its download can't be pinned, the other images still
get their updates, and the run fails at the end too.

### 7.5 Nightly security scan

Runs Trivy (CRITICAL, fixable) against the **latest revision of every minor version** (from the
GitHub Releases), both variants, and keeps **one issue per image** in sync: opened or updated with the
CVEs and their fixed versions, closed once a clean revision is released. A runtime taken from upstream
(§4.2) is also checked for a newer security release of its line, whatever its severity, but only in
the newest published version of the line: once a newer one is released, the older ones aren't checked,
and closing their issue names the replacement. If the upstream project can't be read, the issue still
gets the Trivy findings but isn't closed, and the job fails.

### 7.6 Snapshot cleanup

When a PR closes, delete its snapshot tags from the snapshot registry, then the platform and
attestation manifests they leave untagged.

## 8. README images table

Regenerated by pr-verify (§7.1) between the `images-table` markers of `README.md`, from the image
folders: **one row per image line** (image + minor version) with the floating `<minor>` tag of each
variant (always the newest release of the line) and links to the newest folder's CHANGELOG, folder
and README. The pinned tags are in the CHANGELOG, each entry with a link to its GitHub Release
(digests, SBOMs).

Nothing in a row depends on the revision: it changes only when an image line or a newer patch
folder appears. It's an HTML table with each row on several lines, of which only one can change,
so two PRs that change neighbouring rows (`wolfi-update` opens one per image line, often several at
once) still merge without conflicts.

## 9. Supply chain of the repository itself

- Third-party GitHub Actions are pinned to full commit SHAs.
- Workflow jobs get the least `permissions` they need. Untrusted values (PR body, plan JSON) reach
  scripts through environment variables, never through `${{ }}` inside `run:`.

## 10. Contribution rules

- Always squash-merge. The PR description becomes the release notes.
- Every change to an image bumps the revision, or adds a new patch folder. Changes to only its tests
  or Markdown don't.
- All package versions pinned, all OCI labels set, all PR checks green before merge.

### 10.1 Protection of `main` (recommended)

Firestartr doesn't manage rulesets, so add them by hand in *Settings → Rules → Rulesets*:

| Ruleset | Rules | Bypass |
| --- | --- | --- |
| `main: reviews` | pull request with a code owner's approval | repository admins |
| `main: checks and signatures` | `pr_verify` passes, signed commits, no force-push, no deletion | repository admins |

No workflow needs to bypass them: every change, the CHANGELOG and README included, reaches `main`
through a PR. Firestartr's own app must be able to write the feature's files to `main`: add it to
the bypass list of both rulesets.
