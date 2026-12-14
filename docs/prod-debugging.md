# Debugging in production

The run images have no shell, no package manager and no tools: there is nothing to `kubectl exec`
into. To look inside a running pod, attach the **build variant of the same release** as an
**ephemeral container**. It shares the app's processes, files and network for as long as you
need it, needs no capabilities, and leaves the deployed image untouched.

Contents:
- [Quick start](#quick-start)
- [What you can look at](#what-you-can-look-at)
- [The uid must match](#the-uid-must-match)
- [Live debugging by runtime](#live-debugging-by-runtime)
- [What doesn't work, and why](#what-doesnt-work-and-why)
- [Locally, with Docker](#locally-with-docker)
- [Why not a debug sidecar](#why-not-a-debug-sidecar)
- [How this was tested](#how-this-was-tested)

## Quick start

```bash
kubectl debug pod/<pod> -n <namespace> -it -c debug \
  --image=ghcr.io/firestartr-pro/base-images/<image>:<version>-r<N>-build \
  --target=<container> --profile=restricted -- sh
```

- **Image:** the `-build` tag of the release the pod runs. If the pod runs `python:3.15.3-r1`,
  debug with `python:3.15.3-r1-build`: the same runtime, plus a shell, the package manager and the
  debugging tools below. For `nginx`, which has no build variant, any build image works: what
  matters is the uid (see [below](#the-uid-must-match)).
- **`--target`:** joins the container's process namespace, so the app's main process is PID 1.
- **`--profile=restricted`:** the debug container gets no capabilities, `runAsNonRoot` and the
  `RuntimeDefault` seccomp profile. That is what a namespace enforcing the Pod Security
  `restricted` level admits.
- **Leaving:** exit the shell. The ephemeral container stops but stays listed in the pod's spec
  until the pod is replaced, because ephemeral containers can't be removed.
- **Permissions:** you need `patch` on `pods/ephemeralcontainers` in the namespace (plus `get` on
  `pods` and `create` on `pods/attach` for `-it`). Grant it to whoever debugs production, and
  only to them.

The build variant brings busybox (`sh`, `ps`, `top`, `pgrep`, `kill`, `netstat`, `lsof`, `ping`,
`vi`, `less`, `find`, `tar`, ...), the language runtime and its package manager, and these tools:

| Tool | For |
|---|---|
| `curl` | HTTP to the app or to other services |
| `drill` | DNS queries, like `dig` |
| `nc` | TCP reachability (`nc -zv host port`) |
| `jq` | reading JSON responses |

## What you can look at

With `--target`, the app's main process is PID 1 in the debug container:

| What | How |
|---|---|
| The app's processes | `ps`, `top` |
| Its filesystem, including `emptyDir` and tmpfs mounts | `ls /proc/1/root/...` (its root filesystem as the app sees it) |
| Its environment | `tr '\0' '\n' < /proc/1/environ` (it includes any secret passed as an environment variable: handle it as such) |
| Its open files and listening sockets | `ls -l /proc/1/fd`, `netstat -lnt`, `lsof` |
| HTTP from inside the pod | `curl -v http://127.0.0.1:<port>/<path>` |
| DNS as the pod resolves it | `drill <service>.<namespace>.svc.cluster.local` |
| Whether a dependency is reachable | `nc -zv <host> <port>` |
| Routes | `cat /proc/net/route` (there is no `ip`) |
| Signals | `kill -<SIGNAL> 1` |

## The uid must match

Reading another container's files and environment through `/proc/1/...` requires running as the
same uid. Every image runs as `65532`, so it works out of the box with two exceptions:

- **The pod sets `runAsUser` at pod level** (`spec.securityContext.runAsUser`): the ephemeral
  container inherits it, and it works. The RabbitMQ Cluster Operator, for example, runs RabbitMQ
  as 999 this way.
- **Only the container sets `runAsUser`** (`containers[].securityContext.runAsUser`): the debug
  container runs as 65532, and `/proc/1/root` and `/proc/1/environ` give `Permission denied`.
  Pass the same uid in a custom profile:

  ```bash
  echo '{"securityContext":{"runAsUser":999,"runAsGroup":999}}' > debug-uid.json
  kubectl debug pod/<pod> -it -c debug --image=<image>-build --target=<container> \
    --profile=restricted --custom=debug-uid.json -- sh
  ```

## Live debugging by runtime

### Node.js

`kill -USR1 1` makes Node open its inspector on `127.0.0.1:9229` inside the pod. It's a signal,
so no ptrace permission is needed. From your machine:

```bash
kubectl port-forward pod/<pod> -n <namespace> 9229
# then chrome://inspect in Chrome, or: node inspect 127.0.0.1:9229
```

The inspector stays open until the process restarts, and anyone who can reach it can run code in
the process: restart the pod when you're done.

### Python

- **Thread dumps, without ptrace:** have the app register `faulthandler` for a signal at start-up:

  ```python
  import faulthandler, signal
  faulthandler.register(signal.SIGUSR1)
  ```

  Then `kill -USR1 1` from the debug container prints every thread's stack to stderr, which ends
  up in the container's logs. The process keeps running.
- **`python -m pdb -p <pid>`** (Python 3.14+) attaches a debugger to the running process. It needs
  ptrace permission, which most Kubernetes nodes don't give a non-root container: see the next
  section. Where it is allowed, run `TMPDIR=/proc/1/root/tmp python3 -m pdb -p 1`. pdb writes a
  script for the target to execute, and the target only sees its own filesystem.

### Other runtimes

The tools above (processes, files, sockets, HTTP, DNS) work the same for every image. Runtime-
specific live debugging for Go, Java, PHP and Rust isn't covered here. One generic approach: if
the service exposes a diagnostics endpoint on localhost (Go's `net/http/pprof`, for example), the
debug container can `curl` it.

## What doesn't work, and why

- **`strace`, `gdb`, `py-spy` and `pdb -p`** need ptrace permission over the app's process.
  Ubuntu, AKS's default node image, sets `kernel.yama.ptrace_scope=1`: a process may only trace
  its own descendants, and the debug container's processes aren't the app's ancestors.
  - Getting around it takes a root debug container with `SYS_PTRACE`, which the `restricted` and
    `baseline` Pod Security levels forbid.
  - Granting `SYS_PTRACE` to a non-root container doesn't help: capabilities aren't effective for
    a non-root process.
  - Reading `/proc/1/root` and `/proc/1/environ` is a weaker check, which Yama doesn't restrict.
    That's why those work.
- **`tcpdump`** needs `NET_RAW` and `NET_ADMIN`, forbidden at the same levels. The build images
  don't include it for that reason.
- **`ip`, `ss` and `dig`** aren't included because they would add tens of MB to every build image.
  Use `netstat`, `/proc/net/*` and `drill` instead.

## Locally, with Docker

The same thing against a running container:

```bash
docker run --rm -it --pid=container:<app> --network=container:<app> \
  --user 65532:65532 --cap-drop ALL <image>:<version>-r<N>-build sh
```

## Why not a debug sidecar

A permanent sidecar with a shell and tools puts them in every pod, all the time. That is the
attack surface the distroless run images remove. An ephemeral container exists only while someone
debugs, only in the pod being debugged, and its creation is recorded in the Kubernetes API audit
log.

To debug a copy of the pod instead of the live one,
`kubectl debug pod/<pod> --copy-to=<name> --set-image=<container>=<image>-build` starts a copy
whose container runs the build image (not covered by the tests below).

## How this was tested

- **Docker 29, and kind with Kubernetes 1.37:** a namespace enforcing Pod Security `restricted`, a
  `python:3.15.2-r1` app with a read-only root filesystem, and a `-build` ephemeral container
  attached with `--profile=restricted`.
  - Processes, files (including an `emptyDir`), environment, sockets, HTTP and signals work.
  - With the uid set at pod level it works; with the uid set on the container only, it fails
    until `--custom` is used.
- **Ubuntu 24.04 on Azure** (kernel 7.0, `kernel.yama.ptrace_scope=1`): two containers with the
  same uid.
  - Reading files and the environment works.
  - Node's `SIGUSR1` inspector and Python's `faulthandler` dumps work.
  - `pdb -p` fails without root and `SYS_PTRACE`, even with `SYS_PTRACE` granted to a non-root
    debugger.
