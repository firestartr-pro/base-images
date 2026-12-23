# node 26.15.1

Distroless **Node.js 26 (LTS)** runtime for production services, built from pinned
[Wolfi](https://github.com/wolfi-dev) packages, plus a **build** variant of the same release for
the build stage of your Dockerfile.

```
ghcr.io/firestartr-pro/base-images/node:26.15.1-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/node:26.15.1-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/node:26.13                # floating: newest 26.13.x revision (also 26.13-run, 26.13-build)
ghcr.io/firestartr-pro/base-images/node:26                   # floating: newest Node 26 release (also 26-run, 26-build)
```

| Variant | Tag suffix | What it is |
|---|---|---|
| **run** | none, or `-run` | the runtime below: no shell, no npm, entrypoint `node` |
| **build** | `-build` | the same pinned Node plus a shell (busybox), npm, node-gyp, yarn 1 (classic) and git; no entrypoint, `CMD ["/bin/sh"]`, no `NODE_ENV`; still nonroot, still no `apk` |

The build variant also carries debugging tools (`curl`, `drill` for DNS, `nc`, `jq`), so it
can be attached to a running pod as an ephemeral debug container:
see [Debugging in production](../../../docs/prod-debugging.md).

| | |
|---|---|
| Runtime | Node.js 26.15.1 (`/usr/bin/node`), OpenSSL, full ICU, tzdata |
| Shell / package manager | **none** (no `sh`, busybox, `apk`, `npm`, `npx`, `yarn` or `corepack`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | `["/usr/bin/node"]` |
| Env | `NODE_ENV=production`, `LANG=C.UTF-8`, `SSL_CERT_FILE` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 21 Wolfi packages (26 in the build variant), every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`node` template](../../../templates/node/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

Build with the **build** variant and run on the **run** variant of the **same tag**: the Node
that installs your dependencies (and compiles native addons) is exactly the Node that runs them.
Both run as `nonroot` (uid 65532) in `/app`.

```dockerfile
ARG BASE_TAG=26.15.1-r<N>

# Build stage: npm and a shell are available here.
FROM ghcr.io/firestartr-pro/base-images/node:${BASE_TAG}-build AS build
COPY --chown=65532:65532 package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY --chown=65532:65532 . .
RUN npm run build && npm prune --omit=dev

# Runtime stage: no shell, no npm. The entrypoint is `node`, so CMD is the script to run.
FROM ghcr.io/firestartr-pro/base-images/node:${BASE_TAG}
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
CMD ["dist/server.js"]
```

- `COPY --chown=65532:65532` in the build stage: `/app` belongs to `nonroot`, and files copied
  in are owned by root unless you say otherwise.
- The runtime sets `NODE_ENV=production`; the build variant doesn't, so `npm ci` installs your
  devDependencies (TypeScript, Vite, ...). Prune them before copying `node_modules`.
- A project with a `yarn.lock` (yarn 1, classic) uses yarn instead: copy `yarn.lock` in place of
  `package-lock.json` and run `yarn install --frozen-lockfile`, then `yarn build`. Newer yarn
  versions (berry) aren't included.
- Dependencies from git URLs: npm needs `allow-git=root` in an `.npmrc` copied before `npm ci`, and
  there is no `ssh`, only HTTPS. See [Git in builds](../../../docs/git-dependencies.md), which also
  covers copying git into the run image.
- Native addons are built for glibc (Wolfi is glibc-based, not musl).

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
  - { name: tmp, mountPath: /tmp }      # only where the app writes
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
scripts/build images/node/26.15.1          # native platform, loaded into Docker
scripts/test  images/node/26.15.1          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/node/26.15.1 --variant build
scripts/lint  images/node/26.15.1          # hadolint + shellcheck
scripts/wolfi-lock images/node/26.15.1     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant; `smoke-test.mjs` is the smoke test of the run variant, run under
`--read-only --cap-drop ALL`.
