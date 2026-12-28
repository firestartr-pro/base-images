# syntax=docker/dockerfile:1
#
# PHP 8.5 base image, two variants built from the same pinned Wolfi packages:
#   run    (default target) distroless, non-root PHP 8.5 with php-fpm and the common extensions:
#          no shell, no package manager. php-fpm serves FastCGI on port 9000 (put nginx in front)
#   build  the same PHP plus Composer, git and busybox, for the build stage of a service's Dockerfile
# The pinned package lists and the wolfi-base digest are managed by scripts/wolfi-lock.

# Assemble the root filesystem from Wolfi packages into an empty directory.
# The package pins in this RUN (every package, dependencies included) are generated: don't edit them
# by hand. scripts/wolfi-lock rewrites them from x-wolfi.packages in compose.yaml, and the weekly
# wolfi-update workflow runs it and opens a PR when Wolfi has newer builds.
# php-fpm's pool runs as whoever starts it (nonroot), so its user/group settings are removed: they
# only apply when it starts as root, and would log a notice on every start.
FROM cgr.dev/chainguard/wolfi-base:latest@sha256:0832f44406b8c9adac5783a829e2cae1daa7a7f32f56e61135f13151995385fc AS rootfs
ARG NONROOT_ID=65532
RUN mkdir -p /rootfs/etc/apk \
  && cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs --initdb \
    PQC-MLDSA=1-r0 \
    PQC-MLKEM=1-r0 \
    PQC-RFC-10024=1-r0 \
    PQC-SLHDSA=1-r0 \
    bzip2=1.0.8-r31 \
    ca-certificates-bundle=20261118-r0 \
    cyrus-sasl-heimdal-libs=2.1.28-r59 \
    gdbm=1.26-r10 \
    glibc-2.44-iconv-common=2.44-r39 \
    glibc-2.44-locale-posix=2.44-r39 \
    glibc-2.44=2.44-r39 \
    heimdal-libs=7.9.0-r0 \
    icu79-data-full=79.1-r3 \
    keyutils-libs=1.6.3-r42 \
    krb5-conf=1.0-r11 \
    krb5-libs=1.22.5-r0 \
    ld-linux-2.44=2.44-r39 \
    libbrotlicommon1=1.2.1-r4 \
    libbrotlidec1=1.2.1-r4 \
    libbrotlienc1=1.2.1-r4 \
    libbz2-1=1.0.8-r31 \
    libcom_err=1.47.4-r6 \
    libcrypt1-2.44=2.44-r39 \
    libcurl-openssl4=8.24.0-r0 \
    libgcc=16.2.0-r5 \
    libicu79=79.1-r3 \
    libidn2=2.3.8-r13 \
    libldap-2.7=2.7.2-r2 \
    libnghttp2-14=1.72.0-r0 \
    libpcre2-8-0=10.50-r0 \
    libpq-19=19.0-r2 \
    libpsl=0.23.3-r5 \
    libsodium=1.0.23-r1 \
    libstdc++=16.2.0-r5 \
    libunistring=1.5-r1 \
    libverto=0.3.2-r12 \
    libxcrypt=4.5.2-r8 \
    libxml2-16=2.15.4-r6 \
    libxml2=2.15.4-r6 \
    libzip=1.12.1-r1 \
    lmdb=0.9.35-r4 \
    ncurses-terminfo-base=6.6.20261226-r0 \
    ncurses=6.6.20261226-r0 \
    nghttp3=1.20.0-r0 \
    ngtcp2=1.27.1-r0 \
    oniguruma=6.9.10-r8 \
    openssl-4.0-libcrypto=4.0.5_git20261222-r0 \
    openssl-4.0-libssl=4.0.5_git20261222-r0 \
    openssl-provider-legacy-allowed=4.1.1-r1 \
    php-8.5-bcmath-config=8.5.14-r0 \
    php-8.5-bcmath=8.5.14-r0 \
    php-8.5-config=8.5.14-r0 \
    php-8.5-ctype-config=8.5.14-r0 \
    php-8.5-ctype=8.5.14-r0 \
    php-8.5-curl-config=8.5.14-r0 \
    php-8.5-curl=8.5.14-r0 \
    php-8.5-dom-config=8.5.14-r0 \
    php-8.5-dom=8.5.14-r0 \
    php-8.5-fileinfo-config=8.5.14-r0 \
    php-8.5-fileinfo=8.5.14-r0 \
    php-8.5-fpm-config=8.5.14-r0 \
    php-8.5-fpm=8.5.14-r0 \
    php-8.5-iconv-config=8.5.14-r0 \
    php-8.5-iconv=8.5.14-r0 \
    php-8.5-intl-config=8.5.14-r0 \
    php-8.5-intl=8.5.14-r0 \
    php-8.5-mbstring-config=8.5.14-r0 \
    php-8.5-mbstring=8.5.14-r0 \
    php-8.5-mysqlnd-config=8.5.14-r0 \
    php-8.5-mysqlnd=8.5.14-r0 \
    php-8.5-openssl-config=8.5.14-r0 \
    php-8.5-openssl=8.5.14-r0 \
    php-8.5-pcntl-config=8.5.14-r0 \
    php-8.5-pcntl=8.5.14-r0 \
    php-8.5-pdo-config=8.5.14-r0 \
    php-8.5-pdo=8.5.14-r0 \
    php-8.5-pdo_mysql-config=8.5.14-r0 \
    php-8.5-pdo_mysql=8.5.14-r0 \
    php-8.5-pdo_pgsql-config=8.5.14-r0 \
    php-8.5-pdo_pgsql=8.5.14-r0 \
    php-8.5-pdo_sqlite-config=8.5.14-r0 \
    php-8.5-pdo_sqlite=8.5.14-r0 \
    php-8.5-posix-config=8.5.14-r0 \
    php-8.5-posix=8.5.14-r0 \
    php-8.5-simplexml-config=8.5.14-r0 \
    php-8.5-simplexml=8.5.14-r0 \
    php-8.5-sodium-config=8.5.14-r0 \
    php-8.5-sodium=8.5.14-r0 \
    php-8.5-xml-config=8.5.14-r0 \
    php-8.5-xml=8.5.14-r0 \
    php-8.5-xmlreader-config=8.5.14-r0 \
    php-8.5-xmlreader=8.5.14-r0 \
    php-8.5-xmlwriter-config=8.5.14-r0 \
    php-8.5-xmlwriter=8.5.14-r0 \
    php-8.5-zip-config=8.5.14-r0 \
    php-8.5-zip=8.5.14-r0 \
    php-8.5=8.5.14-r0 \
    readline=8.3-r4 \
    sqlite-libs=3.55.0-r0 \
    tzdata=2026f-r1 \
    wolfi-baselayout=20230201-r31 \
    wolfi-openssl-cbom=1-r0 \
    zlib=1.4-r1 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && echo "nonroot:x:${NONROOT_ID}:${NONROOT_ID}:nonroot:/home/nonroot:/sbin/nologin" >>/rootfs/etc/passwd \
  && echo "nonroot:x:${NONROOT_ID}:" >>/rootfs/etc/group \
  && install -d -o "${NONROOT_ID}" -g "${NONROOT_ID}" -m 0750 /rootfs/home/nonroot /rootfs/app \
  && install -d -m 1777 /rootfs/tmp \
  && sed -i -e '/^user = /d' -e '/^group = /d' /rootfs/etc/php/php-fpm.d/www.conf
