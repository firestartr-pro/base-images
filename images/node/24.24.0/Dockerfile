# syntax=docker/dockerfile:1
#
# Node.js 24 base image: the official Node.js build on pinned Wolfi packages, in two variants:
#   run    (default target) distroless, non-root runtime: no shell, no package manager
#   build  the same runtime plus busybox, npm and yarn 1, for the build stage of a service's Dockerfile
# The pinned package lists and the wolfi-base digest are managed by scripts/wolfi-lock, and the
# Node.js downloads by scripts/upstream-lock (why they aren't a Wolfi package: compose.yaml).

# The official Node.js build of each platform. BuildKit checks the SHA256 and only downloads the one
# it needs. Don't edit these lines by hand: scripts/upstream-lock writes them.
FROM scratch AS node-amd64
ADD --checksum=sha256:e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17 https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz /node.tar.xz
FROM scratch AS node-arm64
ADD --checksum=sha256:1d72b6c0f94bed300f455af7a57c373b1b899cf6768c51176b336a200db5de31 https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-arm64.tar.xz /node.tar.xz
# One of the two stages above, not a registry image, so it has no tag or registry to check.
# hadolint ignore=DL3006,DL3026
FROM node-${TARGETARCH} AS node-dist

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:046a67617955321254c25dcffa15f1e0d237249e244286edebf0e3a4ea526a22 AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    ca-certificates-bundle=20261118-r0 \
    glibc-2.44-locale-posix=2.44-r41 \
    glibc-2.44=2.44-r41 \
    ld-linux-2.44=2.44-r41 \
    libgcc=16.2.0-r5 \
    libstdc++=16.2.0-r5 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp
# Only the node binary and its license: no npm, npx or corepack in the runtime.
RUN --mount=from=node-dist,target=/dist mkdir /tmp/node \
  && tar -xJf /dist/node.tar.xz -C /tmp/node --strip-components=1 \
  && install -D -m 0755 /tmp/node/bin/node /rootfs/usr/bin/node \
  && install -D -m 0644 /tmp/node/LICENSE /rootfs/usr/share/licenses/node/LICENSE \
  && rm -rf /tmp/node

# Build variant root filesystem: the runtime one plus busybox, npm, yarn 1, git and debugging
# tools. busybox is installed without its install script, so its applet links (/bin/sh, ...) are created here.
# These pins are generated too (x-wolfi.build-packages in compose.yaml, by scripts/wolfi-lock).
FROM rootfs AS rootfs-build
RUN cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs \
    PQC-MLDSA=1-r0 \
    PQC-MLKEM=1-r0 \
    PQC-RFC-10024=1-r0 \
    PQC-SLHDSA=1-r0 \
    busybox=1.38.0-r4 \
    curl=8.24.0-r0 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    drill=1.9.2-r4 \
    gdbm=1.26-r10 \
    git=2.98.0-r1 \
    glibc-2.44-iconv-common=2.44-r41 \
    heimdal-libs=7.9.0-r0 \
    jq=1.8.2-r5 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.5-r0 \
    ldns=1.9.2-r3 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libbsd=0.12.2-r12 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r41 \
    libcurl-openssl4=8.24.0-r0 \
    libexpat1=2.11.0-r0 \
    libidn2=2.3.8-r13 \
    libjq1=1.8.2-r5 \
    libldap-2.7=2.7.2-r2 \
    libmd=1.3.0-r3 \
    libnghttp2-14=1.72.0-r0 \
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
    oniguruma=6.9.10-r8 \
    openssl-4.0-libcrypto=4.0.5_git20261229-r0 \
    openssl-4.0-libssl=4.0.5_git20261229-r0 \
    openssl-provider-legacy-allowed=4.1.1-r1 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
    wolfi-openssl-cbom=1-r0 \
    yarn=1.22.22-r9 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s
# npm, with the node-gyp it bundles, from the same Node.js build.
RUN --mount=from=node-dist,target=/dist mkdir -p /tmp/node /rootfs/usr/lib/node_modules \
  && tar -xJf /dist/node.tar.xz -C /tmp/node --strip-components=1 \
  && cp -R /tmp/node/lib/node_modules/npm /rootfs/usr/lib/node_modules/npm \
  && chown -R 0:0 /rootfs/usr/lib/node_modules \
  && ln -s ../lib/node_modules/npm/bin/npm-cli.js /rootfs/usr/bin/npm \
  && ln -s ../lib/node_modules/npm/bin/npx-cli.js /rootfs/usr/bin/npx \
  && ln -s ../lib/node_modules/npm/node_modules/node-gyp/bin/node-gyp.js /rootfs/usr/bin/node-gyp \
  && rm -rf /tmp/node

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Node.js 24 build image" \
      org.opencontainers.image.description="Node.js 24 (LTS) plus a shell (busybox), npm and yarn 1, for the build stage of services that run on the node image of the same tag. Same Node.js build and pinned Wolfi packages as the runtime."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    NODE_USE_SYSTEM_CA=1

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
      org.opencontainers.image.title="Node.js 24 base image" \
      org.opencontainers.image.description="Distroless, non-root Node.js 24 (LTS) runtime: the official build on pinned Wolfi packages. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    NODE_USE_SYSTEM_CA=1 \
    NODE_ENV=production

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
ENTRYPOINT ["/usr/bin/node"]
