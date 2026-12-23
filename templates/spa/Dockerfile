# Dockerfile template: a single-page app (Vite, React, Vue, Angular, ...) served by nginx.
# Built with the node build variant (shell + npm); the static files are served by the distroless
# nginx base image (no shell, no Node, nonroot, port 8080). Docs: templates/README.md.
#
# Two ways to use the same file ("your source" is the folder with your code):
#   - copied into your repository:   docker build .
#   - built from this repository, your source passed as the named context "source":
#       docker buildx build --build-context source=. \
#         https://github.com/firestartr-pro/base-images.git#<ref>:templates/spa
#
# Build args:
#   BASE_TAG        node build image tag (default 26, the newest 26.x); pin a release such as 26.13.1-r6
#   SERVER_TAG      nginx image tag (default 1.31, the newest 1.31.x); pin a release such as 1.31.9-r0
#   BASE_REGISTRY   where the base images live
#   BUILD_SCRIPT    package.json script that builds the site (default build)
#   DIST            the folder it writes, relative to the root of your source (default dist)
#   NGINX_CONF      your own nginx server configuration, relative to the root of your source
#                   (default: the built-in one below)
#
# Your source needs package.json and package-lock.json; an .npmrc is used if there is one.
# The built-in configuration serves the
# site on 8080 with client-side routing (unknown paths get index.html), caches /assets/ (hashed
# file names) for a year and never caches the rest, and answers /healthz. There is no backend
# proxy: route /api to your API at the ingress, or set NGINX_CONF to a configuration that proxies
# it (nginx can't read environment variables, so use the API's stable service name).

# The base registry is a build arg, which hadolint can't resolve to check it against an allow-list.
# hadolint global ignore=DL3026
ARG BASE_REGISTRY=ghcr.io/firestartr-pro/base-images
ARG BASE_TAG=26
ARG SERVER_TAG=1.31

# Stage "source": your source, which the stages below read with `COPY --from=source`. It only copies
# the build context. Copied into your repository, that is your source. Built from this repository,
# `--build-context source=<folder>` replaces the stage with your folder and the stage never runs.
FROM scratch AS source
COPY . /

# Dependencies, the build, then the site and its nginx configuration staged in /tmp/out.
FROM ${BASE_REGISTRY}/node:${BASE_TAG}-build AS build
WORKDIR /app
# .npmrc is optional: the wildcard lets the build go on without one.
COPY --from=source --chown=65532:65532 package.json package-lock.json .npmrc* ./
RUN npm ci --no-audit --no-fund
COPY --from=source --chown=65532:65532 . ./
ARG BUILD_SCRIPT=build
ARG DIST=dist
ARG NGINX_CONF=""
# The $uri in the configuration is nginx's, not the shell's.
# hadolint ignore=SC2016
RUN npm run "${BUILD_SCRIPT}" \
  && test -f "${DIST}/index.html" || { echo "no ${DIST}/index.html after npm run ${BUILD_SCRIPT}: set DIST" >&2; exit 1; } \
  && mkdir -p /tmp/out/site \
  && cp -R "${DIST}/." /tmp/out/site/ \
  && if [ -n "${NGINX_CONF}" ]; then cp "${NGINX_CONF}" /tmp/out/default.conf; \
     else printf '%s\n' \
       'server {' \
       '    listen 8080;' \
       '    server_name _;' \
       '    root /usr/share/nginx/html;' \
       '    index index.html;' \
       '' \
       '    location = /healthz {' \
       '        access_log off;' \
       '        default_type text/plain;' \
       '        return 200 "ok\n";' \
       '    }' \
       '' \
       '    # Build output with a content hash in its name: never changes, cache it for a year.' \
       '    location /assets/ {' \
       '        try_files $uri =404;' \
       '        add_header Cache-Control "public, max-age=31536000, immutable";' \
       '    }' \
       '' \
       '    # The rest: the file if it exists, else index.html (client-side routes). Not cached, so' \
       '    # a deploy is picked up on the next load.' \
       '    location / {' \
       '        try_files $uri $uri/ /index.html;' \
       '        add_header Cache-Control "no-cache";' \
       '    }' \
       '}' >/tmp/out/default.conf; fi

# Runtime: the site and its configuration, owned by root so nginx (nonroot) can read but not change them.
FROM ${BASE_REGISTRY}/nginx:${SERVER_TAG}
COPY --from=build --chown=0:0 /tmp/out/site/ /usr/share/nginx/html/
COPY --from=build --chown=0:0 /tmp/out/default.conf /etc/nginx/conf.d/default.conf
