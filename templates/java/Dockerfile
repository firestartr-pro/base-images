# Dockerfile template: a Java app (a runnable jar) on the hardened java base images.
# Built with the build variant (JDK, Maven, shell); the jar runs on the distroless JRE of the run
# variant of the same tag (no compiler, no shell, nonroot). Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/java
#
# Build args:
#   BASE_TAG        base image tag (default 25, the newest Java 25); pin a release such as
#                   25.0.5.1-r0 for reproducible builds
#   BASE_REGISTRY   where the base images live
#   BUILD_COMMAND   how to build the jar (default: ./mvnw or mvn `package` if there's a pom.xml,
#                   else ./gradlew `assemble`; tests are skipped, run them in CI)
#   JAR             the jar to run, relative to the root of your source (default: the only runnable
#                   jar in target/ or build/libs/)
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# Your source needs pom.xml (Maven) or gradlew (Gradle wrapper) at its root, building a runnable
# (fat) jar, e.g. Spring Boot or Quarkus uber-jar. The jar is /app/app.jar, owned by root. The
# entrypoint is `java` and the command `-XX:MaxRAMPercentage=75 -jar /app/app.jar`; pass your own
# JVM flags as the command to change it. Mount a tmpfs/emptyDir on /tmp (the JVM and most servers
# write there).

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=25

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# The jar, then the WRITABLE_DIRS staged in /tmp/dirs (the runtime has no shell to create them).
FROM ${BASE_REGISTRY}/java:${BASE_TAG}-build AS build
WORKDIR /app
COPY --from=source --chown=65532:65532 . ./
ARG BUILD_COMMAND=""
ARG JAR=""
# The jars found are split into words on purpose (jar names have no spaces).
# hadolint ignore=SC2046,SC2086
RUN if [ -n "${BUILD_COMMAND}" ]; then sh -c "${BUILD_COMMAND}"; \
    elif [ -f pom.xml ] && [ -f mvnw ]; then sh ./mvnw --batch-mode --no-transfer-progress -DskipTests package; \
    elif [ -f pom.xml ]; then mvn --batch-mode --no-transfer-progress -DskipTests package; \
    elif [ -f gradlew ]; then sh ./gradlew --no-daemon assemble; \
    else echo "no pom.xml or gradlew in your source: set BUILD_COMMAND" >&2; exit 1; fi \
  && if [ -n "${JAR}" ]; then set -- ${JAR}; \
     else set -- $(find target build/libs -maxdepth 1 -name '*.jar' ! -name '*-plain.jar' ! -name '*-sources.jar' \
                    ! -name '*-javadoc.jar' ! -name '*-tests.jar' ! -name 'original-*.jar' 2>/dev/null); fi \
  && if [ "$#" -ne 1 ]; then echo "found $# jars to run (${*:-none}): set JAR to the one to run" >&2; exit 1; fi \
  && cp "$1" /tmp/app.jar
ARG WRITABLE_DIRS=""
RUN mkdir /tmp/dirs \
  && for dir in ${WRITABLE_DIRS}; do \
       case "$dir" in \
         /*/* | /) echo "WRITABLE_DIRS: $dir must be an absolute top-level directory, like /data" >&2; exit 1 ;; \
         /*) mkdir "/tmp/dirs$dir" ;; \
         *) echo "WRITABLE_DIRS: $dir must be absolute, like /data" >&2; exit 1 ;; \
       esac; \
     done

# Runtime: the jar, owned by root so the app cannot change it.
FROM ${BASE_REGISTRY}/java:${BASE_TAG}
COPY --from=build --chown=0:0 /tmp/app.jar /app/app.jar
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
CMD ["-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
