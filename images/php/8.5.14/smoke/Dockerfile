# Smoke app (scripts/test): a PHP script that starts php-fpm and sends it FastCGI requests.
# The images come from scripts/test (local, snapshot or release candidate tags), as build args.
# hadolint global ignore=DL3006,DL3026
ARG RUN_IMAGE

FROM ${RUN_IMAGE}
COPY smoke-test.php app.php /smoke/
CMD ["/usr/bin/php", "/smoke/smoke-test.php"]
