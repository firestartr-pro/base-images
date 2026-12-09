# rabbitmq 4.3.1

**RabbitMQ 4.3**, built from pinned [Wolfi](https://github.com/wolfi-dev) packages, configured with
`RABBITMQ_*` environment variables, non-root and ready for a read-only root filesystem. One variant:
there's nothing to build on a message broker.

```
ghcr.io/firestartr-pro/base-images/rabbitmq:4.3.1-r<N>   # immutable: pin this for reproducible builds
ghcr.io/firestartr-pro/base-images/rabbitmq:4.3          # floating: newest 4.3.x revision (also 4.3-run)
ghcr.io/firestartr-pro/base-images/rabbitmq:4            # floating: newest RabbitMQ 4 release (also 4-run)
```

| | |
|---|---|
| Runtime | RabbitMQ 4.3.1 (`rabbitmq-server-4.3`), Erlang/OTP, the tier 1 plugins (management, prometheus, Web-STOMP, MQTT, stream, federation, shovel, Kubernetes peer discovery, ...) |
| Start-up scripts | Wolfi's container scripts for RabbitMQ (`rabbitmq-server-4.3-iamguarded-compat`), under `/opt/iamguarded/scripts`: configuration from `RABBITMQ_*` variables, first-boot setup, init scripts, health checks, graceful shutdown |
| Shell / package manager | **bash** and busybox (the start-up scripts and RabbitMQ's own launch scripts need a shell), `curl`, `procps`; **no** `apk` |
| User | `65532:65532` (`nonroot`); the directories RabbitMQ writes belong to it and to group 0, group-writable, so an arbitrary uid in group 0 (OpenShift) works too |
| Entrypoint / command | `/opt/iamguarded/scripts/rabbitmq/entrypoint.sh` / `/opt/iamguarded/scripts/rabbitmq/run.sh` |
| Ports | `5672` AMQP, `5671` AMQP TLS, `15672` management, `15671` management TLS, `5552`/`5551` stream, `4369` epmd, `25672` inter-node (and `15674` Web-STOMP, `1883` MQTT, `15692` prometheus when enabled) |
| Data | `/opt/iamguarded/rabbitmq/.rabbitmq/mnesia` (with the Erlang cookie in `/opt/iamguarded/rabbitmq/.rabbitmq`) |
| Platforms | `linux/amd64`, `linux/arm64` |
| Packages | every Wolfi package pinned in the [`Dockerfile`](Dockerfile) |

Revisions and their notes: [CHANGELOG.md](CHANGELOG.md).

## Configuration

```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 \
  -e RABBITMQ_USERNAME=app -e RABBITMQ_PASSWORD=change-me -e RABBITMQ_VHOST=app \
  -e RABBITMQ_PLUGINS="rabbitmq_management rabbitmq_prometheus" \
  -e RABBITMQ_MANAGEMENT_ALLOW_WEB_ACCESS=true \
  -v rabbitmq-data:/opt/iamguarded/rabbitmq/.rabbitmq \
  ghcr.io/firestartr-pro/base-images/rabbitmq:4.3.1-r<N>
```

- **Always set a password** (`RABBITMQ_PASSWORD`, or `RABBITMQ_PASSWORD_FILE` with a mounted
  secret). Without one, the user gets the scripts' built-in default password, `iamguarded`, which is
  public: anyone who can reach the broker can log in, more so with
  `RABBITMQ_MANAGEMENT_ALLOW_WEB_ACCESS=true` below.
- `RABBITMQ_SECURE_PASSWORD=yes` keeps the password out of the configuration file: the scripts set
  it with `rabbitmqctl` once the server is up.
- The user may only connect from localhost unless `RABBITMQ_MANAGEMENT_ALLOW_WEB_ACCESS=true`, which
  other containers (and the management UI through a port) need.
- Other variables: `RABBITMQ_ERL_COOKIE`, `RABBITMQ_NODE_TYPE`, `RABBITMQ_CLUSTER_NODE_NAME`,
  `RABBITMQ_LOAD_DEFINITIONS` with `RABBITMQ_DEFINITIONS_FILE`, LDAP and TLS settings, and `_FILE`
  variants for secrets; `IAMGUARDED_DEBUG=true` turns on the scripts' debug logs. The scripts in
  `/opt/iamguarded/scripts` (`rabbitmq-env.sh`, `librabbitmq.sh`) are the full reference.
- Your own configuration: mount `rabbitmq.conf`, `advanced.config` or `custom.conf` in
  `/iamguarded/rabbitmq/conf`; shell scripts in `/docker-entrypoint-initdb.d` run on the first boot.
- In Kubernetes, probes can call `rabbitmq-diagnostics -q ping` (liveness) and
  `rabbitmq-diagnostics -q check_running` (readiness), and a `preStop` hook
  `/opt/iamguarded/scripts/rabbitmq/nodeshutdown.sh -t 30` for a graceful shutdown. Clustering
  works with the Kubernetes peer discovery plugin.

## Running it hardened

The image works with a **read-only root filesystem**, no capabilities and no privilege escalation.
The directories RabbitMQ writes then need volumes:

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
  - { name: data, mountPath: /opt/iamguarded/rabbitmq/.rabbitmq }                  # data and Erlang cookie
  - { name: scratch, mountPath: /tmp, subPath: tmp }
  - { name: scratch, mountPath: /opt/iamguarded/rabbitmq/etc/rabbitmq, subPath: conf }
  - { name: scratch, mountPath: /opt/iamguarded/rabbitmq/var/lib/rabbitmq, subPath: lib }
  - { name: scratch, mountPath: /opt/iamguarded/rabbitmq/var/log/rabbitmq, subPath: logs }
```

The [arcade example](../../../examples/arcade/compose.yaml) runs it like this with Docker Compose.

## Build and test locally

The same scripts run in CI:

```bash
scripts/build images/rabbitmq/4.3.1          # native platform, loaded into Docker
scripts/test  images/rabbitmq/4.3.1          # structure, pins, dockle, trivy, smoke
scripts/lint  images/rabbitmq/4.3.1          # hadolint + shellcheck
scripts/wolfi-lock images/rabbitmq/4.3.1     # re-resolve the Wolfi pins
```

`container-structure-test.yaml` checks the user, entrypoint, ports, environment, the writable
directories and the absence of a package manager. The smoke test (`smoke/`) starts RabbitMQ through
the image's entrypoint, read-only and without capabilities, with the password from a file and
`RABBITMQ_SECURE_PASSWORD`; it waits for it with the probe commands, checks the user, vhost and
plugins, publishes and consumes a message, and stops it with the `preStop` script.
