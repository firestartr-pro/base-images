# base-images

Hardened **base images** for Firestartr's services in `firestartr-pro`, instead of
`python:*-slim`, `node:*-alpine`, `golang`, `rust`, `eclipse-temurin`, `php:*-fpm`, `nginx` and the
like: a **run** image for the final stage of your Dockerfile and a matching **build** image for its
build stage. There's one image per language or server: see the [Images](#images) table below, and
each image's README for what its run and build variants contain.

## Quick start

A Python app on the hardened image, with **no Dockerfile**. Put this `compose.yaml` next to your
`requirements.txt` and code:

```yaml
services:
  myapp:
    build:
      context: https://github.com/firestartr-pro/base-images.git#main:templates/python
      additional_contexts:
        source: .                  # your code: the folder with requirements.txt
    command: ["-m", "myapp"]
```

```bash
docker login ghcr.io               # the images are internal to the org: a token with read:packages
docker compose up --build
```

Another language? Swap `templates/python` for `node`, `go`, `rust`, `java`, `php` or `spa`
([what each one expects](templates/README.md#dockerfile-templates)). This repository is internal
too, so Compose also needs a credential to clone it: add a `GIT_AUTH_TOKEN` secret
([how](templates/README.md#if-this-repository-is-private)). More options, and your own Dockerfile
instead, are in [Using an image](#using-an-image).

## What you get

Every image is:

- **Distroless at runtime:** the run image has no shell, no busybox and no package manager. The
  build image adds a shell, the language's toolchain or package manager, and a few debugging
  tools ([Debugging in production](#debugging-in-production)). Both are assembled from pinned
  [Wolfi](https://github.com/wolfi-dev) packages onto `scratch`.
- **Non-root:** runs as `65532:65532` by default.
- **Read-only-rootfs ready:** tested with `--read-only`, `--cap-drop ALL` and
  `no-new-privileges` on every build.
- **Pinned:** every installed package, including transitive dependencies, has an exact
  version, and CI fails if anything unpinned gets in.
- **Scanned:** Trivy blocks any release with a fixable CRITICAL vulnerability, and a nightly
  scan re-checks every released image.
- **Traceable:** OCI labels, an SBOM (SPDX) and a provenance attestation per build, plus an
  immutable `<version>-r<revision>` tag.

**Tool and service images:** [`kubectl`](images/kubectl/) (for Kubernetes jobs) and
[`rabbitmq`](images/rabbitmq/) (a message broker) aren't language runtimes, and have a shell on
purpose: job scripts and RabbitMQ's start-up scripts need one. Everything else holds: non-root,
pinned Wolfi packages, no package manager, read-only-rootfs ready, scanned and traceable.

Use them in either of two ways ([details](#two-ways-to-use-them)):

- **your own Dockerfile**: a short multi-stage file, build on `<tag>-build`, run on `<tag>`;
- **a `compose.yaml` and no Dockerfile**: point it at the [template](templates/) for the image
  you chose (`templates/python`, `templates/go`, `templates/spa`, ...) and pass your code to it.

How this repository works (requirements, variants, tags, pipelines): [.github/BASE_IMAGES_REPO_README.md](.github/BASE_IMAGES_REPO_README.md).

## Images

The newest patch and revision of every minor version. Older revisions stay available in the
registry and in [Releases](../../releases).

<!-- images-table:start -->
| Image | Latest | Pull | Size | Updated | SBOM | Changelog | Source | Docs |
|---|---|---|---|---|---|---|---|---|
| **go 1.27** | [`1.27.5-r0`](https://github.com/firestartr-pro/base-images/releases/tag/go%401.27.5-r0) | [`ghcr.io/firestartr-pro/base-images/go:1.27.5-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fgo)<br>build: [`ghcr.io/firestartr-pro/base-images/go:1.27.5-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fgo) | amd64: 434.1 KB<br>arm64: 434.1 KB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/go%401.27.5-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/go%401.27.5-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/go%401.27.5-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/go%401.27.5-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/go/1.27.5/CHANGELOG.md) | [`images/go/1.27.5`](https://github.com/firestartr-pro/base-images/tree/main/images/go/1.27.5) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/go/1.27.5/README.md) |
| **java 25.0** | [`25.0.5.1-r2`](https://github.com/firestartr-pro/base-images/releases/tag/java%4025.0.5.1-r2) | [`ghcr.io/firestartr-pro/base-images/java:25.0.5.1-r2`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fjava)<br>build: [`ghcr.io/firestartr-pro/base-images/java:25.0.5.1-r2-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fjava) | amd64: 80.9 MB<br>arm64: 78.5 MB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/java%4025.0.5.1-r2/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/java%4025.0.5.1-r2/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/java%4025.0.5.1-r2/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/java%4025.0.5.1-r2/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/java/25.0.5.1/CHANGELOG.md) | [`images/java/25.0.5.1`](https://github.com/firestartr-pro/base-images/tree/main/images/java/25.0.5.1) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/java/25.0.5.1/README.md) |
| **kubectl 1.37** | [`1.37.4-r0`](https://github.com/firestartr-pro/base-images/releases/tag/kubectl%401.37.4-r0) | [`ghcr.io/firestartr-pro/base-images/kubectl:1.37.4-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fkubectl) | amd64: 51.2 MB<br>arm64: 47.2 MB | 2026-12-14 | [amd64](https://github.com/firestartr-pro/base-images/releases/download/kubectl%401.37.4-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/kubectl%401.37.4-r0/sbom-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/kubectl/1.37.4/CHANGELOG.md) | [`images/kubectl/1.37.4`](https://github.com/firestartr-pro/base-images/tree/main/images/kubectl/1.37.4) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/kubectl/1.37.4/README.md) |
| **nginx 1.31** | [`1.31.11-r0`](https://github.com/firestartr-pro/base-images/releases/tag/nginx%401.31.11-r0) | [`ghcr.io/firestartr-pro/base-images/nginx:1.31.11-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnginx) | amd64: 8.2 MB<br>arm64: 7.1 MB | 2026-12-14 | [amd64](https://github.com/firestartr-pro/base-images/releases/download/nginx%401.31.11-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/nginx%401.31.11-r0/sbom-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/nginx/1.31.11/CHANGELOG.md) | [`images/nginx/1.31.11`](https://github.com/firestartr-pro/base-images/tree/main/images/nginx/1.31.11) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/nginx/1.31.11/README.md) |
| **node 26.15** | [`26.15.0-r0`](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.15.0-r0) | [`ghcr.io/firestartr-pro/base-images/node:26.15.0-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode)<br>build: [`ghcr.io/firestartr-pro/base-images/node:26.15.0-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode) | amd64: 55.5 MB<br>arm64: 53.5 MB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.15.0-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.15.0-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.15.0-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.15.0-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.15.0/CHANGELOG.md) | [`images/node/26.15.0`](https://github.com/firestartr-pro/base-images/tree/main/images/node/26.15.0) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.15.0/README.md) |
| **node 26.14** | [`26.14.0-r0`](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.14.0-r0) | [`ghcr.io/firestartr-pro/base-images/node:26.14.0-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode)<br>build: [`ghcr.io/firestartr-pro/base-images/node:26.14.0-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode) | amd64: 55.4 MB<br>arm64: 53.3 MB | 2026-12-09 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.14.0-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.14.0-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.14.0-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.14.0-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.14.0/CHANGELOG.md) | [`images/node/26.14.0`](https://github.com/firestartr-pro/base-images/tree/main/images/node/26.14.0) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.14.0/README.md) |
| **node 26.13** | [`26.13.1-r0`](https://github.com/firestartr-pro/base-images/releases/tag/node%4026.13.1-r0) | [`ghcr.io/firestartr-pro/base-images/node:26.13.1-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode)<br>build: [`ghcr.io/firestartr-pro/base-images/node:26.13.1-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fnode) | amd64: 55.4 MB<br>arm64: 53.3 MB | 2026-11-27 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.13.1-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.13.1-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.13.1-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/node%4026.13.1-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.13.1/CHANGELOG.md) | [`images/node/26.13.1`](https://github.com/firestartr-pro/base-images/tree/main/images/node/26.13.1) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/node/26.13.1/README.md) |
| **php 8.5** | [`8.5.13-r2`](https://github.com/firestartr-pro/base-images/releases/tag/php%408.5.13-r2) | [`ghcr.io/firestartr-pro/base-images/php:8.5.13-r2`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fphp)<br>build: [`ghcr.io/firestartr-pro/base-images/php:8.5.13-r2-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fphp) | amd64: 44.4 MB<br>arm64: 42.5 MB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/php%408.5.13-r2/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/php%408.5.13-r2/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/php%408.5.13-r2/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/php%408.5.13-r2/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/php/8.5.13/CHANGELOG.md) | [`images/php/8.5.13`](https://github.com/firestartr-pro/base-images/tree/main/images/php/8.5.13) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/php/8.5.13/README.md) |
| **python 3.15** | [`3.15.3-r0`](https://github.com/firestartr-pro/base-images/releases/tag/python%403.15.3-r0) | [`ghcr.io/firestartr-pro/base-images/python:3.15.3-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fpython)<br>build: [`ghcr.io/firestartr-pro/base-images/python:3.15.3-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fpython) | amd64: 26.4 MB<br>arm64: 25.0 MB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/python%403.15.3-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/python%403.15.3-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/python%403.15.3-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/python%403.15.3-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/python/3.15.3/CHANGELOG.md) | [`images/python/3.15.3`](https://github.com/firestartr-pro/base-images/tree/main/images/python/3.15.3) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/python/3.15.3/README.md) |
| **python 3.14** | [`3.14.11-r0`](https://github.com/firestartr-pro/base-images/releases/tag/python%403.14.11-r0) | [`ghcr.io/firestartr-pro/base-images/python:3.14.11-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fpython)<br>build: [`ghcr.io/firestartr-pro/base-images/python:3.14.11-r0-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Fpython) | amd64: 25.5 MB<br>arm64: 24.0 MB | 2026-12-14 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/python%403.14.11-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/python%403.14.11-r0/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/python%403.14.11-r0/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/python%403.14.11-r0/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/python/3.14.11/CHANGELOG.md) | [`images/python/3.14.11`](https://github.com/firestartr-pro/base-images/tree/main/images/python/3.14.11) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/python/3.14.11/README.md) |
| **rabbitmq 4.3** | [`4.3.1-r0`](https://github.com/firestartr-pro/base-images/releases/tag/rabbitmq%404.3.1-r0) | [`ghcr.io/firestartr-pro/base-images/rabbitmq:4.3.1-r0`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Frabbitmq) | amd64: 131.8 MB<br>arm64: 130.2 MB | 2026-12-09 | [amd64](https://github.com/firestartr-pro/base-images/releases/download/rabbitmq%404.3.1-r0/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/rabbitmq%404.3.1-r0/sbom-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/rabbitmq/4.3.1/CHANGELOG.md) | [`images/rabbitmq/4.3.1`](https://github.com/firestartr-pro/base-images/tree/main/images/rabbitmq/4.3.1) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/rabbitmq/4.3.1/README.md) |
| **rust 1.100** | [`1.100.1-r1`](https://github.com/firestartr-pro/base-images/releases/tag/rust%401.100.1-r1) | [`ghcr.io/firestartr-pro/base-images/rust:1.100.1-r1`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Frust)<br>build: [`ghcr.io/firestartr-pro/base-images/rust:1.100.1-r1-build`](https://github.com/orgs/firestartr-pro/packages/container/package/base-images%2Frust) | amd64: 3.6 MB<br>arm64: 2.8 MB | 2026-12-09 | run: [amd64](https://github.com/firestartr-pro/base-images/releases/download/rust%401.100.1-r1/sbom-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/rust%401.100.1-r1/sbom-linux-arm64.spdx.json)<br>build: [amd64](https://github.com/firestartr-pro/base-images/releases/download/rust%401.100.1-r1/sbom-build-linux-amd64.spdx.json) [arm64](https://github.com/firestartr-pro/base-images/releases/download/rust%401.100.1-r1/sbom-build-linux-arm64.spdx.json) | [CHANGELOG](https://github.com/firestartr-pro/base-images/blob/main/images/rust/1.100.1/CHANGELOG.md) | [`images/rust/1.100.1`](https://github.com/firestartr-pro/base-images/tree/main/images/rust/1.100.1) | [README](https://github.com/firestartr-pro/base-images/blob/main/images/rust/1.100.1/README.md) |
<!-- images-table:end -->

_The table is regenerated by the release workflow on every release._

## Using an image

Every release comes in two **variants** built from the same pinned packages:

| Variant | Tag | What it is |
|---|---|---|
| **run** | `3.15.2-r0` (or `3.15.2-r0-run`) | distroless runtime for production: no shell, no package manager, nonroot |
| **build** | `3.15.2-r0-build` | the same runtime plus a shell and the language's package manager (npm, pip, Composer) or toolchain (Go, Rust, JDK and Maven), for the build stage of your Dockerfile, plus debugging tools (`curl`, `drill`, `nc`, `jq`) for [debugging in production](#debugging-in-production) |

Build on `-build` and run on the plain tag **of the same release**, so the runtime that installed
your dependencies is exactly the one that runs them. A tag without a variant suffix is always the
run variant.

`nginx`, `kubectl` and `rabbitmq` are the exceptions: they have only the run variant. A site is
built with another image's build variant (`node:<tag>-build`) and copied into `nginx`; nothing is
built on `kubectl` or `rabbitmq`, so they have no template either.

### Two ways to use them

Pick an image from the [Images](#images) table, then either:

| | **A. Your own Dockerfile** | **B. A `compose.yaml` with the image's template** |
|---|---|---|
| You write | a short multi-stage Dockerfile | only a `compose.yaml`: no Dockerfile |
| Best when | your build has extra steps, or you want full control | your app is a standard app of its language |
| Works with | any Docker tool or CI | `docker compose`, or `docker buildx build` with a git URL |

Every language image has a matching template:

| Image | Template |
|---|---|
| `python` | [`templates/python`](templates/python/Dockerfile): installs `requirements.txt` into a virtualenv |
| `node` | [`templates/node`](templates/node/Dockerfile): `npm ci`, your `build` script, production dependencies only |
| `go` | [`templates/go`](templates/go/Dockerfile): a static binary (`go build`), alone on the run image |
| `rust` | [`templates/rust`](templates/rust/Dockerfile): the release binary (`cargo install --locked`), alone on the run image |
| `java` | [`templates/java`](templates/java/Dockerfile): your runnable jar, built with Maven or the Gradle wrapper |
| `php` | [`templates/php`](templates/php/Dockerfile): `composer install` into php-fpm, plus a `web` target with nginx in front |
| `nginx` (+ `node` to build) | [`templates/spa`](templates/spa/Dockerfile): `npm run build`, then the site on nginx with client-side routing |

#### A. Your own Dockerfile

Build on the `-build` tag, run on the plain tag of the same release:

```dockerfile
ARG BASE_TAG=3.15.2-r0

# Build stage: shell and pip available
FROM ghcr.io/firestartr-pro/base-images/python:${BASE_TAG}-build AS build
COPY requirements.txt ./
RUN python3 -m venv /app/.venv \
  && /app/.venv/bin/pip install --no-cache-dir -r requirements.txt

# Runtime: distroless, nonroot, no shell
FROM ghcr.io/firestartr-pro/base-images/python:${BASE_TAG}
COPY --from=build /app/.venv /app/.venv
COPY . .
ENTRYPOINT ["/app/.venv/bin/python3"]
CMD ["-m", "myapp"]
```

```bash
docker build -t myapp .
```

Each image's README has a complete Dockerfile for a real service, and the Kubernetes
`securityContext` to run it hardened.

#### B. A `compose.yaml` with the image's template

No Dockerfile in your repository. The template is fetched from this repository, and your code
is passed to it as the named context `source`:

```yaml
# compose.yaml in your repository
services:
  myapp:
    build:
      context: https://github.com/firestartr-pro/base-images.git#main:templates/python
      additional_contexts:
        source: .                  # your source: the folder with your code
      args:
        BASE_TAG: 3.15.2-r0
    command: ["-m", "myapp"]
```

```bash
docker compose build              # or: docker compose up --build
```

- **Pin a commit SHA** instead of `main` for builds you depend on, so template changes only
  reach you when you bump it.
- **Private copy of this repository?** Add a `GIT_AUTH_TOKEN` build secret (or `ssh: [default]` with
  an SSH URL) to the same service: [templates README](templates/README.md#if-this-repository-is-private).
- **Without Compose:** `docker buildx build --build-context source=. --build-arg BASE_TAG=3.15.2-r0 "<the same git URL>"`.
- **Need to tweak it?** Copy the template into your repository and you're back to option A,
  starting from a Dockerfile that already works.

The [templates README](templates/README.md) covers the build args (the same reserved names in
every template: `BASE_TAG`, `SERVER_TAG`, `BASE_REGISTRY`, `WRITABLE_DIRS`, ...), `.dockerignore` and
running hardened.

### A complete example

[`examples/arcade`](examples/arcade/) is a small app with one service per language image (Go gateway,
Python, Java, Rust, PHP and Node.js services, and a single-page app on nginx), each built from its
template with a plain `compose.yaml`, running hardened. Its live feed goes through RabbitMQ, run from
the `rabbitmq` image. CI runs it after every release as an
integration test of the newest images and templates.

### Which tag

| Tag (run / build) | Moves? | Use it when |
|---|---|---|
| `3.15.2-r0` / `3.15.2-r0-build` | never | you want reproducible builds and bump explicitly (e.g. with Renovate) |
| `3.15.2` / `3.15.2-build` | to the newest revision of that patch | you want rebuild fixes without version changes |
| `3.15` / `3.15-build` | to the newest patch of that minor | you want security fixes automatically |
| `3` / `3-build` | to the newest release of that major | rarely: minor upgrades can break things |

Every run tag also exists with an explicit `-run` suffix (`3.15.2-r0-run`, `3.15-run`, ...).
With a moving tag, build with `--pull`, or Docker may reuse an older copy it already has.

The packages are **internal** to `firestartr-pro`: the workflows of any repository in the org pull
them with their own `GITHUB_TOKEN` (`packages: read`), with no per-repository grants. Elsewhere,
`docker login ghcr.io` with a token that has `read:packages`.

## Debugging in production

The run images have no shell, so there is nothing to `kubectl exec` into. To look inside a running
pod, attach the build variant of the same release as an ephemeral container. You don't need a
sidecar or any capabilities, and it works in namespaces that enforce Pod Security `restricted`:

```bash
kubectl debug pod/<pod> -it -c debug \
  --image=ghcr.io/firestartr-pro/base-images/<image>:<version>-r<N>-build \
  --target=<container> --profile=restricted -- sh
```

It sees the app's processes, its files (under `/proc/1/root`) and its network. It brings a shell,
the language runtime, `curl`, `drill`, `nc` and `jq`. The details are in
**[docs/prod-debugging.md](docs/prod-debugging.md)**: what you can inspect, matching the uid, live
debugging for Node and Python, and what doesn't work on hardened nodes and why.

## How releases work

| When | What happens |
|---|---|
| **Every push to a PR** | `pr-verify`: lint (hadolint, shellcheck), revision check, multi-arch build of every variant pushed as **snapshots** to `ghcr.io/firestartr-pro/base-images-snapshots/<image>:<tag>[-build]-pr<N>`, then structure tests, pin check, Dockle, Trivy and (run variant) a read-only smoke test on every platform (for compiled languages, a smoke app compiled on the build variant). One PR comment (replaced on every push) lists what will be released, the snapshot `docker pull` commands, the check results and a **preview of the release notes**. |
| **Squash-merge to `main`** | `release`: build every variant once, test every variant and platform, **promote** to `ghcr.io/firestartr-pro/base-images`, move the floating tags, create the GitHub Release `<image>@<version>-r<revision>` (both variants, pull commands, platforms, SBOMs), then the release bot commits the CHANGELOG entry and this table straight to `main` (signed, verified by `pr_verify`, no PR). |
| **Manually** | `release` → *Run workflow* with `contexts` (comma-separated image folders), `override_revision` to re-publish, and optionally `notes_pr` to take the release notes from a given PR. |
| **Weekly** | `wolfi-update`: opens PRs when Wolfi has updated packages (new revision) or a new upstream patch (new folder). |
| **Nightly** | `nightly-scan`: Trivy on the latest revision of every image in the table, both variants; one issue per image when a fixable CRITICAL appears, closed automatically once fixed. |
| **PR closed** | `snapshot-cleanup`: deletes that PR's snapshot tags and the platform/attestation manifests left untagged. |
| **After a release** | `e2e`: builds [`examples/arcade`](examples/arcade/) on the newest released images and runs its integration tests (also on demand). |

## Contributing

1. **Change an image**: edit its folder, then **bump the revision** in `compose.yaml`
   (`image: ...:3.15.2-r1`). Releases are immutable: the PR fails if that tag already exists.
2. **New upstream patch**: copy the folder to the new version (`images/python/3.15.3/`), set
   the revision to `r0`, update the version in `compose.yaml`, both `container-structure-test*.yaml`
   and `README.md`, then run `scripts/wolfi-lock images/python/3.15.3 --update-base`.
   (The weekly `wolfi-update` workflow does this for you.)
3. **Write the release notes** in the PR description, under a `## Release notes` heading.
   They become the CHANGELOG entry and the GitHub Release text. The PR comment previews them.
4. **Squash-merge** (the only merge method enabled).

Everything CI does runs locally with the same scripts (needs Docker with buildx, `jq`,
`python3`; tools run as pinned containers):

```bash
scripts/build images/python/3.15.2        # build (native platform, loaded into Docker)
scripts/test  images/python/3.15.2        # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/python/3.15.2 --variant build
scripts/lint  --all                       # hadolint (images and templates), shellcheck, actionlint, zizmor
scripts/wolfi-lock images/python/3.15.2   # re-resolve Wolfi pins (--check to only compare)

# rehearse a full release against a local registry
docker run -d -p 5001:5000 registry:2
RELEASE_REGISTRY=localhost:5001/base-images SNAPSHOT_REGISTRY=localhost:5001/base-images-snapshots \
  scripts/release images/python/3.15.2 --out /tmp/release
```

## Layout

```
images/<image>/<version>/
  Dockerfile                      pinned Wolfi packages -> rootfs (+ rootfs-build) -> FROM scratch
  compose.yaml                    build spec: run and build variants, tag (<version>-r<revision>),
                                  platforms, build args, Wolfi packages
  container-structure-test.yaml   structure tests of the run variant (labels, user, no shell/apk, runtime)
  container-structure-test.build.yaml   structure tests of the build variant (shell, package manager)
  smoke-test.* or smoke/          tiny app run with --read-only --cap-drop ALL (smoke/ is built on the
                                  image first: compiled on the build variant, or served and probed)
  README.md                       image docs
  CHANGELOG.md                    release notes per revision (written by the release)
templates/<name>/Dockerfile       ready-made app Dockerfiles on these images (python, node, go, rust,
                                  java, php, spa); see templates/README.md
examples/arcade/                  one app using every language image and template, and rabbitmq, integration-tested
                                  after every release
scripts/                          shared tooling, the same locally and in CI; each script explains
                                  itself in its header (build, test, lint, wolfi-lock, release, ...)
.github/workflows/                pr-verify, release, e2e, wolfi-update, nightly-scan, snapshot-cleanup
```
