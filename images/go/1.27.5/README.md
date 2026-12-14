# go 1.27.5

Distroless **runtime for static Go binaries**, plus a **build** variant with the **Go 1.27**
toolchain, both built from pinned [Wolfi](https://github.com/wolfi-dev) packages. The run variant
has no Go at all: your binary is the only program in the image.

```
ghcr.io/firestartr-pro/base-images/go:1.27.5-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/go:1.27.5-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/go:1.27                # floating: newest 1.27.x revision (also 1.27-run, 1.27-build)
ghcr.io/firestartr-pro/base-images/go:1                   # floating: newest Go 1 release (also 1-run, 1-build)
```

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | CA certificates, tzdata and the nonroot user: no Go, no libc, no shell; no entrypoint (yours) |
| **build** | `-build` | Go 1.27.5, git and a shell (busybox); `CGO_ENABLED=0`, `GOTOOLCHAIN=local`; `CMD ["/bin/sh"]`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | nothing but your binary: `/etc/ssl/certs/ca-certificates.crt`, `/usr/share/zoneinfo`, `/etc/passwd` |
| Shell / package manager | **none** (no `sh`, busybox, `apk`, `go` or libc) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | none: set it to your binary |
| Env | `LANG=C.UTF-8`, `SSL_CERT_FILE` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 3 Wolfi packages (44 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`go` template](../../../templates/go/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

```dockerfile
ARG BASE_TAG=1.27.5-r<N>

# Build stage: the Go toolchain, git and a shell. CGO_ENABLED=0 is already set.
FROM ghcr.io/firestartr-pro/base-images/go:${BASE_TAG}-build AS build
COPY --chown=65532:65532 go.mod go.sum ./
RUN go mod download
COPY --chown=65532:65532 . .
RUN go build -trimpath -ldflags="-s -w" -o /tmp/app ./cmd/server

# Runtime stage: your binary and nothing else.
FROM ghcr.io/firestartr-pro/base-images/go:${BASE_TAG}
COPY --from=build /tmp/app /app/app
ENTRYPOINT ["/app/app"]
```

- **Static binaries only.** The run variant has no libc, so build with `CGO_ENABLED=0` (the build
  variant's default). A dependency that needs cgo won't run here: use the `rust` run image (glibc)
  for such a binary, or drop the cgo dependency.
- **The toolchain is pinned.** `GOTOOLCHAIN=local` makes a `go` line in `go.mod` newer than 1.27
  fail the build, instead of downloading an unpinned toolchain. Move to the image of the newer Go.
- The build variant has git, for modules fetched from a repository and for the VCS information
  `go build` embeds.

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
  - { name: tmp, mountPath: /tmp }      # only if the app writes to /tmp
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
scripts/build images/go/1.27.5          # native platform, loaded into Docker
scripts/test  images/go/1.27.5          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/go/1.27.5 --variant build
scripts/lint  images/go/1.27.5          # hadolint + shellcheck
scripts/wolfi-lock images/go/1.27.5     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant. The run variant can't run anything by itself, so the smoke test (`smoke/`) is a
small Go app compiled on the build variant and run on the run variant under
`--read-only --cap-drop ALL`.
