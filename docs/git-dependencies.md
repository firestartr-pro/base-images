# Git in builds

The build variants of the node and python images carry `git`, so a build can install dependencies
from git URLs. The run variants don't have it.

## npm needs `allow-git`

npm 12 refuses git dependencies unless you allow them, and fails with `EALLOWGIT`. Add this to an
`.npmrc` next to your `package.json`:

```ini
allow-git=root
```

`root` allows only the git dependencies listed in your own `package.json`, not those of your
dependencies (`allow-git=all` allows those too). Copy the file **before** `npm ci`:

```dockerfile
COPY --chown=65532:65532 package.json package-lock.json .npmrc ./
RUN npm ci --no-audit --no-fund
```

The [`node` and `spa` templates](../templates/README.md) copy it if it exists. Don't write a token
in `.npmrc`: the node template ships all of your source in the image, that file included. See
[Tokens](#tokens-for-private-packages) for what to do instead.

yarn 1, pip and the npm 11 of the node 24 image need no setting.

## HTTPS only, no ssh

The images have no `ssh` client, so `git+ssh://` URLs fail in pip. Use `git+https://`. If you can't
change the URL (a dependency of a dependency, say), have git rewrite it in the build stage, before
installing:

```dockerfile
RUN git config --global url."https://github.com/".insteadOf ssh://git@github.com/
```

## Tokens for private packages

Pass the token as a BuildKit **secret**. It exists only while that `RUN` runs, and doesn't end up in
any layer or in the image history. With `required=true` the build stops if you forget to pass it.

**Don't use `ARG` or `ENV`.** Their values are saved in the history of the build stage, and `ENV` in
the final stage is readable by anyone who can pull the image.

The templates don't mount secrets. To use one, copy the template into your repository and change its
`npm ci` line as shown here.

### A private npm registry

**As an environment variable (recommended).** `.npmrc` only names the variable, so you can commit it:

```ini
@myorg:registry=https://npm.pkg.github.com/
//npm.pkg.github.com/:_authToken=${NPM_TOKEN}
```

```dockerfile
RUN --mount=type=secret,id=NPM_TOKEN,env=NPM_TOKEN,required=true \
  npm ci --no-audit --no-fund
```

```bash
export NPM_TOKEN=...      # from your secret store or CI secret
docker buildx build --secret id=NPM_TOKEN .
```

**As a file.** If you already have an `.npmrc` with the token in it (in your home directory, say),
mount it as the user's `.npmrc` instead of copying it into your source:

```dockerfile
RUN --mount=type=secret,id=npmrc,target=/home/nonroot/.npmrc,uid=65532,required=true \
  npm ci --no-audit --no-fund
```

```bash
docker buildx build --secret id=npmrc,src=$HOME/.npmrc .
```

npm reads both files, so settings such as `allow-git=root` can stay in your project's `.npmrc`.

### A private git repository

Have git add the token to the URL, only for that command. It works for npm and pip, and the token
isn't written to `package-lock.json`:

```dockerfile
RUN --mount=type=secret,id=GIT_TOKEN,env=GIT_TOKEN,required=true \
  GIT_CONFIG_COUNT=1 \
  GIT_CONFIG_KEY_0="url.https://x-access-token:${GIT_TOKEN}@github.com/.insteadOf" \
  GIT_CONFIG_VALUE_0="https://github.com/" \
  npm ci --no-audit --no-fund
```

Don't use `git config --global` for this: it writes the token to a file in the build stage.

## Git in the run image

If your app calls `git` while it runs, copy it from the build variant, with the libraries the run
image lacks. Use the same tag in all three `FROM`/`--from`. For python, change `node` to `python`:

```dockerfile
FROM ghcr.io/firestartr-pro/base-images/node:26.15.1-r<N>-build AS git
COPY --from=ghcr.io/firestartr-pro/base-images/node:26.15.1-r<N> / /run-image/
USER 0
RUN mkdir -p /add/usr/bin /add/usr/libexec /add/usr/share \
  && cp -a /usr/bin/git /add/usr/bin/ \
  && cp -a /usr/libexec/git-core /add/usr/libexec/ \
  && cp -a /usr/share/git-core /add/usr/share/ \
  && for bin in /usr/bin/git /usr/libexec/git-core/git-remote-http; do \
       /lib/ld-linux-*.so.* --list "$bin"; \
     done | awk '$2 == "=>" { print $3 }' | sort -u | while read -r lib; do \
       [ -e "/run-image$lib" ] || install -D -m 755 "$lib" "/add$lib"; \
     done

FROM ghcr.io/firestartr-pro/base-images/node:26.15.1-r<N>
COPY --from=git /add/ /
```

- It adds about 24 MB.
- `clone`, `fetch` and `checkout` over HTTPS work. The git commands that are shell scripts, such as
  `git submodule`, don't: the run image has no shell.
- Scanners such as Trivy don't list copied files as packages, so they won't report CVEs in this
  git. Rebuild on each new base image release to get its fixes.
