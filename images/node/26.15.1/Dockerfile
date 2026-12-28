# syntax=docker/dockerfile:1
#
# Node.js 26 base image, two variants built from the same pinned Wolfi packages:
#   run    (default target) distroless, non-root runtime: no shell, no package manager
#   build  the same runtime plus busybox, npm and yarn 1, for the build stage of a service's Dockerfile
# The pinned package lists and the wolfi-base digest are managed by scripts/wolfi-lock.

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    PQC-MLDSA=1-r0 \
    PQC-MLKEM=1-r0 \
    PQC-RFC-10024=1-r0 \
    PQC-SLHDSA=1-r0 \
    c-ares=1.34.9-r1 \
    ca-certificates-bundle=20261118-r0 \
    glibc-2.44-locale-posix=2.44-r39 \
    glibc-2.44=2.44-r39 \
    icu79-data-full=79.1-r3 \
    ld-linux-2.44=2.44-r39 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libgcc=16.2.0-r5 \
    libicu79=79.1-r3 \
    libnghttp2-14=1.72.0-r0 \
    libstdc++=16.2.0-r5 \
    libuv=1.53.0-r1 \
    nodejs-26=26.15.1-r0 \
    openssl-4.0-libcrypto=4.0.5_git20261222-r0 \
    openssl-4.0-libssl=4.0.5_git20261222-r0 \
    openssl-provider-legacy-allowed=4.1.1-r1 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    wolfi-openssl-cbom=1-r0 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp

# Build variant root filesystem: the runtime one plus busybox, npm and yarn 1. busybox is installed
# without its install script, so its applet links (/bin/sh, ...) are created here.
# These pins are generated too (x-wolfi.build-packages in compose.yaml, by scripts/wolfi-lock).
FROM rootfs AS rootfs-build
RUN cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs \
    busybox=1.38.0-r4 \
    curl=8.24.0-r0 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    drill=1.9.2-r4 \
    gdbm=1.26-r10 \
    git=2.98.0-r1 \
    glibc-2.44-iconv-common=2.44-r39 \
    heimdal-libs=7.9.0-r0 \
    jq=1.8.2-r5 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.5-r0 \
    ldns=1.9.2-r3 \
    libbsd=0.12.2-r12 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r39 \
    libcurl-openssl4=8.24.0-r0 \
    libexpat1=2.11.0-r0 \
    libidn2=2.3.8-r13 \
    libjq1=1.8.2-r5 \
    libldap-2.7=2.7.2-r2 \
    libmd=1.3.0-r3 \
    libpcre2-8-0=10.50-r0 \
    libpsl=0.23.3-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt=4.5.2-r8 \
    lmdb=0.9.35-r4 \
    ncurses-terminfo-base=6.6.20261226-r0 \
    ncurses=6.6.20261226-r0 \
    netcat-openbsd=1.239-r1 \
    nghttp3=1.20.0-r0 \
    ngtcp2=1.27.1-r0 \
    node-gyp=13.2.0-r1 \
    npm-12=12.2.3-r6 \
    oniguruma=6.9.10-r8 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
    yarn=1.22.22-r9 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Node.js 26 build image" \
      org.opencontainers.image.description="Node.js 26 (LTS) plus a shell (busybox), npm and yarn 1, for the build stage of services that run on the node image of the same tag. Same pinned Wolfi packages as the runtime."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
CMD ["/bin/sh"]

# Run variant (default target): only the runtime, no shell, no package manager.
FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Node.js 26 base image" \
      org.opencontainers.image.description="Distroless, non-root Node.js 26 (LTS) runtime built from pinned Wolfi packages. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    NODE_ENV=production

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
ENTRYPOINT ["/usr/bin/node"]
