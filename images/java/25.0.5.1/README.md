# java 25.0.5.1

Distroless **OpenJDK 25 (LTS) JRE** for production services, plus a **build** variant with the
**JDK** of the same build and Maven, both built from pinned [Wolfi](https://github.com/wolfi-dev)
packages.

```
ghcr.io/firestartr-pro/base-images/java:25.0.5.1-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/java:25.0.5.1-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/java:25.0                  # floating: newest 25.0.x revision (also 25.0-run, 25.0-build)
ghcr.io/firestartr-pro/base-images/java:25                    # floating: newest Java 25 release (also 25-run, 25-build)
```

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | the JRE below: no shell, no compiler, entrypoint `java` |
| **build** | `-build` | the full JDK (javac, jar, jlink, ...) of the same build, Maven 3.9 and a shell (busybox); `CMD ["/bin/sh"]`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | OpenJDK 25.0.5.1 JRE (`/usr/bin/java`), the Java trust store, tzdata |
| Shell / package manager | **none** (no `sh`, busybox, `apk`, `javac` or `jshell`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | `["/usr/bin/java"]` |
| Env | `JAVA_HOME=/usr/lib/jvm/default-jvm`, `LANG=C.UTF-8`, `SSL_CERT_FILE` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 41 Wolfi packages (46 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |
| Licence | OpenJDK: GPL-2.0 with the Classpath exception |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`java` template](../../../templates/java/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

```dockerfile
ARG BASE_TAG=25.0.5.1-r<N>

# Build stage: the JDK, Maven and a shell. The Maven repository is /home/nonroot/.m2.
FROM ghcr.io/firestartr-pro/base-images/java:${BASE_TAG}-build AS build
COPY --chown=65532:65532 . .
RUN mvn --batch-mode --no-transfer-progress -DskipTests package

# Runtime stage: the JRE; the entrypoint is `java`, so CMD is its arguments.
FROM ghcr.io/firestartr-pro/base-images/java:${BASE_TAG}
COPY --from=build /app/target/myapp.jar /app/app.jar
CMD ["-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
```

- **Gradle:** use your project's wrapper (`./gradlew assemble`); it brings the Gradle version you
  pin. The JDK tools are on `PATH` through `$JAVA_HOME/bin`.
- **Memory:** the JVM sizes itself from the container's limits. Set `-XX:MaxRAMPercentage` (as
  above) rather than a fixed `-Xmx`.
- **Writes:** the JVM and most servers (Tomcat, Netty) write to `/tmp`; mount a volume there.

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
  - { name: tmp, mountPath: /tmp }      # the JVM and most servers write here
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
scripts/build images/java/25.0.5.1          # native platform, loaded into Docker
scripts/test  images/java/25.0.5.1          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/java/25.0.5.1 --variant build
scripts/lint  images/java/25.0.5.1          # hadolint + shellcheck
scripts/wolfi-lock images/java/25.0.5.1     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant. The JRE has no compiler, so the smoke test (`smoke/`) is a small Java app compiled
with the build variant's JDK and run on the run variant under `--read-only --cap-drop ALL`.
