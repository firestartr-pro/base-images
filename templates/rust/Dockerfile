# Dockerfile template: a Rust app on the hardened rust base images.
# Compiled with the build variant (rustc, cargo, gcc as the linker, shell) against the same glibc
# the distroless run variant of the same tag carries; the binary runs there alone (no Rust, no
# shell, nonroot). Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/rust
#
# Build args:
#   BASE_TAG        base image tag (default 1.100, the newest 1.100.x); pin a release such as
#                   1.100.0-r0 for reproducible builds
#   BASE_REGISTRY   where the base images live
#   BIN             the binary to build, if your crate has more than one (default: its only binary)
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# Your source needs Cargo.toml and Cargo.lock (the build is --locked) at its root. The run image has
# no OpenSSL: use rustls for TLS (e.g. reqwest's rustls feature). The binary is /app/app, owned by
# root, and it is the entrypoint: pass its arguments as the command (docker run IMAGE --port 8080,
# compose `command:`, Kubernetes `args:`).

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=1.100

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# The release binary (exactly one, or BIN), then the WRITABLE_DIRS staged in /tmp/dirs (the
# runtime has no shell to create them).
FROM ${BASE_REGISTRY}/rust:${BASE_TAG}-build AS build
WORKDIR /app
COPY --from=source --chown=65532:65532 . ./
ARG BIN=""
RUN cargo install --locked --path . --root /tmp/out ${BIN:+--bin "$BIN"} \
  && set -- /tmp/out/bin/* \
  && if [ "$#" -ne 1 ]; then echo "your crate builds $# binaries ($*): set BIN to the one to run" >&2; exit 1; fi \
  && mv "$1" /tmp/out/app
ARG WRITABLE_DIRS=""
RUN mkdir /tmp/dirs \
  && for dir in ${WRITABLE_DIRS}; do \
       case "$dir" in \
         /*/* | /) echo "WRITABLE_DIRS: $dir must be an absolute top-level directory, like /data" >&2; exit 1 ;; \
         /*) mkdir "/tmp/dirs$dir" ;; \
         *) echo "WRITABLE_DIRS: $dir must be absolute, like /data" >&2; exit 1 ;; \
       esac; \
     done

# Runtime: the binary alone, owned by root so the app cannot change it.
FROM ${BASE_REGISTRY}/rust:${BASE_TAG}
COPY --from=build --chown=0:0 /tmp/out/app /app/app
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
ENTRYPOINT ["/app/app"]
