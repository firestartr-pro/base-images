# syntax=docker/dockerfile:1
#
# kubectl 1.37 base image for Kubernetes jobs, built from pinned Wolfi packages: kubectl (kustomize
# built in) and the tools job scripts use (bash, curl, git, jq, yq, ps). Unlike the language images
# it has a shell, on purpose: a job is usually `/bin/bash -c "kubectl ..."`. Still no package manager.
# The pinned package list and the wolfi-base digest are managed by scripts/wolfi-lock.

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
    bash=5.3-r15 \
    busybox=1.38.0-r4 \
    ca-certificates-bundle=20261118-r0 \
    curl=8.24.0-r0 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    gdbm=1.26-r10 \
    git=2.98.0-r1 \
    glibc-2.44-iconv-common=2.44-r39 \
    glibc-2.44-locale-posix=2.44-r39 \
    glibc-2.44=2.44-r39 \
    heimdal-libs=7.9.0-r0 \
    jq=1.8.2-r5 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.5-r0 \
    kubectl-1.37-default=1.37.4-r2 \
    kubectl-1.37=1.37.4-r2 \
    ld-linux-2.44=2.44-r39 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r39 \
    libcurl-openssl4=8.24.0-r0 \
    libexpat1=2.11.0-r0 \
    libgcc=16.2.0-r5 \
    libidn2=2.3.8-r13 \
    libjq1=1.8.2-r5 \
    libldap-2.7=2.7.2-r2 \
    libnghttp2-14=1.72.0-r0 \
    libpcre2-8-0=10.50-r0 \
    libproc-2-0=4.0.8-r0 \
    libpsl=0.23.3-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt=4.5.2-r8 \
    lmdb=0.9.35-r4 \
    ncurses-terminfo-base=6.6.20261226-r0 \
    ncurses=6.6.20261226-r0 \
    nghttp3=1.20.0-r0 \
    ngtcp2=1.27.1-r0 \
    oniguruma=6.9.10-r8 \
    openssl-4.0-libcrypto=4.0.5_git20261222-r0 \
    openssl-4.0-libssl=4.0.5_git20261222-r0 \
    openssl-provider-legacy-allowed=4.1.1-r1 \
    procps=4.0.8-r0 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    wolfi-openssl-cbom=1-r0 \
    yq=4.55.1-r0 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/bin/bash" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot \
  && install -d -m 1777 /rootfs/tmp

FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="kubectl 1.37 base image" \
      org.opencontainers.image.description="kubectl 1.37 for Kubernetes jobs, built from pinned Wolfi packages: non-root, with bash, curl, git, jq and yq for job scripts. No package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    HOME=/home/nonroot \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /home/nonroot
USER ${NONROOT_ID}:${NONROOT_ID}
# `docker run IMAGE get pods` runs `kubectl get pods`; a job script replaces the entrypoint.
ENTRYPOINT ["/usr/bin/kubectl"]
CMD ["--help"]
