# Smoke app (scripts/test): compiled on the build variant, run on the run variant under test.
# The images come from scripts/test (local, snapshot or release candidate tags), as build args.
# hadolint global ignore=DL3006,DL3026
ARG BUILD_IMAGE
ARG RUN_IMAGE

FROM ${BUILD_IMAGE} AS build
WORKDIR /app
COPY --chown=65532:65532 main.rs ./
RUN rustc --edition 2024 -O -o /tmp/smoke main.rs

FROM ${RUN_IMAGE}
COPY --from=build /tmp/smoke /app/smoke
ENTRYPOINT ["/app/smoke"]
