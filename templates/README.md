# Dockerfile templates

> **On this page:** [use a template](#three-ways-to-use-a-template) · [private repository](#if-this-repository-is-private) ·
> [build args](#build-args) · [run it](#running-the-image) · [what ends up in the image](#what-ends-up-in-the-image)

Ready-made Dockerfiles for running an app on these base images, one per image (`templates/<image>/`
for `images/<image>/`). Each template installs your dependencies or compiles your app with a
**build** variant (shell, package manager or toolchain) and runs the result on a **run** image of
the same release. The result has no shell or package
manager, runs as nonroot, keeps your files owned by root (the app can't change them) and is ready
for a read-only root filesystem.

In this page, **your source** is the folder with your code, usually your repository's root. The
interpreted languages (python, node, php) copy it into `/app`; the others copy only what they
build from it (a binary, a jar, a static site).

| Template | For | Your source needs | Default command |
|---|---|---|---|
| [`python`](python/Dockerfile) | any Python app | `requirements.txt` | none: pass one (`-m myapp`) |
| [`node`](node/Dockerfile) | any Node.js app, with an optional build step (Vite, tsc, ...) | `package.json` and `package-lock.json` | `node .` (runs `package.json` `main`) |
| [`go`](go/Dockerfile) | any Go app (one main package) | `go.mod` (and `go.sum`) | the binary, `/app/app`; the command is its arguments |
| [`rust`](rust/Dockerfile) | any Rust app (one binary, or `BIN`) | `Cargo.toml` and `Cargo.lock` | the binary, `/app/app`; the command is its arguments |
| [`java`](java/Dockerfile) | a runnable (fat) jar: Spring Boot, Quarkus, plain Java | `pom.xml`, or `gradlew` | `java -XX:MaxRAMPercentage=75 -jar /app/app.jar` |
| [`php`](php/Dockerfile) | a PHP app with a front controller (Laravel, Symfony, ...) | `composer.json` (and `composer.lock`), a `public/` folder | `php-fpm` (FastCGI, 9000); target `web`: nginx in front (8080) |
| [`spa`](spa/Dockerfile) | a single-page app (Vite, React, Vue, Angular, ...) | `package.json` and `package-lock.json`, a build writing `dist/` | nginx serving the site (8080) |

They're plain Dockerfiles that work with any Docker tool. If your app doesn't fit, copy the
template and edit it: it is a normal Dockerfile, not a framework.

**Adding an image?** Add its template here too (`templates/<image>/Dockerfile`, listed in the table
above), reusing the [reserved build args](#build-args). `scripts/lint --all` runs hadolint on
every template.

## Three ways to use a template

**1. Copy it into your repository.** This works everywhere (`docker build`, any CI, any
build service) and keeps the Dockerfile reviewable next to your code:

```bash
curl -fsSLo Dockerfile https://raw.githubusercontent.com/firestartr-pro/base-images/main/templates/python/Dockerfile
docker build --build-arg BASE_TAG=3.15.2-r0 -t myapp .
```

**2. Build straight from this repository**, without a copy. The template folder is the build
context (a git URL) and your source is passed as the named context `source`:

```bash
docker buildx build -t myapp \
  --build-context source=. \
  --build-arg BASE_TAG=3.15.2-r0 \
  "https://github.com/firestartr-pro/base-images.git#main:templates/python"
```

**3. The same with Docker Compose**, so `docker compose build` (and any tool that builds from
a compose file) does it for you:

```yaml
services:
  api:
    build:
      context: https://github.com/firestartr-pro/base-images.git#main:templates/python
      additional_contexts:
        source: .                  # your source
      args:
        BASE_TAG: 3.15.2-r0
        WRITABLE_DIRS: /data
    command: ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
    read_only: true
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    volumes: ["data:/data"]
volumes:
  data:
```

In the git URL, `#<ref>:<folder>` picks the version and the template. `main` is fine for a
try, but **pin a commit SHA** (`#4f2c1e9...:templates/python`) for builds you depend on, so a
template change only reaches you when you bump it.

### How one file works both ways

The template reads your source from a stage named `source` (`COPY --from=source ...`), which
only copies the build context:

- **Copied into your repository:** the build context is your repository, so that stage holds
  your source.
- **Built from this repository:** the build context is the template folder, and
  `--build-context source=.` (Compose: `additional_contexts`) **replaces** the stage with your
  folder, so the stage never runs.

### If this repository is private

Ways 2 and 3 clone this repository inside BuildKit, so when it isn't public (your org's own copy
of these images, say) BuildKit needs credentials. Way 1 (a copied Dockerfile) needs none. Both
forms below go in the same `compose.yaml`, with no wrapper script.

**A token (HTTPS).** Declare the token as a build secret and Compose passes it to BuildKit as the
credential for the git clone. Anyone who can read the repository will do: a personal token, or in
CI a GitHub App token scoped to this repository with `contents: read`:

```yaml
services:
  myapp:
    build:
      context: https://github.com/firestartr-pro/base-images.git#<commit-sha>:templates/python
      additional_contexts:
        source: .
      args:
        BASE_TAG: 3.15.2-r0
      secrets:
        - GIT_AUTH_TOKEN
    command: ["-m", "myapp"]

secrets:
  GIT_AUTH_TOKEN:
    environment: GIT_AUTH_TOKEN     # read from your shell, never written to the image
```

```bash
export GIT_AUTH_TOKEN=$(gh auth token)      # or any token that can read the repository
docker compose build
```

Without the token the build fails at the clone (`git ... exit status 128`). Without Compose, the
same secret is `docker buildx build --secret id=GIT_AUTH_TOKEN,env=GIT_AUTH_TOKEN ...`. The secret
is only mounted while BuildKit clones; it doesn't end up in any layer or in the image history.
For a host other than `github.com`, name the secret `GIT_AUTH_TOKEN.<host>`.

**An SSH key.** Use the SSH form of the URL and forward your agent. Any key GitHub accepts for the
repository works; which one to register depends on where the build runs:

- a **deploy key** on the repository (repo *Settings → Deploy keys*, read-only): it reads only this
  repository and isn't tied to a person. Best for CI and build machines.
- a key on **your GitHub profile** (*Settings → SSH and GPG keys*): it acts as you, so it reads
  everything you can. Fine for your laptop; if your org enforces SAML SSO, authorize the key for it.

```yaml
services:
  myapp:
    build:
      context: git@github.com:firestartr-pro/base-images.git#<commit-sha>:templates/python
      additional_contexts:
        source: .
      args:
        BASE_TAG: 3.15.2-r0
      ssh:
        - default
    command: ["-m", "myapp"]
```

This needs a running `ssh-agent` holding that key: check with `ssh-add -l` (an empty agent fails
at the clone). It's the same mechanism as `docker buildx build --ssh default`. BuildKit does the
clone, so `github.com` doesn't need to be in your `known_hosts`.

Pin a commit SHA in the URL, as in the examples. The base images themselves are private too, so
`docker login ghcr.io` (or your registry) must work on the machine that builds.

## Build args

**Reserved names.** The same name means the same thing in every template, so switching template
(or running several of them from one `compose.yaml`) doesn't mean learning new arg names. A new
template must reuse these, not invent its own.

| Arg | Templates | Default | Meaning |
|---|---|---|---|
| `BASE_TAG` | all | `3.15` (python), `26` (node, spa; `24` also works), `1.27` (go), `1.100` (rust), `25` (java), `8.5` (php) | Tag of the language image the app builds and runs on. For `spa`, the node image that builds the site. |
| `SERVER_TAG` | spa, php (`web` target) | `1.31` | Tag of the web server image (`nginx`) that serves the site, or sits in front of php-fpm. |
| `BASE_REGISTRY` | all | `ghcr.io/firestartr-pro/base-images` | Where the base images live, e.g. a mirror. |
| `BUILD_SCRIPT` | node, spa | `build` | The `package.json` script run after `npm ci`. node: skipped if the script doesn't exist or the arg is empty. |
| `WRITABLE_DIRS` | all but spa | empty | Space-separated top-level directories (`/data /cache`) created empty and owned by the nonroot user. The runtime has no shell to create them. |

**Pin the tags for reproducible builds.** The defaults are floating: they follow the newest release
of that line, and Docker may reuse an older local copy, so build with `--pull` (Compose:
`pull: true`). Pin a release (`BASE_TAG=3.15.2-r0`, `SERVER_TAG=1.31.10-r0`) and the build never
changes under you.

**Template-specific args** (names that only make sense for one language):

| Arg | Template | Default | |
|---|---|---|---|
| `REQUIREMENTS` | python | `requirements.txt` | The requirements file, relative to the root of your source. |
| `PACKAGE` | go | `.` | The main package to build (`./cmd/server`). |
| `BIN` | rust | the only binary | The binary to build, if your crate has more than one. |
| `BUILD_COMMAND` | java | Maven or Gradle wrapper | How to build the jar. Default: `./mvnw` or `mvn` `-DskipTests package` if there's a `pom.xml`, else `./gradlew assemble`. |
| `JAR` | java | the only runnable jar | The jar to run (`target/app.jar`), if the build makes more than one. |
| `DIST` | spa | `dist` | The folder the build writes. |
| `NGINX_CONF` | spa | built in | Your own nginx server configuration, relative to the root of your source. |
| `DOCROOT` | php | `public` | The public folder, with the front controller `index.php`. |
| `FPM_ADDRESS` | php (`web`) | `127.0.0.1:9000` | Where nginx reaches php-fpm. The default is both containers in one pod. |

## Running the image

- **Command:** pass it at run time: `docker run myapp -m myapp`, Compose `command:`,
  Kubernetes `args:`. The entrypoint is `python3` from the virtualenv (python), `node` (node),
  your binary (go, rust), `java` (java) or `nginx` (spa), so the command is only its arguments.
  php has no entrypoint: its command is `php-fpm`, and `php artisan ...` replaces it.
- **Ports:** your app's own (go, rust, java, python, node), 9000 for php-fpm and 8080 for nginx
  (spa, php `web`). Use ports of 1024 or above: lower ones need the `NET_BIND_SERVICE` capability on
  most runtimes, and the hardened run drops every capability.
- **Writes:** the root filesystem can be read-only (`--read-only`, Kubernetes
  `readOnlyRootFilesystem: true`). Mount a volume (or an `emptyDir`) on each directory in
  `WRITABLE_DIRS`. A named Docker volume inherits the nonroot owner from the image.
- **Hardened run:** `--read-only --cap-drop ALL --security-opt no-new-privileges`, and in
  Kubernetes the `securityContext` shown in each image's README.

## What ends up in the image

The interpreted languages copy everything in your source into `/app`, and every template copies
it into its build stage, so add a `.dockerignore` to your source. It applies in all three ways:

```
.git
.venv
__pycache__
node_modules
dist
target
vendor
tests
*.db
```

> **Not every builder applies `.dockerignore`.** Docker, Buildx and Compose do. Firestartr's
> `build_images` (Dagger) currently doesn't: everything in the repository, `.git` included, ends up
> in `/app`. Until it does, keep that in mind for anything you wouldn't ship in the image.

- **python:** your source in `/app`, the virtualenv in `/app/.venv` (on `PATH`). The build
  image has no compiler, so dependencies must install from wheels (built for glibc). Only the
  `REQUIREMENTS` file is copied before `pip install`, so it can't `-r` another file.
- **node:** `/app` after `npm ci`, the build script and `npm prune --omit=dev`, so it holds your
  source, the build output and the production dependencies. `NODE_ENV=production` is set by the
  run image. An `.npmrc` in your source is used by `npm ci` (git dependencies need
  `allow-git=root` in it: [Git in builds](../docs/git-dependencies.md)). It ends up in `/app` too, so
  don't write tokens in it: use a [build secret](../docs/git-dependencies.md#tokens-for-private-packages).
- **go:** only the binary, `/app/app`, built with `CGO_ENABLED=0` (the run image has no libc) and
  the pinned toolchain (`GOTOOLCHAIN=local`: a newer `go` line in `go.mod` fails the build instead
  of downloading another toolchain). Modules are downloaded in their own layer, cached until
  `go.mod`/`go.sum` change.
- **rust:** only the binary, `/app/app`, dynamically linked against the glibc both images share.
  The run image has no OpenSSL: use rustls (`reqwest`'s `rustls-tls` feature, for example). Each
  build compiles your dependencies again; for big crates, copy the template and add a
  dependencies layer or a BuildKit cache mount.
- **java:** only the jar, `/app/app.jar`. Tests are skipped in the image build (run them in CI).
  The JVM is container-aware, and `MaxRAMPercentage=75` sizes the heap from the container's memory
  limit. The JRE has no compiler and no `jshell`.
- **php:** `/app` after `composer install --no-dev --optimize-autoloader` (your Composer scripts
  run). The `web` target holds only the `DOCROOT` folder (at the same path as in the php image,
  `/app/public`) and a server configuration that serves its static files, sends the rest to
  `index.php` on php-fpm and denies dotfiles. Run both in one pod (or Compose `network_mode: service:<php>`). Laravel's `storage/` and
  `bootstrap/cache/` need a volume.
- **spa:** only the built site, in `/usr/share/nginx/html`, plus its server configuration:
  client-side routing (unknown paths get `index.html`), `/assets/` (hashed names) cached for a
  year, the rest `no-cache`, and `/healthz`. No API proxy: route `/api` at your ingress, or pass
  your own `NGINX_CONF`.

## Images and access

If this repository is private, so are its images: `docker login ghcr.io` with a token that has
`read:packages`. Building from a private copy of this repository (ways 2 and 3)
also needs git credentials in BuildKit: see [If this repository is private](#if-this-repository-is-private).
Copying the template (way 1) avoids that.
