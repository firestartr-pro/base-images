# Dockerfile template: a Node.js app on the hardened node base images.
# Dependencies are installed and the app built with the build variant (shell + npm); the app runs
# on the distroless run variant of the same tag (no shell, no npm, nonroot). Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code; it ends up in /app):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/node
#
# Build args:
#   BASE_TAG        base image tag (default 26, the newest 26.x); pin a release such as
#                   26.13.1-r4 for reproducible builds
#   BASE_REGISTRY   where the base images live
#   BUILD_SCRIPT    package.json script run after `npm ci` (default build; skipped if the script
#                   doesn't exist, or if set to "")
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# Your source needs package.json and package-lock.json; an .npmrc is used if there is one.
# Dev dependencies are pruned after the build.
# The entrypoint is `node` and the default command `.`, which runs package.json "main"; pass another
# file to override it (docker run IMAGE server.js, compose `command:`, Kubernetes `args:`).

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=26

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# Dependencies, build, drop the dev dependencies, then the WRITABLE_DIRS staged in /tmp/dirs (the
# runtime has no shell to create them).
FROM ${BASE_REGISTRY}/node:${BASE_TAG}-build AS build
WORKDIR /app
# .npmrc is optional: the wildcard lets the build go on without one.
COPY --from=source --chown=65532:65532 package.json package-lock.json .npmrc* ./
RUN npm ci --no-audit --no-fund
COPY --from=source --chown=65532:65532 . ./
ARG BUILD_SCRIPT=build
RUN if [ -n "${BUILD_SCRIPT}" ]; then npm run --if-present "${BUILD_SCRIPT}"; fi \
  && npm prune --omit=dev --no-audit --no-fund
ARG WRITABLE_DIRS=""
RUN mkdir /tmp/dirs \
  && for dir in ${WRITABLE_DIRS}; do \
       case "$dir" in \
         /*/* | /) echo "WRITABLE_DIRS: $dir must be an absolute top-level directory, like /data" >&2; exit 1 ;; \
         /*) mkdir "/tmp/dirs$dir" ;; \
         *) echo "WRITABLE_DIRS: $dir must be absolute, like /data" >&2; exit 1 ;; \
       esac; \
     done

# Runtime: the built app with its production dependencies, owned by root so the app cannot change them.
FROM ${BASE_REGISTRY}/node:${BASE_TAG}
COPY --from=build --chown=0:0 /app /app
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
CMD ["."]
