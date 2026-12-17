# php 8.5.13

Distroless **PHP 8.5** with **php-fpm** and the common extensions, for production services, plus
a **build** variant of the same release with Composer, both built from pinned
[Wolfi](https://github.com/wolfi-dev) packages.

```
ghcr.io/firestartr-pro/base-images/php:8.5.13-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/php:8.5.13-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/php:8.5                 # floating: newest 8.5.x revision (also 8.5-run, 8.5-build)
ghcr.io/firestartr-pro/base-images/php:8                   # floating: newest PHP 8 release (also 8-run, 8-build)
```

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | PHP and php-fpm (FastCGI on port 9000): no shell, no Composer; command `php-fpm` |
| **build** | `-build` | the same PHP and extensions plus Composer, git and a shell (busybox); `CMD ["/bin/sh"]`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | PHP 8.5.13 (`/usr/bin/php`, `/usr/bin/php-fpm`), CA bundle, tzdata |
| Extensions | bcmath, ctype, curl, dom, fileinfo, iconv, intl, mbstring, mysqlnd, openssl, pcntl, PDO (mysql, pgsql, sqlite), posix, simplexml, sodium, xml, xmlreader, xmlwriter, zip; built in: OPcache, session, sqlite3, tokenizer, json, pcre, zlib |
| Shell / package manager | **none** (no `sh`, busybox, `apk` or `composer`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Command | `["/usr/bin/php-fpm"]`, no entrypoint: `php artisan ...` replaces it |
| Settings | Wolfi's production `php.ini`, plus [`php.ini`](php.ini) (`expose_php` off, temporary files in `/tmp`) as `conf.d/90-base-image.ini` |
| php-fpm | foreground, port 9000, logs to stderr, environment passed to PHP (`clear_env = no`) |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 99 Wolfi packages (105 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`php` template](../../../templates/php/Dockerfile)
does it for you, including the nginx in front ([templates README](../../../templates/README.md)).
To write your own:

```dockerfile
ARG BASE_TAG=8.5.13-r<N>

# Build stage: Composer, git and a shell.
FROM ghcr.io/firestartr-pro/base-images/php:${BASE_TAG}-build AS build
COPY --chown=65532:65532 composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist
COPY --chown=65532:65532 . .
RUN composer install --no-dev --optimize-autoloader --prefer-dist

# Runtime stage: php-fpm, no shell, no Composer.
FROM ghcr.io/firestartr-pro/base-images/php:${BASE_TAG}
COPY --from=build /app /app
```

- **php-fpm speaks FastCGI**, not HTTP: put a web server in front. The `nginx` base image has the
  FastCGI parameters, and the template's `web` target builds it with your `public/` folder.
- **Extensions are fixed:** the run variant can't install more (no package manager). If your app
  needs one that isn't listed, open a PR adding it to `x-wolfi.packages` in
  [`compose.yaml`](compose.yaml).
- **Your settings:** add an `.ini` file to `/etc/php/conf.d/` (e.g. `95-app.ini`) in your
  Dockerfile.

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
  - { name: tmp, mountPath: /tmp }      # sessions, uploads and temporary files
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
scripts/build images/php/8.5.13          # native platform, loaded into Docker
scripts/test  images/php/8.5.13          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/php/8.5.13 --variant build
scripts/lint  images/php/8.5.13          # hadolint + shellcheck
scripts/wolfi-lock images/php/8.5.13     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant. The smoke test (`smoke/`) is a PHP script that starts php-fpm with the image's
configuration and sends it FastCGI requests, under `--read-only --cap-drop ALL`.
