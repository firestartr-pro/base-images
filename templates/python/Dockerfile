# Dockerfile template: a Python app on the hardened python base images.
# Dependencies go into a virtualenv built with the build variant (shell + pip); the app runs on the
# distroless run variant of the same tag (no shell, no pip, nonroot). Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code; it ends up in /app):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/python
#
# Build args:
#   BASE_TAG        base image tag (default 3.15, the newest 3.15.x); pin a release such as
#                   3.15.2-r4 for reproducible builds
#   BASE_REGISTRY   where the base images live
#   REQUIREMENTS    pip requirements file, relative to the root of your source
#                   (default requirements.txt)
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# The image has no CMD: pass your command when you run it (docker run IMAGE -m myapp,
# compose `command:`, Kubernetes `args:`). The entrypoint is the virtualenv's python3.

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=3.15

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# Dependencies into /app/.venv, then the WRITABLE_DIRS staged in /tmp/dirs (the runtime has no shell
# to create them).
FROM ${BASE_REGISTRY}/python:${BASE_TAG}-build AS build
WORKDIR /app
ARG REQUIREMENTS=requirements.txt
COPY --from=source ${REQUIREMENTS} ./${REQUIREMENTS}
RUN python3 -m venv /app/.venv \
  && /app/.venv/bin/pip install --no-cache-dir -r "${REQUIREMENTS}"
ARG WRITABLE_DIRS=""
RUN mkdir /tmp/dirs \
  && for dir in ${WRITABLE_DIRS}; do \
       case "$dir" in \
         /*/* | /) echo "WRITABLE_DIRS: $dir must be an absolute top-level directory, like /data" >&2; exit 1 ;; \
         /*) mkdir "/tmp/dirs$dir" ;; \
         *) echo "WRITABLE_DIRS: $dir must be absolute, like /data" >&2; exit 1 ;; \
       esac; \
     done

# Runtime: your source and the virtualenv, owned by root so the app cannot change them.
FROM ${BASE_REGISTRY}/python:${BASE_TAG}
COPY --from=source . /app/
COPY --from=build --chown=0:0 /app/.venv /app/.venv
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
ENV PATH=/app/.venv/bin:/usr/local/bin:/usr/bin:/bin \
    VIRTUAL_ENV=/app/.venv
ENTRYPOINT ["/app/.venv/bin/python3"]
