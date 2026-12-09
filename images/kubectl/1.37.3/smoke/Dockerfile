# Smoke app (scripts/test): smoke.sh, run the way Kubernetes jobs use the image (a bash script
# calling kubectl, jq and yq). scripts/test runs it read-only, without capabilities
# and as uid 65532.
# The image comes from scripts/test (local, snapshot or release candidate tag), as a build arg.
# hadolint global ignore=DL3006,DL3026
ARG RUN_IMAGE

FROM ${RUN_IMAGE}
COPY smoke.sh kustomization.yaml configmap.yaml /smoke/
ENTRYPOINT ["/bin/bash", "/smoke/smoke.sh"]
