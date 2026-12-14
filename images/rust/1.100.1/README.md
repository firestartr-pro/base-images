# rust 1.100.1

Distroless **runtime for Rust binaries** (glibc and libgcc), plus a **build** variant with
**Rust 1.100** (rustc, cargo) and gcc as the linker, both built from pinned
[Wolfi](https://github.com/wolfi-dev) packages. The run variant has no Rust: your binary is the only
program in the image.

```
ghcr.io/firestartr-pro/base-images/rust:1.100.1-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/rust:1.100.1-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/rust:1.100                # floating: newest 1.100.x revision (also 1.100-run, 1.100-build)
ghcr.io/firestartr-pro/base-images/rust:1                    # floating: newest Rust 1 release (also 1-run, 1-build)
```

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | glibc, libgcc (unwinding), CA certificates, tzdata and the nonroot user: no Rust, no shell; no entrypoint (yours) |
| **build** | `-build` | rustc and cargo 1.100.1, gcc as the linker, glibc headers and a shell (busybox); `CMD ["/bin/sh"]`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | glibc and libgcc_s, the same build the build variant links against; CA bundle, tzdata |
| Shell / package manager | **none** (no `sh`, busybox, `apk`, `rustc`, `cargo` or linker) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | none: set it to your binary |
| Env | `LANG=C.UTF-8`, `SSL_CERT_FILE` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 7 Wolfi packages (61 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`rust` template](../../../templates/rust/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

```dockerfile
ARG BASE_TAG=1.100.1-r<N>

# Build stage: rustc, cargo, gcc and a shell.
FROM ghcr.io/firestartr-pro/base-images/rust:${BASE_TAG}-build AS build
COPY --chown=65532:65532 . .
RUN cargo build --release --locked

# Runtime stage: your binary, on the glibc it was linked against.
FROM ghcr.io/firestartr-pro/base-images/rust:${BASE_TAG}
COPY --from=build /app/target/release/myapp /app/myapp
ENTRYPOINT ["/app/myapp"]
```

- **No OpenSSL in the run variant.** Use rustls for TLS (e.g. `reqwest` with `rustls-tls`); the
  CA bundle is there. A crate that links OpenSSL (`openssl-sys`) doesn't build on this image.
- Build on `-build` and run on the run variant **of the same tag**: the binary links the glibc
  of the build variant, which is exactly the run variant's.
- `CARGO_HOME` is `/home/nonroot/.cargo` in the build variant.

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
scripts/build images/rust/1.100.1          # native platform, loaded into Docker
scripts/test  images/rust/1.100.1          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/rust/1.100.1 --variant build
scripts/lint  images/rust/1.100.1          # hadolint + shellcheck
scripts/wolfi-lock images/rust/1.100.1     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant. The run variant can't run anything by itself, so the smoke test (`smoke/`) is a
small Rust app compiled on the build variant and run on the run variant under
`--read-only --cap-drop ALL`.
