#!/bin/bash
# Smoke test of the rabbitmq image (see the Dockerfile next to this script): start RabbitMQ through
# the image's entrypoint and command, wait for it with the usual probe commands, use it, stop it.
set -o errexit
set -o nounset
set -o pipefail

# The RABBITMQ_* variables, with the password from a file (a Kubernetes Secret), applied after
# startup (RABBITMQ_SECURE_PASSWORD) instead of written to the configuration.
printf smoke-password >/tmp/rabbitmq-password
export RABBITMQ_USERNAME=smoke RABBITMQ_PASSWORD_FILE=/tmp/rabbitmq-password RABBITMQ_SECURE_PASSWORD=yes
export RABBITMQ_VHOST=smoke RABBITMQ_PLUGINS="rabbitmq_management rabbitmq_web_stomp" IAMGUARDED_DEBUG=true
RABBITMQ_PASSWORD="$(cat /tmp/rabbitmq-password)"

api="http://127.0.0.1:15672/api"
auth=(--user "$RABBITMQ_USERNAME:$RABBITMQ_PASSWORD")
log=/tmp/server.log
# On failure, the server's own output (the start-up scripts and RabbitMQ) explains it.
fail() { echo "smoke FAILED: $*" >&2; echo "--- server output" >&2; tail -n 60 "$log" >&2; exit 1; }
# Every CLI call gets a time limit, so a stuck step fails the test instead of hanging it.
t() { timeout 30 "$@"; }

[ "$(id -u)" != 0 ] || fail "must not run as root"

/opt/iamguarded/scripts/rabbitmq/entrypoint.sh /opt/iamguarded/scripts/rabbitmq/run.sh >"$log" 2>&1 &
server=$!

# On the first boot the setup starts RabbitMQ in the background (to create the user and set the
# password), stops it, then run.sh starts it for good: probe only after the setup has finished, or a
# probe can pass on that temporary node and the next one land while it stops.
for _ in $(seq 120); do
    kill -0 "$server" 2>/dev/null || fail "RabbitMQ exited during the setup"
    grep -q '\*\* Starting RabbitMQ \*\*' "$log" && break
    sleep 1
done
grep -q '\*\* Starting RabbitMQ \*\*' "$log" || fail "the setup didn't finish within 120 s"

# A readiness probe.
for _ in $(seq 120); do
    kill -0 "$server" 2>/dev/null || fail "RabbitMQ exited during startup"
    if t rabbitmq-diagnostics -q check_running >/dev/null 2>&1 && t rabbitmq-diagnostics -q check_local_alarms >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
t rabbitmq-diagnostics -q check_running || fail "not running after 120 s"
t rabbitmq-diagnostics -q ping >/dev/null || fail "liveness probe (ping)"
t rabbitmq-diagnostics -q check_port_connectivity >/dev/null || fail "listeners not reachable"

# The variables: the user, its password and the vhost, and the plugins.
t rabbitmqctl -q authenticate_user "$RABBITMQ_USERNAME" "$RABBITMQ_PASSWORD" >/dev/null || fail "RABBITMQ_USERNAME/PASSWORD"
t rabbitmqctl -q list_vhosts | grep -qx "$RABBITMQ_VHOST" || fail "RABBITMQ_VHOST"
for plugin in rabbitmq_management rabbitmq_web_stomp; do
    t rabbitmq-plugins -q is_enabled "$plugin" >/dev/null || fail "RABBITMQ_PLUGINS: $plugin not enabled"
done

# A durable queue, a message through the default exchange, and the message back (management API).
curl -fsS -m 20 "${auth[@]}" -X PUT -H 'content-type: application/json' -d '{"durable":true}' \
    "$api/queues/$RABBITMQ_VHOST/smoke" >/dev/null || fail "declare a queue"
curl -fsS -m 20 "${auth[@]}" -X POST -H 'content-type: application/json' \
    -d '{"properties":{},"routing_key":"smoke","payload":"hello from the smoke test","payload_encoding":"string"}' \
    "$api/exchanges/$RABBITMQ_VHOST/amq.default/publish" | grep -q '"routed":true' || fail "publish"
curl -fsS -m 20 "${auth[@]}" -X POST -H 'content-type: application/json' \
    -d '{"count":1,"ackmode":"ack_requeue_false","encoding":"auto"}' \
    "$api/queues/$RABBITMQ_VHOST/smoke/get" | grep -q '"payload":"hello from the smoke test"' || fail "consume"
# The scripts' own API check (apicheck.sh: curl, which the image has for it), with the credentials in
# the URL.
t /opt/iamguarded/scripts/rabbitmq/apicheck.sh \
    "http://$RABBITMQ_USERNAME:$RABBITMQ_PASSWORD@127.0.0.1:15672/api/health/checks/virtual-hosts" '{"status":"ok"}' >/dev/null ||
    fail "apicheck.sh (health check API)"

version="$(t rabbitmqctl -q version)"
# Shutdown as in Kubernetes: the preStop script stops the RabbitMQ application in an orderly way
# (the process stays up), then SIGTERM ends the process, which must exit within 60 s.
timeout 60 /opt/iamguarded/scripts/rabbitmq/nodeshutdown.sh -t 30 >/dev/null 2>&1 || fail "nodeshutdown.sh (preStop)"
kill -TERM "$server"
for _ in $(seq 60); do kill -0 "$server" 2>/dev/null || break; sleep 1; done
kill -0 "$server" 2>/dev/null && fail "RabbitMQ didn't exit within 60 s of SIGTERM"

echo "smoke ok: rabbitmq $version via the image entrypoint as uid $(id -u), read-only rootfs: secure password from a file, user, vhost, plugins, queue, publish and consume"
