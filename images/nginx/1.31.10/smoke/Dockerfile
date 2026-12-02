# Smoke app (scripts/test): a static site on the image under test, with its default configuration.
# The images come from scripts/test (local, snapshot or release candidate tags), as build args.
# hadolint global ignore=DL3006,DL3026
ARG RUN_IMAGE

FROM ${RUN_IMAGE}
COPY index.html style.css /usr/share/nginx/html/