COPY php.ini /rootfs/etc/php/conf.d/90-base-image.ini

# Build variant root filesystem: the runtime one plus Composer (which brings git and phar) and
# busybox. busybox is installed without its install script, so its applet links (/bin/sh, ...) are
# created here.
# These pins are generated too (x-wolfi.build-packages in compose.yaml, by scripts/wolfi-lock).
FROM rootfs AS rootfs-build
RUN cp -r /etc/apk/keys /etc/apk/repositories /rootfs/etc/apk/ \
  && apk add --no-cache --no-scripts --root=/rootfs \
    busybox=1.38.0-r4 \
    composer=2.11.4-r0 \
    curl=8.24.0-r0 \
    drill=1.9.2-r4 \
    git=2.98.0-r1 \
    jq=1.8.2-r5 \
    ldns=1.9.2-r3 \
    libbsd=0.12.2-r12 \
    libexpat1=2.11.0-r0 \
    libjq1=1.8.2-r5 \
    libmd=1.3.0-r3 \
    netcat-openbsd=1.239-r1 \
    php-8.5-phar-config=8.5.14-r0 \
    php-8.5-phar=8.5.14-r0 \
  && rm -rf /rootfs/etc/apk/keys /rootfs/etc/apk/repositories /rootfs/var/cache/apk \
  && chroot /rootfs /bin/busybox --install -s

# Build variant: for the build stage of a service; runs as nonroot like the runtime.
FROM scratch AS build
ARG NONROOT_ID=65532
COPY --from=rootfs-build /rootfs/ /
LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="PHP 8.5 build image" \
      org.opencontainers.image.description="PHP 8.5 plus Composer, git and a shell (busybox), for the build stage of services that run on the php image of the same tag. Same pinned Wolfi packages and extensions as the runtime."

# Composer's cache goes to /home/nonroot/.cache/composer.
ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    COMPOSER_NO_INTERACTION=1

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
CMD ["/bin/sh"]

# Run variant (default target): PHP and php-fpm, no shell, no package manager.
FROM scratch AS run
ARG NONROOT_ID=65532
COPY --from=rootfs /rootfs/ /

LABEL org.opencontainers.image.vendor="firestartr-pro" \
      org.opencontainers.image.authors="firestartr-pro <https://github.com/firestartr-pro>" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="PHP 8.5 base image" \
      org.opencontainers.image.description="Distroless, non-root PHP 8.5 with php-fpm and the common extensions, built from pinned Wolfi packages. No shell, no package manager."

ENV PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

WORKDIR /app
USER ${NONROOT_ID}:${NONROOT_ID}
EXPOSE 9000
# php-fpm in the foreground (FastCGI on 9000, logs to stderr). No entrypoint, so other commands run
# as they are: `docker run IMAGE php artisan migrate`, Kubernetes `command: [php, bin/console, ...]`.
CMD ["/usr/bin/php-fpm"]
