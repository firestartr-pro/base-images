# Smoke app (scripts/test): compiled with the build variant's JDK, run on the run variant under test.
# The images come from scripts/test (local, snapshot or release candidate tags), as build args.
# hadolint global ignore=DL3006,DL3026
ARG BUILD_IMAGE
ARG RUN_IMAGE

FROM ${BUILD_IMAGE} AS build
WORKDIR /app
COPY --chown=65532:65532 Smoke.java ./
RUN javac --release 25 -d /tmp/classes Smoke.java

FROM ${RUN_IMAGE}
COPY --from=build /tmp/classes /app/
CMD ["-cp", "/app", "Smoke"]
