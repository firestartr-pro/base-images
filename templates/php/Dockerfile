# Dockerfile template: a PHP app (Laravel, Symfony, ...) on the hardened php base images.
# Dependencies are installed with the build variant (shell + Composer); the app runs on the
# distroless php-fpm of the run variant of the same tag (no shell, no Composer, nonroot).
# php-fpm speaks FastCGI, not HTTP: the "web" target builds the nginx in front of it from the same
# source. Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code; it ends up in /app):
#   - copied into your repository:   docker build .              (php-fpm)
#                                    docker build --target web . (nginx)
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. [--target web] \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/php
#
# Build args:
#   BASE_TAG        php image tag (default 8.5, the newest 8.5.x); pin a release such as 8.5.12-r0
#   SERVER_TAG      nginx image tag for the web target (default 1.31, the newest 1.31.x); pin a release such as 1.31.9-r0
#   BASE_REGISTRY   where the base images live
#   DOCROOT         the public folder, relative to the root of your source (default public)
#   FPM_ADDRESS     where nginx reaches php-fpm (default 127.0.0.1:9000: both containers in one pod)
#   WRITABLE_DIRS   space-separated absolute top-level directories (e.g. "/data") created empty and
#                   owned by the nonroot user; the runtime has no shell to create them
#
# Your source needs composer.json (and composer.lock). php-fpm listens on 9000; nginx (web) on 8080,
# serving DOCROOT's static files and sending the rest to DOCROOT/index.php. Paths the app writes
# (Laravel's storage/ and bootstrap/cache/) need a volume (emptyDir) mounted there.

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=8.5
ARG SERVER_TAG=1.31

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# Dependencies (cached until composer.json/composer.lock change), the optimized autoloader and the
# Composer scripts with the whole source, then the web target's nginx configuration and the
# WRITABLE_DIRS staged in /tmp (the runtime has no shell to create them).
FROM ${BASE_REGISTRY}/php:${BASE_TAG}-build AS build
WORKDIR /app
COPY --from=source --chown=65532:65532 composer.json composer.loc[k] ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist
COPY --from=source --chown=65532:65532 . ./
RUN composer install --no-dev --optimize-autoloader --prefer-dist
ARG DOCROOT=public
ARG FPM_ADDRESS=127.0.0.1:9000
# The $uri (and the other $...) in the configuration are nginx's, not the shell's.
# hadolint ignore=SC2016
RUN test -d "${DOCROOT}" || { echo "no ${DOCROOT}/ in your source: set DOCROOT" >&2; exit 1; } \
  && printf '%s\n' \
       'server {' \
       '    listen 8080;' \
       '    server_name _;' \
       "    root /app/${DOCROOT};" \
       '    index index.php index.html;' \
       '' \
       '    location = /healthz {' \
       '        access_log off;' \
       '        default_type text/plain;' \
       '        return 200 "ok\n";' \
       '    }' \
       '' \
       '    # Static files directly; anything else goes to the front controller.' \
       '    location / {' \
       '        try_files $uri $uri/ /index.php$is_args$args;' \
       '    }' \
       '' \
       '    location ~ \.php$ {' \
       '        try_files $uri =404;' \
       "        fastcgi_pass ${FPM_ADDRESS};" \
       '        include fastcgi_params;' \
       '        fastcgi_param SCRIPT_FILENAME $document_root$fastcgi_script_name;' \
       '    }' \
       '' \
       '    location ~ /\. {' \
       '        deny all;' \
       '    }' \
       '}' >/tmp/web.conf
ARG WRITABLE_DIRS=""
RUN mkdir /tmp/dirs \
  && for dir in ${WRITABLE_DIRS}; do \
       case "$dir" in \
         /*/* | /) echo "WRITABLE_DIRS: $dir must be an absolute top-level directory, like /data" >&2; exit 1 ;; \
         /*) mkdir "/tmp/dirs$dir" ;; \
         *) echo "WRITABLE_DIRS: $dir must be absolute, like /data" >&2; exit 1 ;; \
       esac; \
     done

# Target "web": nginx with DOCROOT (same path as in php-fpm, which runs the .php files) in front of
# php-fpm. Owned by root.
FROM ${BASE_REGISTRY}/nginx:${SERVER_TAG} AS web
ARG DOCROOT=public
COPY --from=build --chown=0:0 /app/${DOCROOT} /app/${DOCROOT}
COPY --from=build --chown=0:0 /tmp/web.conf /etc/nginx/conf.d/default.conf

# Runtime (default target): php-fpm with your app and its dependencies, owned by root so the app
# cannot change them.
FROM ${BASE_REGISTRY}/php:${BASE_TAG}
COPY --from=build --chown=0:0 /app /app
COPY --from=build --chown=65532:65532 /tmp/dirs/ /
