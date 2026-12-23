# python 3.14.11

Distroless **Python 3.14** runtime for production services, built from pinned
[Wolfi](https://github.com/wolfi-dev) packages, plus a **build** variant of the same release for
the build stage of your Dockerfile.

```
ghcr.io/firestartr-pro/base-images/python:3.14.11-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/python:3.14.11-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/python:3.14                # floating: newest 3.14.x revision (also 3.14-run, 3.14-build)
```

The **3.14 line** is for services that can't move to 3.15 yet, typically because a dependency
doesn't publish 3.15 wheels and the build variant has no compiler to build it from source. New
services should use the newest Python ([`images/python/`](..)). `python:3` stays on the newest
Python 3, not on this line.

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | the runtime below: no shell, no pip, entrypoint `python3` |
| **build** | `-build` | the same pinned Python plus a shell (busybox), pip and git; no entrypoint, `CMD ["/bin/sh"]`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | CPython 3.14.11 (`/usr/bin/python3`), OpenSSL 4.0, SQLite 3.55, tzdata |
| Shell / package manager | **none** (no `sh`, busybox, `apk` or `pip`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | `["/usr/bin/python3"]` |
| Env | `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `PYTHONFAULTHANDLER=1` (tracebacks on crashes), `LANG=C.UTF-8`, `SSL_CERT_FILE` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 32 Wolfi packages (38 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`python` template](../../../templates/python/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

Build a virtualenv with the **build** variant and run it on the **run** variant of the **same
tag**: a virtualenv only works with the exact Python build that created it, and both variants
carry the same pinned Python. Both run as `nonroot` (uid 65532) in `/app`.

```dockerfile
ARG BASE_TAG=3.14.11-r<N>

# Build stage: pip and a shell are available here.
FROM ghcr.io/firestartr-pro/base-images/python:${BASE_TAG}-build AS build
COPY requirements.txt ./
RUN python3 -m venv /app/.venv \
  && /app/.venv/bin/pip install --no-cache-dir -r requirements.txt

# Runtime stage: no shell, no pip.
FROM ghcr.io/firestartr-pro/base-images/python:${BASE_TAG}
COPY --from=build /app/.venv /app/.venv
COPY src ./src
ENTRYPOINT ["/app/.venv/bin/python3"]
CMD ["-m", "src.main"]
```

- The runtime has no shell, so directories your app writes to (a SQLite volume, say) are
  created in the build stage and copied with `COPY --from=build --chown=65532:65532`.
- Dependencies from git URLs: use `git+https://`, there is no `ssh`. See
  [Git in builds](../../../docs/git-dependencies.md), which also covers copying git into the run image.
- Native wheels must be built for glibc (Wolfi is glibc-based, not musl).

## Running it hardened

The image is designed for, and tested with, a **read-only root filesystem**, no capabilities
and no privilege escalation. Those are runtime settings, so set them where the container runs:

```yaml
# Kubernetes
securityContext:
  runAsNonRoot: true
  runAsUser: 65532
  runAsGroup: 65532
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault
volumeMounts:
  - { name: tmp, mountPath: /tmp }      # only where the app writes
volumes:
  - { name: tmp, emptyDir: {} }
```

```bash
# Docker
docker run --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges <your-image>
```

Debug with an ephemeral container instead of a shell:
`kubectl debug -it <pod> --image=cgr.dev/chainguard/wolfi-base --target=<container>`.

## Build and test locally

The same scripts run in CI:

```bash
scripts/build images/python/3.14.11          # native platform, loaded into Docker
scripts/test  images/python/3.14.11          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/python/3.14.11 --variant build
scripts/lint  images/python/3.14.11          # hadolint + shellcheck
scripts/wolfi-lock images/python/3.14.11     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant; `smoke-test.py` is the smoke test of the run variant,
run under `--read-only --cap-drop ALL`.
