# syntax=docker/dockerfile:1
#
# Rust 1.100 base image, two variants built from the same pinned Wolfi packages:
#   run    (default target) distroless, non-root runtime for Rust binaries (gnu target): glibc,
#          libgcc, CA certificates, tzdata and the nonroot user. No shell, no package manager,
#          no Rust: the binary is all that runs
#   build  rustc and cargo plus gcc (the linker), glibc headers and busybox, for the build stage of
#          a service's Dockerfile
# The pinned package lists and the wolfi-base digest are managed by scripts/wolfi-lock.

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:f451ed0bb366a673c00f8c785c525714aee443096c7e2376b7b98aa0b74c88d7 AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    ca-certificates-bundle=20261020-r1 \
    glibc-2.44-locale-posix=2.44-r31 \
    glibc-2.44=2.44-r31 \
    ld-linux-2.44=2.44-r31 \
    libgcc=16.2.0-r5 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp

# Build variant root filesystem: the runtime one plus the Rust toolchain, gcc as the linker, the
# glibc headers and busybox. busybox is installed without its install script, so its applet links
# (/bin/sh, ...) are created here.
# These pins are generated too (x-wolfi.build-packages in compose.yaml, by scripts/wolfi-lock).
FROM rootfs AS rootfs-build
RUN cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs \
    binutils=2.47-r4 \
    busybox=1.38.0-r4 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    gcc=16.2.0-r5 \
    gdbm=1.26-r10 \
    glibc-2.44-dev=2.44-r31 \
    gmp=6.3.0-r14 \
    heimdal-libs=7.8.0-r56 \
    isl=0.28-r7 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.3-r0 \
    libLLVM-22=22.1.8-r9 \
    libatomic=16.2.0-r5 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r31 \
    libcurl-openssl4=8.23.0-r4 \
    libffi=3.8.2-r0 \
    libgomp=16.2.0-r5 \
    libidn2=2.3.8-r13 \
    libldap-2.6=2.6.14-r0 \
    libnghttp2-14=1.71.0-r2 \
    libpsl=0.23.3-r5 \
    libquadmath=16.2.0-r5 \
    libstdc++-dev=16.2.0-r5 \
    libstdc++=16.2.0-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt-dev=4.5.2-r8 \
    libxcrypt=4.5.2-r8 \
    libxml2=2.15.0-r0 \
    libzstd1=1.6.0-r0 \
    linux-headers=7.3.6-r0 \
    lmdb=0.9.35-r4 \
    mpc=1.4.1-r4 \
    mpfr=4.2.2-r6 \
    ncurses-terminfo-base=6.6.20261128-r0 \
    ncurses=6.6.20261128-r0 \
    nghttp3=1.19.0-r1 \
    ngtcp2=1.26.0-r1 \
    openssf-compiler-options=20250904-r12 \
    openssl-3.6-libcrypto=3.6.5-r7 \
    openssl-3.6-libssl=3.6.5-r7 \
    openssl-4.0-libcrypto=4.0.3-r8 \
    openssl-4.0-libssl=4.0.3-r8 \
    openssl-provider-legacy-allowed=4.1.0-r1 \
    posix-cc-wrappers=2-r11 \
    readline=8.3-r4 \
    rust-1.100=1.100.1-r0 \
    sqlite-libs=3.54.1-r1 \
    zlib=1.4-r0 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Rust 1.100 build image" \
      org.opencontainers.image.description="Rust 1.100 (rustc, cargo) plus gcc as the linker and a shell (busybox), for the build stage of services that run on the rust image of the same tag. Same pinned Wolfi packages, and the same glibc, as the runtime."

# CARGO_HOME (the registry cache and installed tools) defaults to /home/nonroot/.cargo.
ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
CMD ["/bin/sh"]

# Run variant (default target): only what a Rust binary needs; your binary is the entrypoint.
FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Rust 1.100 base image" \
      org.opencontainers.image.description="Distroless, non-root runtime for Rust binaries built with the rust build image of the same tag: glibc, libgcc, CA certificates and tzdata from pinned Wolfi packages. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
