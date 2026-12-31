#!/usr/bin/env bash
# Shared helpers for the scripts in this folder. Source it, don't run it.
# Compatible with bash 3.2 (macOS) and the GitHub-hosted Ubuntu runners.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO_ROOT

# Registries. Local builds default to a registry-less name so nothing is pushed by accident.
RELEASE_REGISTRY="${RELEASE_REGISTRY:-ghcr.io/firestartr-pro/base-images}"
SNAPSHOT_REGISTRY="${SNAPSHOT_REGISTRY:-ghcr.io/firestartr-pro/base-images-snapshots}"
LOCAL_REGISTRY="${LOCAL_REGISTRY:-local/base-images}"
# This repository on GitHub, for the links written in CHANGELOG.md and README.md.
REPO_URL="${REPO_URL:-https://github.com/firestartr-pro/base-images}"

# Pinned tool versions. Every tool runs as a container (or a checksummed binary),
# so a laptop and CI run exactly the same thing.
export HADOLINT_IMAGE="hadolint/hadolint:v2.15.1"
export SHELLCHECK_IMAGE="koalaman/shellcheck:v0.11.0"
export ACTIONLINT_IMAGE="rhysd/actionlint:1.7.8"
export ZIZMOR_IMAGE="ghcr.io/zizmorcore/zizmor:1.33.1"
export DOCKLE_IMAGE="goodwithtech/dockle:v0.4.15"
export TRIVY_IMAGE="aquasec/trivy:0.76.2"
# HTTP client (busybox wget) for the smoke probes of server images (scripts/test).
export PROBE_IMAGE="busybox:1.37.0"
export CST_VERSION="v1.22.1"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*" >&2; }
warn() { printf '\033[1;33mwarning:\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

in_github() { [ "${GITHUB_ACTIONS:-}" = "true" ]; }

# GitHub annotation, or a plain line when running locally.
annotate() { # level file line title message
  local level="$1" file="$2" line="$3" title="$4" msg="$5"
  if in_github; then
    msg="${msg//'%'/'%25'}"; msg="${msg//$'\n'/'%0A'}"
    echo "::${level} file=${file},line=${line},title=${title}::${msg}"
  else
    echo "${level}: ${file}:${line}: [${title}] ${msg}"
  fi
}

# Normalise an image folder argument to "images/<name>/<version>" relative to the repo root.
image_dir() {
  local dir="${1%/}"
  dir="${dir#./}"
  case "$dir" in
    /*) dir="${dir#"$REPO_ROOT"/}" ;;
  esac
  [ -f "$REPO_ROOT/$dir/compose.yaml" ] || die "$dir is not an image folder (no compose.yaml)"
  echo "$dir"
}

# JSON description of an image folder, read from its compose.yaml:
# {dir, name, version, revision, tag, platforms[], runtime, upstream, packages[], build_packages[],
#  smoke: {port?, probes?: [{path, expect}]}, variants: [{variant, suffix, service}]}
#
# compose.yaml has a `run` service (the runtime image, tag <version>-r<revision>) and optionally a
# `build` service (same tag + "-build"). A folder with a single service named after the image is
# the older layout: runtime only.
#
# The runtime is a Wolfi package (x-wolfi.runtime) or, for a release line Wolfi doesn't maintain,
# the upstream project's own build (x-upstream: {source, line}, see scripts/upstream-lock). The
# other one is null.
image_info() {
  local dir; dir="$(image_dir "$1")"
  REGISTRY="$LOCAL_REGISTRY" docker compose -f "$REPO_ROOT/$dir/compose.yaml" config --format json 2>/dev/null |
    jq -e --arg dir "$dir" '
      .services as $s
      | (if $s.run then
           [{variant: "run", suffix: "", service: "run"}]
           + (if $s.build then [{variant: "build", suffix: "-build", service: "build"}] else [] end)
         elif ($s | length) == 1 then
           [{variant: "run", suffix: "", service: ($s | keys[0])}]
         else error("compose.yaml needs a run service (and optionally a build service)") end) as $variants
      | $s[$variants[0].service] as $run
      | ($run.image | split(":")) as $ref
      | ($ref[0] | split("/") | last) as $name
      | ($ref[1] | capture("^(?<version>[0-9][0-9A-Za-z.]*)-r(?<revision>[0-9]+)$")
          // error("image tag must be <version>-r<revision>, got \($ref[1])")) as $tag
      | if $s.build and $s.build.image != "\($run.image)-build" then
          error("the build service image must be \($run.image)-build, got \($s.build.image)")
        else . end
      | {
          dir: $dir,
          name: $name,
          version: $tag.version,
          revision: ($tag.revision | tonumber),
          tag: $ref[1],
          platforms: ($run.build.platforms // ["linux/amd64", "linux/arm64"]),
          runtime: ."x-wolfi".runtime,
          upstream: (."x-upstream" | if . then {source, line: (.line | tostring)} else null end),
          packages: (."x-wolfi".packages // error("x-wolfi.packages missing")),
          build_packages: (."x-wolfi"."build-packages" // []),
          smoke: (."x-smoke" // {}),
          variants: $variants
        }
      | if (.runtime == null) == (.upstream == null) then
          error("compose.yaml needs either x-wolfi.runtime or x-upstream")
        else . end' || die "cannot read $dir/compose.yaml"
}

# Fails unless the folder name matches the image name and version declared in compose.yaml.
check_layout() {
  local info; info="$(image_info "$1")"
  local dir name version
  dir="$(jq -r .dir <<<"$info")"; name="$(jq -r .name <<<"$info")"; version="$(jq -r .version <<<"$info")"
  [ "$dir" = "images/$name/$version" ] ||
    die "$dir must be images/$name/$version to match compose.yaml ($name:$(jq -r .tag <<<"$info"))"
}

# All image folders, sorted.
all_image_dirs() {
  (cd "$REPO_ROOT" && find images -mindepth 3 -maxdepth 3 -name compose.yaml -exec dirname {} \; | sort)
}

# True if the registry already has this reference.
ref_exists() {
  local out
  if out="$(docker buildx imagetools inspect "$1" 2>&1)"; then
    return 0
  fi
  if grep -qiE 'not found|manifest unknown|name unknown' <<<"$out"; then
    return 1
  fi
  die "cannot check $1 in the registry: $out"
}

# A pinned package line: indentation, name=version, trailing backslash. Names may start with an
# uppercase letter (Wolfi's PQC-* packages), so a line only counts inside an apk add package list
# (APK_PIN_AWK): ENV continuation lines such as "LANG=C.UTF-8 \" look the same.
PIN_LINE_RE='^([[:space:]]+)([A-Za-z0-9][A-Za-z0-9._+-]*=[^[:space:]"'"'"'\\]+)[[:space:]]*\\$'

# awk rules that set pin=1 on the lines of an apk add package list: the run of name=version lines
# right after an "apk add ... \" line. Put them first in an awk program, then test pin.
APK_PIN_AWK='
  { pin = 0 }
  inlist && /^[[:space:]]+[A-Za-z0-9][A-Za-z0-9._+-]*=[^[:space:]"\\]+[[:space:]]*\\$/ { pin = 1 }
  inlist && !pin { inlist = 0 }
  /apk add .*\\$/ { inlist = 1 }
'

# The pinned "name=version" list from a Dockerfile's apk add blocks, one per line, sorted.
# With stage names, only the pins inside those stages (FROM ... AS <stage>): the run variant is
# the rootfs stage, the build variant adds the rootfs-build stage.
dockerfile_pins() { # dockerfile [stage...]
  local file="$1"; shift
  awk -v stages=" $* " "$APK_PIN_AWK"'
    /^FROM / { stage = ($(NF-1) == "AS") ? $NF : "" }
    pin && (stages == "  " || index(stages, " " stage " ") > 0)
  ' "$file" | sed -nE "s/$PIN_LINE_RE/\\2/p" | LC_ALL=C sort
}

# Stages of a variant's root filesystem, for dockerfile_pins.
variant_stages() { # variant
  case "$1" in
    run) echo rootfs ;;
    build) echo rootfs rootfs-build ;;
    *) die "unknown variant $1" ;;
  esac
}

# The wolfi-base reference (with digest) the Dockerfile's rootfs stage builds from.
dockerfile_wolfi_base() {
  sed -nE 's/^FROM (cgr\.dev\/chainguard\/wolfi-base[^[:space:]]*) AS rootfs$/\1/p' "$1"
}

# HTTPS download that fails on HTTP errors and retries transient ones.
fetch() { curl -fsSL --proto '=https' --retry 3 --max-time 60 "$@"; }

# Releases of an upstream line (x-upstream), oldest first, as JSON: [{version, security}].
# security: the project published it as a security release.
upstream_releases() { # source line
  case "$1" in
    nodejs.org)
      fetch https://nodejs.org/dist/index.json | jq -ce --arg line "$2" '
        [.[] | {version: (.version | ltrimstr("v")), security} | select(.version | startswith($line + "."))]
        | sort_by(.version | split(".") | map(tonumber))
        | if length == 0 then error("no releases of line \($line)") else . end' ;;
    *) die "unknown x-upstream.source $1" ;;
  esac
}

# The newest security release of an upstream line after a version, or nothing. The scanners don't
# cover these runtimes: Trivy only knows the packages in the apk database.
upstream_security_fix() { # source line version
  local releases
  releases="$(upstream_releases "$1" "$2")" || return 1
  jq -r --arg v "$3" '
    def key: split(".") | map(tonumber);
    [.[] | select(.security and (.version | key) > ($v | key))] | last | .version // empty' <<<"$releases"
}

# container-structure-test binary for this machine, downloaded once and checksum-verified.
cst_bin() {
  local os arch sum bin
  os="$(uname -s | tr '[:upper:]' '[:lower:]')"
  arch="$(uname -m)"; [ "$arch" = "x86_64" ] && arch=amd64; [ "$arch" = "aarch64" ] && arch=arm64
  case "$os-$arch" in
    linux-amd64) sum=fa35e89512a8978585f76cf41397956d2e3a30c62c2ad3fb857b1597074d14ca ;;
    linux-arm64) sum=801826ed107222120eb6df8c143b7de752cfebbe3aebfeea576e7098486917c2 ;;
    darwin-amd64) sum=1ca7265ed9061785a39cda83d5a8104c769bbf432dab40a269596ea6f1a13c45 ;;
    darwin-arm64) sum=ba00172029ecec3afda7fd93a5eee7cdaef710196df7103689da3386eba56b0a ;;
    *) die "container-structure-test: unsupported platform $os-$arch" ;;
  esac
  bin="$REPO_ROOT/.tools/container-structure-test-$CST_VERSION-$os-$arch"
  if [ ! -x "$bin" ]; then
    mkdir -p "$REPO_ROOT/.tools"
    curl -fsSL -o "$bin.tmp" \
      "https://github.com/GoogleContainerTools/container-structure-test/releases/download/$CST_VERSION/container-structure-test-$os-$arch"
    echo "$sum  $bin.tmp" | shasum -a 256 -c - >/dev/null || die "container-structure-test checksum mismatch"
    chmod +x "$bin.tmp" && mv "$bin.tmp" "$bin"
  fi
  echo "$bin"
}
