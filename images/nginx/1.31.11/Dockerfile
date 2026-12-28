# syntax=docker/dockerfile:1
#
# nginx 1.31 (mainline) base image: distroless, non-root web server built from pinned Wolfi packages.
# No shell, no package manager. One variant (run): there's nothing to compile for a static site, so
# the build stage of a service is whatever produces the files (e.g. the node build image).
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
    ca-certificates-bundle=20261118-r0 \
    glibc-2.44-locale-posix=2.44-r39 \
    glibc-2.44=2.44-r39 \
    ld-linux-2.44=2.44-r39 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libcrypt1-2.44=2.44-r39 \
    libgcc=16.2.0-r5 \
    libpcre2-8-0=10.50-r0 \
    libxcrypt=4.5.2-r8 \
    nginx-mainline-config=1.31.11-r0 \
    nginx-mainline-fastcgi-params=1.31.11-r0 \
    nginx-mainline-mime-types=1.31.11-r0 \
    nginx-mainline-scgi-params=1.31.11-r0 \
    nginx-mainline-uwsgi-params=1.31.11-r0 \
    nginx-mainline=1.31.11-r0 \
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
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot \
  && install -d -m 1777 /rootfs/tmp \
  && install -d -m 0755 /rootfs/etc/nginx/conf.d /rootfs/usr/share/nginx/html
# The configuration and the default page, owned by root: nginx (nonroot) can read them, not change them.
COPY nginx.conf /rootfs/etc/nginx/nginx.conf
COPY default.conf /rootfs/etc/nginx/conf.d/default.conf
COPY index.html /rootfs/usr/share/nginx/html/index.html

FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="nginx 1.31 base image" \
      org.opencontainers.image.description="Distroless, non-root nginx 1.31 (mainline) built from pinned Wolfi packages, listening on 8080 and ready for a read-only root filesystem. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /usr/share/nginx/html
USER ${NONROOT_ID}:${NONROOT_ID}
EXPOSE 8080
# -e stderr: the error log before the configuration is read (the compiled-in default is a file
# under /var/lib/nginx, which is read-only). Arguments go after it: `docker run IMAGE -t` tests the
# configuration.
ENTRYPOINT ["/usr/bin/nginx", "-e", "stderr"]
