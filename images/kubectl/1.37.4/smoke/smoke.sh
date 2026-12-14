#!/bin/bash
# Smoke test of the kubectl image, like a Kubernetes job or Helm hook: a bash
# script that renders manifests with kubectl and reads them with jq and yq. No cluster: everything
# is client-side. The kubeconfig goes to /tmp (the root filesystem is read-only).
set -o errexit
set -o nounset
set -o pipefail

fail() { echo "smoke FAILED: $*" >&2; exit 1; }
export KUBECONFIG=/tmp/kubeconfig

# A kubeconfig written and read back.
kubectl config set-cluster smoke --server=https://kubernetes.default.svc:443 >/dev/null
kubectl config set-credentials smoke --token=smoke-token >/dev/null
kubectl config set-context smoke --cluster=smoke --user=smoke --namespace=smoke >/dev/null
kubectl config use-context smoke >/dev/null
[ "$(kubectl config view --minify -o jsonpath='{.contexts[0].context.namespace}')" = smoke ] || fail "kubeconfig"

out="$(kubectl version --client 2>&1)" || fail "kubectl version: $out"
version="$(sed -n 's/^Client Version: //p' <<<"$out")"
# Only that kubectl answers: container-structure-test.yaml checks the exact version, and
# wolfi-update keeps that one current when it copies this folder to a new version.
[[ "$version" == v1.* ]] || fail "kubectl version: $out"

# Manifests rendered by kustomize (built into kubectl, no server needed), read with yq and jq.
rendered="$(kubectl kustomize /smoke)" || fail "kubectl kustomize: $rendered"
generated="$(yq 'select(.metadata.name != "static") | .metadata.name' <<<"$rendered")"
[[ "$generated" == smoke-* ]] || fail "kustomize | yq (generated name with a hash): $generated"
greeting="$(yq -o json 'select(.metadata.name != "static")' <<<"$rendered" | jq -r .data.greeting)"
[ "$greeting" = hello ] || fail "kustomize | yq | jq: $greeting"

# A server that can't be reached fails cleanly (no crash, no panic).
if out="$(kubectl --request-timeout=2s get pods 2>&1)"; then fail "expected a connection error"; fi
grep -q -i -E 'unable to connect|no such host|connection refused|i/o timeout|dial tcp' <<<"$out" || fail "unexpected error: $out"

echo "smoke ok: kubectl $version as uid $(id -u), read-only rootfs: kubeconfig, kustomize, yq, jq"
