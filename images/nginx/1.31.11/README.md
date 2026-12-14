# nginx 1.31.11

Distroless, non-root **nginx 1.31** (mainline) for static sites and as the web server in front of
php-fpm, built from pinned [Wolfi](https://github.com/wolfi-dev) packages. One variant: there's
nothing to compile for a static site, so build it with another image's build variant
(`node:<tag>-build`) and copy it in.

```
ghcr.io/firestartr-pro/base-images/nginx:1.31.11-r<N>   # immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/nginx:1.31          # floating: newest 1.31.x revision (also 1.31-run)
ghcr.io/firestartr-pro/base-images/nginx:1             # floating: newest nginx 1 release (also 1-run)
```

| | |
|---|---|
| Runtime | nginx 1.31.11 (`/usr/bin/nginx`), OpenSSL, CA bundle, tzdata |
| Shell / package manager | **none** (no `sh`, busybox or `apk`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/usr/share/nginx/html` (the default site, owned by root) |
| Entrypoint | `["/usr/bin/nginx", "-e", "stderr"]`: arguments go after it (`-t` tests the configuration) |
| Port | `8080` (unprivileged: the image has no capabilities) |
| Configuration | [`nginx.conf`](nginx.conf): foreground, pid and temporary files in `/tmp`, access log to stdout, errors to stderr, gzip, no version in headers; sites in `/etc/nginx/conf.d/*.conf` |
| Default site | [`default.conf`](default.conf): `/usr/share/nginx/html` on 8080, plus `/healthz` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 23 Wolfi packages, every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

**Why mainline:** Wolfi's `nginx-stable` package is behind upstream (stuck at 1.30.2 with six HIGH
CVEs fixed in later 1.30.x releases), while `nginx-mainline` follows upstream. nginx.org recommends
mainline for production too.

## Using it in a service

For a single-page app you don't need to write this Dockerfile: the
[`spa` template](../../../templates/spa/Dockerfile) builds the site with `node` and serves it here,
with client-side routing and cache headers ([templates README](../../../templates/README.md)). To
write your own:

```dockerfile
ARG BASE_TAG=26.13.1-r<N>
ARG SERVER_TAG=1.31.11-r<N>

# Build stage: any build image; here, a Vite site with node.
FROM ghcr.io/firestartr-pro/base-images/node:${BASE_TAG}-build AS build
COPY --chown=65532:65532 package.json package-lock.json ./
RUN npm ci
COPY --chown=65532:65532 . .
RUN npm run build

# Runtime stage: the site and your server configuration, owned by root.
FROM ghcr.io/firestartr-pro/base-images/nginx:${SERVER_TAG}
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY nginx/site.conf /etc/nginx/conf.d/default.conf
```

- **Your configuration** goes in `/etc/nginx/conf.d/` (replace `default.conf`), from your
  Dockerfile or a ConfigMap mounted over it. Listen on a port above 1024, and keep anything nginx
  writes under `/tmp`.
- **No environment variables in the configuration:** nginx can't read them, and the image has no
  shell to template the file at start. Use fixed names (a Kubernetes service name for an
  upstream), or one configuration per environment in a ConfigMap.
- **In front of php-fpm:** `fastcgi_pass 127.0.0.1:9000;` (same pod) with `include
  fastcgi_params;`. The [`php` template](../../../templates/php/Dockerfile) `web` target does this.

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
  - { name: tmp, mountPath: /tmp }      # pid file and temporary files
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
scripts/build images/nginx/1.31.11          # native platform, loaded into Docker
scripts/test  images/nginx/1.31.11          # run variant: structure, pins, dockle, trivy, smoke
scripts/lint  images/nginx/1.31.11          # hadolint + shellcheck
scripts/wolfi-lock images/nginx/1.31.11     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` holds the structure tests (including `nginx -t` as nonroot). The
smoke test (`smoke/`) serves a small site with the image's own configuration under
`--read-only --cap-drop ALL` and requests it (`x-smoke` in [`compose.yaml`](compose.yaml)).
