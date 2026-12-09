# syntax=docker/dockerfile:1
#
# RabbitMQ 4.3 base image, built from pinned Wolfi packages: the server, its CLIs and plugins, and
# Wolfi's container scripts for it (configuration from RABBITMQ_* variables, first-boot setup,
# probes and graceful shutdown), installed under /opt/iamguarded. Unlike the language images it has
# a shell (bash, busybox): those scripts and the server's own launch scripts need one.
# Still no package manager.
# The pinned package list and the wolfi-base digest are managed by scripts/wolfi-lock.

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:f451ed0bb366a673c00f8c785c525714aee443096c7e2376b7b98aa0b74c88d7 AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    bash=5.3-r15 \
    busybox=1.38.0-r4 \
    ca-certificates-bundle=20261020-r1 \
    curl=8.23.0-r5 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    erlang-27=27.3.4.20-r0 \
    gdbm=1.26-r10 \
    glibc-2.44-locale-posix=2.44-r31 \
    glibc-2.44=2.44-r31 \
    heimdal-libs=7.8.0-r56 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.3-r0 \
    ld-linux-2.44=2.44-r31 \
    libatomic=16.2.0-r5 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r31 \
    libcurl-openssl4=8.23.0-r5 \
    libgcc=16.2.0-r5 \
    libidn2=2.3.8-r13 \
    libldap-2.6=2.6.14-r0 \
    libnghttp2-14=1.71.0-r2 \
    libproc-2-0=4.0.7-r4 \
    libpsl=0.23.3-r5 \
    libstdc++=16.2.0-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt=4.5.2-r8 \
    lmdb=0.9.35-r4 \
    ncurses-terminfo-base=6.6.20261128-r0 \
    ncurses=6.6.20261128-r0 \
    nghttp3=1.19.0-r1 \
    ngtcp2=1.26.0-r1 \
    openssl-3.6-libcrypto=3.6.5-r7 \
    openssl-3.6-libssl=3.6.5-r7 \
    openssl-4.0-libcrypto=4.0.4-r0 \
    openssl-4.0-libssl=4.0.4-r0 \
    openssl-provider-legacy-allowed=4.1.1-r0 \
    posix-libc-utils-2.44=2.44-r31 \
    posix-libc-utils-bin-2.44=2.44-r31 \
    procps=4.0.7-r4 \
    rabbitmq-server-4.3-iamguarded-compat=4.3.1-r0 \
    rabbitmq-server-4.3=4.3.1-r0 \
    readline=8.3-r4 \
    sqlite-libs=3.54.1-r1 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    zlib=1.4-r0 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/opt/iamguarded/rabbitmq/.rabbitmq:/bin/bash" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -m 1777 /rootfs/tmp \
  && install -d -m 0755 /rootfs/docker-entrypoint-initdb.d \
  && for d in etc/rabbitmq .rabbitmq var/lib/rabbitmq var/log/rabbitmq; do \
       chown -R "${NONROOT_ID}:0" "/rootfs/opt/iamguarded/rabbitmq/$d" \
       && chmod -R g=u "/rootfs/opt/iamguarded/rabbitmq/$d"; \
     done

FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="rabbitmq 4.3 base image" \
      org.opencontainers.image.description="RabbitMQ 4.3 built from pinned Wolfi packages, configured with RABBITMQ_* variables, non-root and ready for a read-only root filesystem. Has a shell (its start-up scripts need it); no package manager."

# HOME is RabbitMQ's home, where the CLIs (rabbitmqctl, rabbitmq-diagnostics) find the Erlang cookie.
ENV PATH=/opt/iamguarded/erlang/bin:/opt/iamguarded/rabbitmq/sbin:/usr/local/bin:/usr/bin:/bin \
    HOME=/opt/iamguarded/rabbitmq/.rabbitmq \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

# epmd, stream, stream TLS, AMQP TLS, AMQP, management TLS, management, inter-node.
EXPOSE 4369 5551 5552 5671 5672 15671 15672 25672
# The writable directories belong to nonroot and to group 0 (group-writable), so an arbitrary uid in
# group 0 (OpenShift's restricted policy) can run it too.
USER ${NONROOT_ID}:${NONROOT_ID}
ENTRYPOINT ["/opt/iamguarded/scripts/rabbitmq/entrypoint.sh"]
CMD ["/opt/iamguarded/scripts/rabbitmq/run.sh"]
