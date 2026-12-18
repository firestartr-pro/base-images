# Keeping your base images up to date

How your service follows new releases of the base images depends on how it uses them:

| You use | Pin | Who moves it to a new release |
|---|---|---|
| **A. Your own Dockerfile** | each `FROM` with tag and digest, written out | **Dependabot**: a PR per new release |
| **B. A template** (`compose.yaml`) | nothing: the template's floating tag (`3.15`) | **every build**, with `--pull` |

Pinning a template (an exact `BASE_TAG`, the template by commit SHA) is possible, but nothing
updates it for you: Dependabot reads neither `build.args` in `compose.yaml` nor git URLs. If you
need a pinned, reproducible build, use option A.

Contents:
- [A. Your own Dockerfile, with Dependabot](#a-your-own-dockerfile-with-dependabot)
- [B. A template, floating](#b-a-template-floating)
- [Exact tag or floating tag](#exact-tag-or-floating-tag)
- [Finding a digest](#finding-a-digest)
- [Why the digest](#why-the-digest)
- [How this was tested](#how-this-was-tested)

## A. Your own Dockerfile, with Dependabot

Write each `FROM` out: registry, image, tag and digest. Dependabot doesn't resolve `ARG`s in
`FROM` lines, so an image built from `${...}` is invisible to it. Each variant is its own image,
so the build variant has its own digest:

```dockerfile
FROM ghcr.io/firestartr-pro/base-images/node:26.15.0-r1-build@sha256:7c9e31a5d5357a578e80c8ffd137b583337bd58e639be125c7232dd3ab1067d9 AS build
# ...
FROM ghcr.io/firestartr-pro/base-images/node:26.15.0-r1@sha256:f5c907db77e04a0b033989040d4e00c1671cfbad1ddc24795178af106dc82c93
```

And `.github/dependabot.yml` (`directory` is the folder that holds the Dockerfile):

```yaml
---
version: 2
updates:
  - package-ecosystem: docker
    directory: /
    schedule:
      interval: daily
```

Our packages are public, so Dependabot needs no registry credentials. When we publish a newer
release, it opens a PR that moves the tag and the digest together. Your PR checks build it, and
merging deploys the new base like any other change.

_Pending test: how Dependabot handles our `<version>-r<revision>` and `-build` tags (an exact tag
one release behind), and a floating tag with a stale digest. This section will show the PRs it
opens._

## B. A template, floating

The templates default to the floating tag of each line (`BASE_TAG=3.15`, `SERVER_TAG=1.31`):
every build takes the newest release of that line. Build with `--pull` (Compose: `pull: true`),
or Docker may reuse an older copy it already has. No bot is needed. The trade-off is that the
build isn't reproducible: rebuilding the same commit later may give a newer base.

## Exact tag or floating tag

| Tag | Example | A new release means |
|---|---|---|
| exact release | `26.15.0-r1` | a new tag and digest |
| floating, minor line | `26.15` | the same tag, a new digest (revisions and patches of that line) |

With option A, both work, pinned by digest: the build is reproducible either way. With an exact
tag, the Dependabot PR shows which release you move to. With a floating tag, only the digest
changes.

## Finding a digest

- **The GitHub Release** of each image (`<image>@<version>-r<revision>`) lists both variants with
  their digest and tags.
- **From the registry:**

  ```bash
  docker buildx imagetools inspect ghcr.io/firestartr-pro/base-images/node:26.15.0-r1-build \
    --format '{{.Manifest.Digest}}'
  ```

The digest is that of the multi-platform index: the same one works on amd64 and arm64. With a
digest, Docker pulls by digest and the tag is only documentation, so keep the pair consistent.

## Why the digest

- **Exact tags don't move by policy, not by mechanism.** A release can be re-published with
  `override_revision` (release → *Run workflow*). When its packages are unchanged the build gives
  the same digest, but nothing forces that.
- **A floating tag without a digest changes under you on every release.**

A Dockerfile pinned by digest keeps building exactly what it was tested with, until a PR moves it.

## How this was tested

_Pending._ The `ARG` form was tested first, in two services that consume these images: Dependabot
ran and found no image at all, because it doesn't resolve `${...}` in `FROM`.
