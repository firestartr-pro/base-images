# syntax=docker/dockerfile:1
#
# Java 25 (LTS) base image, two variants built from the same pinned Wolfi packages:
#   run    (default target) distroless, non-root OpenJDK 25 JRE: no shell, no package manager,
#          no compiler
#   build  the full JDK of the same build plus Maven and busybox, for the build stage of a
#          service's Dockerfile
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
    alsa-lib=1.2.16.1-r6 \
    ca-certificates-bundle=20261118-r0 \
    ca-certificates=20261118-r0 \
    fontconfig-config=2.18.4-r0 \
    freetype=2.15.0-r0 \
    giflib=6.1.3-r5 \
    glibc-2.44-locale-posix=2.44-r39 \
    glibc-2.44=2.44-r39 \
    java-cacerts=20261118-r0 \
    java-common-jre=0.2-r5 \
    lcms2=2.20-r0 \
    ld-linux-2.44=2.44-r39 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libbz2-1=1.0.8-r31 \
    libexpat1=2.11.0-r0 \
    libffi=3.8.3-r0 \
    libfontconfig1=2.18.4-r0 \
    libgcc=16.2.0-r5 \
    libjpeg-turbo=3.2.2-r0 \
    libpng=1.6.59-r0 \
    libtasn1=4.21.0-r10 \
    libx11=1.8.14-r3 \
    libxau=1.0.12-r12 \
    libxcb=1.17.0-r20 \
    libxdmcp=1.1.5-r15 \
    libxext=1.3.7-r4 \
    libxi=1.8.4-r0 \
    libxrender=0.9.13-r0 \
    libxtst=1.2.6-r0 \
    openjdk-25-default-jvm=25.0.5.1-r4 \
    openjdk-25-jre-headless=25.0.5.1-r4 \
    openjdk-25-jre=25.0.5.1-r4 \
    openssl-4.0-libcrypto=4.0.5_git20261222-r0 \
    openssl-provider-legacy-allowed=4.1.1-r1 \
    p11-kit-trust=0.26.6-r0 \
    p11-kit=0.26.6-r0 \
    ttf-dejavu=2.37-r11 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    wolfi-openssl-cbom=1-r0 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp

# Build variant root filesystem: the runtime one plus the JDK, Maven and busybox. busybox is installed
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
    libidn2=2.3.8-r13 \
    libjq1=1.8.2-r5 \
    libldap-2.7=2.7.2-r2 \
    libmd=1.3.0-r3 \
    libnghttp2-14=1.72.0-r0 \
    libpsl=0.23.3-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt=4.5.2-r8 \
    lmdb=0.9.35-r4 \
    maven-3.9=3.9.16-r4 \
    ncurses-terminfo-base=6.6.20261226-r0 \
    ncurses=6.6.20261226-r0 \
    netcat-openbsd=1.239-r1 \
    nghttp3=1.20.0-r0 \
    ngtcp2=1.27.1-r0 \
    oniguruma=6.9.10-r8 \
    openjdk-25=25.0.5.1-r4 \
    openssl-4.0-libssl=4.0.5_git20261222-r0 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="Java 25 build image" \
      org.opencontainers.image.description="OpenJDK 25 (LTS) JDK plus Maven and a shell (busybox), for the build stage of services that run on the java image of the same tag. Same pinned Wolfi packages, and the same JVM build, as the runtime."

# The Maven repository (~/.m2) and the Gradle wrapper's cache (~/.gradle) go to /home/nonroot.
ENV PATH=/usr/lib/jvm/default-jvm/bin:/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    JAVA_HOME=/usr/lib/jvm/default-jvm

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
CMD ["/bin/sh"]

# Run variant (default target): only the JRE, no shell, no package manager, no compiler.
FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0 AND GPL-2.0-only WITH Classpath-exception-2.0" \
      org.opencontainers.image.title="Java 25 base image" \
      org.opencontainers.image.description="Distroless, non-root OpenJDK 25 (LTS) JRE built from pinned Wolfi packages. No shell, no package manager, no compiler."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    JAVA_HOME=/usr/lib/jvm/default-jvm

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
ENTRYPOINT ["/usr/bin/java"]
