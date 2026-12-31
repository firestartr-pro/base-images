# node 24.24.0

Distroless **Node.js 24 (LTS)** runtime for production services: the official Node.js build on
pinned [Wolfi](https://github.com/wolfi-dev) packages, plus a **build** variant of the same release
for the build stage of your Dockerfile. Node.js 24 is supported until 2028-04-30; for new services
prefer the newest LTS line in the [images table](../../../README.md#images).

```
ghcr.io/firestartr-pro/base-images/node:24.24.0-r<N>         # run variant, immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/node:24.24.0-r<N>-build   # build variant of the same release
ghcr.io/firestartr-pro/base-images/node:24.24                # floating: newest 24.24.x revision (also 24.24-run, 24.24-build)
ghcr.io/firestartr-pro/base-images/node:24                   # floating: newest Node 24 release (also 24-run, 24-build)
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
| Runtime | Node.js 24.24.0 (`/usr/bin/node`), with its own OpenSSL and full ICU, plus tzdata |
| Shell / package manager | **none** (no `sh`, busybox, `apk`, `npm`, `npx`, `yarn` or `corepack`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Workdir | `/app` (owned by `nonroot`) |
| Entrypoint | `["/usr/bin/node"]` |
| Env | `NODE_ENV=production`, `LANG=C.UTF-8`, `SSL_CERT_FILE`, `NODE_USE_SYSTEM_CA=1` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | 8 Wolfi packages (58 in the build variant) and the Node.js download, every one pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Where Node.js comes from

In the node 26 image Node.js is a Wolfi package. Here it's the official build from
[nodejs.org](https://nodejs.org/dist/), because Wolfi's free repository only maintains the newest
Node.js line and stopped updating `nodejs-24` in November 2026. What that changes:

- **Pinned by SHA256**, per platform, in the Dockerfile. `scripts/upstream-lock` takes the checksums
  from the list signed by the Node.js release keys, and the build fails if a download doesn't match.
- **OpenSSL, ICU, zlib and the like are inside the `node` binary**, so their fixes arrive with
  Node.js releases and not as Wolfi packages.
- **Trivy doesn't see Node.js**: it isn't in the apk database. The checks compare the version with the
  security releases of nodejs.org instead: a warning in the PR, and an issue from the nightly scan.
  The SBOM of each release does list it.
- **npm's own dependencies show up in Trivy** in the build variant (`tar`, for example), because npm
  comes with this build too. Their fixes arrive with Node.js releases. The run variant has no npm.
- **CA certificates:** the official build trusts only the CAs it bundles. `NODE_USE_SYSTEM_CA=1` adds
  those in `SSL_CERT_FILE`, so you can mount your own bundle there, as in the other images.

## Using it in a service

For most apps you don't need to write this Dockerfile: the [`node` template](../../../templates/node/Dockerfile)
does it for you, copied into your repository or built straight from this one
([templates README](../../../templates/README.md)). To write your own:

Build with the **build** variant and run on the **run** variant of the **same tag**: the Node
that installs your dependencies (and compiles native addons) is exactly the Node that runs them.
Both run as `nonroot` (uid 65532) in `/app`.

```dockerfile
ARG BASE_TAG=24.24.0-r<N>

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
- npm is the one Node.js 24 ships (11.x). If your project needs an exact version, install it in your
  build stage in a directory `nonroot` can write to:
  ```dockerfile
  ENV NPM_CONFIG_PREFIX=/home/nonroot/.npm-global
  ENV PATH=/home/nonroot/.npm-global/bin:$PATH
  RUN npm install -g npm@12.2.1
  ```
- Dependencies from git URLs: there is no `ssh`, only HTTPS, and npm 12, if you install it, needs
  `allow-git=root` in an `.npmrc` copied before `npm ci`. See [Git in builds](../../../docs/git-dependencies.md), which also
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
scripts/build images/node/24.24.0          # native platform, loaded into Docker
scripts/test  images/node/24.24.0          # run variant: structure, pins, dockle, trivy, smoke
scripts/test  images/node/24.24.0 --variant build
scripts/lint  images/node/24.24.0          # hadolint + shellcheck
scripts/wolfi-lock images/node/24.24.0     # re-resolve the Wolfi pins
scripts/upstream-lock images/node/24.24.0  # re-pin the Node.js download (needs gpgv)
```

`container-structure-test.yaml` and `container-structure-test.build.yaml` hold the structure tests
of each variant; `smoke-test.mjs` is the smoke test of the run variant, run under
`--read-only --cap-drop ALL`.
