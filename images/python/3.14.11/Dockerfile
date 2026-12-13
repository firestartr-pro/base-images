# syntax=docker/dockerfile:1
#
# Python 3.14 base image, two variants built from the same pinned Wolfi packages:
#   run    (default target) distroless, non-root runtime: no shell, no package manager
#   build  the same runtime plus busybox and pip, for the build stage of a service's Dockerfile
# The pinned package lists and the wolfi-base digest are managed by scripts/wolfi-lock.

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:bfabb3bc945076de490603cd5bd0592c5cc1ae32b5f98450816754a08bd0ab3b AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    ca-certificates-bundle=20261118-r0 \
    gdbm=1.26-r10 \
    glibc-2.44-locale-posix=2.44-r34 \
    glibc-2.44=2.44-r34 \
    ld-linux-2.44=2.44-r34 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libbz2-1=1.0.8-r31 \
    libexpat1=2.11.0-r0 \
    libffi=3.8.3-r0 \
    libgcc=16.2.0-r5 \
    libstdc++=16.2.0-r5 \
    libuuid=2.42.4-r4 \
    libzstd1=1.6.0-r0 \
    mpdecimal=4.0.1-r7 \
    ncurses-terminfo-base=6.6.20261212-r0 \
    ncurses=6.6.20261212-r0 \
    openssl-4.0-libcrypto=4.0.4-r4 \
    openssl-4.0-libssl=4.0.4-r4 \
    openssl-provider-legacy-allowed=4.1.1-r0 \
    py3-pip-wheel=26.3.1-r0 \
    python-3.14-base=3.14.11_git20261209-r0 \
    python-3.14-runtime=3.14.11_git20261209-r0 \
    python-3.14=3.14.11_git20261209-r0 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    wolfi-openssl-cbom=1-r0 \
    xz=5.8.5-r0 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp

# Build variant root filesystem: the runtime one plus busybox and pip. busybox is installed
# without its install script, so its applet links (/bin/sh, ...) are created here.
# These pins are generated too (x-wolfi.build-packages in compose.yaml, by scripts/wolfi-lock).
FROM rootfs AS rootfs-build
RUN cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs \
    busybox=1.38.0-r4 \
    libcrypt1-2.44=2.44-r34 \
    libxcrypt=4.5.2-r8 \
    py3.14-pip-base=26.3.1-r0 \
    py3.14-pip=26.3.1-r0 \
    py3.14-setuptools=84.2.1-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Python 3.14 build image" \
      org.opencontainers.image.description="Python 3.14 plus a shell (busybox) and pip, for the build stage of services that run on the python image of the same tag. Same pinned Wolfi packages as the runtime."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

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
      org.opencontainers.image.title="Python 3.14 base image" \
      org.opencontainers.image.description="Distroless, non-root Python 3.14 runtime built from pinned Wolfi packages. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
ENTRYPOINT ["/usr/bin/python3"]
