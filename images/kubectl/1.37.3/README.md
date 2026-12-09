# kubectl 1.37.3

**kubectl 1.37** for Kubernetes jobs (Helm hooks, CronJobs, CI steps), built from pinned
[Wolfi](https://github.com/wolfi-dev) packages, with the tools job scripts use. One variant: the
image already has the shell and tools a job needs.

```
ghcr.io/firestartr-pro/base-images/kubectl:1.37.3-r<N>   # immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/kubectl:1.37          # floating: newest 1.37.x revision (also 1.37-run)
ghcr.io/firestartr-pro/base-images/kubectl:1             # floating: newest kubectl 1 release (also 1-run)
```

| | |
|---|---|
| Runtime | kubectl 1.37.3 (`/usr/bin/kubectl`), kustomize built in |
| Tools | `bash`, `curl`, `git`, `jq`, `yq`, `ps`, busybox (`sed`, `awk`, `grep`, `base64`, ...) |
| Package manager | **none** (no `apk`) |
| User | `65532:65532` (`nonroot`), home `/home/nonroot` |
| Entrypoint / command | `["/usr/bin/kubectl"]` / `["--help"]`: `docker run IMAGE get pods` runs `kubectl get pods` |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | every Wolfi package pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

Unlike the language images it has a **shell**, on purpose: a job is usually a script around
kubectl. It has no package manager, runs as non-root and works with a read-only root filesystem.

## Using it in a job

In Kubernetes, kubectl uses the pod's ServiceAccount; give it a Role with what the script needs.

```yaml
containers:
  - name: wait-for-db
    image: ghcr.io/firestartr-pro/base-images/kubectl:1.37.3-r<N>
    command: ["/bin/bash", "-ec"]
    args:
      - |
        kubectl rollout status statefulset/db --timeout=5m
        kubectl get pods -l app=db -o json | jq -r '.items[].metadata.name'
```

Outside a cluster, mount a kubeconfig and point `KUBECONFIG` at it.

## Running it hardened

The image works with a **read-only root filesystem**, no capabilities and no privilege escalation.
kubectl writes its discovery cache under `$HOME/.kube/cache`; on a read-only root filesystem it
skips the cache (a warning, not an error), or mount an `emptyDir` at `/home/nonroot`:

```yaml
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
  - { name: home, mountPath: /home/nonroot }
  - { name: tmp, mountPath: /tmp }
```

## Build and test locally

The same scripts run in CI:

```bash
scripts/build images/kubectl/1.37.3          # native platform, loaded into Docker
scripts/test  images/kubectl/1.37.3          # structure, pins, dockle, trivy, smoke
scripts/lint  images/kubectl/1.37.3          # hadolint + shellcheck
scripts/wolfi-lock images/kubectl/1.37.3     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` checks the user, entrypoint, tools and the absence of a package
manager. The smoke test (`smoke/`) is a bash script run like a job, read-only and without
capabilities: it writes a kubeconfig to `/tmp`, renders a kustomization and reads it with `yq` and
`jq`, and checks that an unreachable server fails cleanly.
