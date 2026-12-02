# Smoke app (scripts/test): RabbitMQ started through the image's entrypoint, configured with
# RABBITMQ_* variables, then used (user, vhost, a queue, a message) and stopped by smoke.sh.
# scripts/test runs it read-only, without capabilities and as uid 65532, as Kubernetes would with
# readOnlyRootFilesystem: the directories RabbitMQ writes are volumes (emptyDirs and a data volume
# there), which start with the image's contents and owner (nonroot).
# The image comes from scripts/test (local, snapshot or release candidate tag), as a build arg.
# hadolint global ignore=DL3006,DL3026
ARG RUN_IMAGE

FROM ${RUN_IMAGE}
VOLUME ["/opt/iamguarded/rabbitmq/etc/rabbitmq", "/opt/iamguarded/rabbitmq/.rabbitmq", \
        "/opt/iamguarded/rabbitmq/var/lib/rabbitmq", "/opt/iamguarded/rabbitmq/var/log/rabbitmq"]
COPY --chmod=0755 smoke.sh /smoke/smoke.sh
# The RABBITMQ_* variables (and the password) are set by smoke.sh.
ENTRYPOINT ["/smoke/smoke.sh"]
