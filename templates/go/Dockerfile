# Dockerfile template: a Go app on the hardened go base images.
# Compiled with the build variant (Go toolchain, shell, git) into a static binary (CGO_ENABLED=0),
# which runs alone on the distroless run variant of the same tag (no Go, no libc, no shell, nonroot).
# Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/go
#
# Build args:
#   BASE_TAG        base image tag (default 1.27, the newest 1.27.x); pin a release such as
#                   1.27.4-r0 for reproducible builds
#   BASE_REGISTRY   where the base images live
#   PACKAGE         the main package to build, relative to the root of your source (default ".",
#                   e.g. "./cmd/server")
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# Your source needs go.mod (and go.sum once it has dependencies). The binary is /app/app, owned by
# root, and it is the entrypoint: pass its arguments as the command (docker run IMAGE --port 8080,
# compose `command:`, Kubernetes `args:`).

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=1.27

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# Modules first (cached until go.mod/go.sum change), then the binary, then the WRITABLE_DIRS staged
# in /tmp/dirs (the runtime has no shell to create them).
FROM ${BASE_REGISTRY}/go:${BASE_TAG}-build AS build
WORKDIR /app
COPY --from=source --chown=65532:65532 go.mod go.su[m] ./
RUN go mod download
COPY --from=source --chown=65532:65532 . ./
ARG PACKAGE=.
RUN go build -trimpath -ldflags="-s -w" -o /tmp/out/app "${PACKAGE}"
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
FROM ${BASE_REGISTRY}/go:${BASE_TAG}
COPY --from=build --chown=0:0 /tmp/out/app /app/app
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
ENTRYPOINT ["/app/app"]
