# Retro Arcade: every image family in one app

A small arcade (players, scores, leaderboards, reviews and a live feed) where each service is
written in a different language and built from this repository's Dockerfile template for it, on
the released base images. It's an example of using the images and templates, and the integration
test CI runs after every release.

```
browser ─▶ web (spa: built with node, served by nginx) ─▶ /api ─▶ gateway (go)
                                                                    ├─▶ players   python · FastAPI · SQLite
                                                                    ├─▶ scores    java · Jackson · JSON lines ─▶ validator (rust)
                                                                    ├─▶ reviews   nginx + php-fpm · SQLite
                                                                    └─▶ events    node · server-sent events
scores and reviews check the player with players and publish to events; the browser follows events live.
```

| Service | Folder | Image family | Template | What it shows |
|---|---|---|---|---|
| `web` | [`web/`](web/) | node (build) + nginx | [`spa`](../../templates/spa/Dockerfile) | Vite + TypeScript build, own `NGINX_CONF` proxying `/api`, unbuffered for server-sent events |
| `gateway` | [`gateway/`](gateway/) | go | [`go`](../../templates/go/Dockerfile) | static binary on a 5 MB image; routes `/api/*`, aggregates `/api/health` |
| `players` | [`players/`](players/) | python | [`python`](../../templates/python/Dockerfile) | FastAPI from PyPI wheels, SQLite on a volume (`WRITABLE_DIRS=/data`) |
| `scores` | [`scores/`](scores/) | java | [`java`](../../templates/java/Dockerfile) | Maven with a dependency, shaded jar, virtual threads, JDK HTTP client |
| `validator` | [`validator/`](validator/) | rust | [`rust`](../../templates/rust/Dockerfile) | std-only binary, a `build.rs`, glibc runtime |
| `reviews` + `reviews-web` | [`reviews/`](reviews/) | php + nginx | [`php`](../../templates/php/Dockerfile) (both targets) | Composer autoloader, PDO SQLite, curl; php-fpm and its nginx in one network namespace, like a pod |
| `events` | [`events/`](events/) | node | [`node`](../../templates/node/Dockerfile) | no dependencies, server-sent events |
| `report` + `tests` | [`tests/`](tests/) | python | [`python`](../../templates/python/Dockerfile) | the integration tests (standard library only): `report` runs them and serves the results page, `tests` runs them once in the terminal |

Every container runs the way production should: nonroot, read-only root filesystem, no
capabilities, no privilege escalation, `/tmp` as a tmpfs, state on named volumes. The images have
no shell and no curl, so every healthcheck uses the service's own runtime (`python3 -c`,
`node -e`, `php -r`, a `HealthCheck` class in the jar, a `-healthcheck` flag in the binaries).

## Run it

```bash
docker login ghcr.io                     # the base images are private to the org
cd examples/arcade
docker compose up --build --wait         # the arcade: http://localhost:8090
                                         # its integration checks: http://localhost:8091
docker compose down -v
```

`compose.yaml` uses the most floating tag of every image (`python:3`, `node:26`, `go:1`,
`rust:1`, `java:25`, `php:8`, `nginx:1`), so a build gets the newest release of each one: pass
`--pull` to `docker compose build`, or Docker reuses the copies it already has. `ARCADE_PORT`
and `ARCADE_REPORT_PORT` change the ports.

The **results page** (the `report` service, http://localhost:8091) runs the integration suite as
soon as the site answers and shows every check: its group, name, description, status, time and,
when it fails, the error. It also lists the runtime each service reports. **Run again** re-runs the
suite against the running stack; `/results.json` has the same data for scripts.

## Test it

```bash
examples/arcade/test             # build (--pull), start, test, check, restart, test again, clean up
examples/arcade/test --keep      # leave the stack running afterwards
examples/arcade/test --no-pull   # use the base images Docker already has
```

1. **Integration tests** ([`tests/test_arcade.py`](tests/test_arcade.py)), run from a container
   on the compose network against the site's nginx, so every request crosses the whole stack
   (and by the `report` service, whose run must pass too):
   - the site: client-side routes, cache headers, `/healthz`;
   - `/api/health`: every service up, each reporting its runtime;
   - players, scores and reviews: the happy path and the errors (duplicates, invalid input,
     unknown players, scores the validator rejects);
   - the live feed: a score and a review reach a browser-style event stream through nginx, the
     gateway and node.
2. **Hardening:** every container runs as `65532:65532`, read-only, with all capabilities dropped,
   `no-new-privileges`, and no `/bin/sh` in its image.
3. **Persistence:** players, scores and reviews restart, and the data written by the first run is
   still there.
4. **Runtimes:** the version each service reports, i.e. the release of each image that ran.

CI runs the same script after every successful release
([`.github/workflows/example.yml`](../../.github/workflows/example.yml)), and on demand
(*Run workflow*). The run's summary has the runtimes and every check with its description and
status.
