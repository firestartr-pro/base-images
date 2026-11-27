#!/usr/bin/env python3
"""Release bookkeeping for this base-images repository (stdlib only).

Subcommands:
  notes          extract the release notes from a PR description
  image-notes    the release notes of one image: the run's notes, or "First release." for an
                 image version with no earlier release and no PR notes
  pr-comment     render the PR comment (images to release, snapshots, checks, notes preview)
  release-body   render the body of a GitHub Release
  changelog      prepend a release entry to an image's CHANGELOG.md
  floating-tags  which floating tags (<version>, <minor>, <major>) a release should move
  readme-table   regenerate the images table in README.md
  latest         the releases shown in the README table (newest patch+revision per minor), as JSON
  image-size     compressed size per platform of an image reference

Releases are identified by their git tag: <image>@<version>-r<revision>, e.g. python@3.15.2-r0.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TAG_RE = re.compile(r"^(?P<name>[a-z0-9-]+)@(?P<version>[0-9][0-9A-Za-z.]*)-r(?P<revision>[0-9]+)$")
COMMENT_MARKER = "<!-- base-images:pr-comment -->"
TABLE_START = "<!-- images-table:start -->"
TABLE_END = "<!-- images-table:end -->"


# --- helpers -----------------------------------------------------------------------------

def parse_tag(tag):
    m = TAG_RE.match(tag)
    if not m:
        return None
    return m["name"], m["version"], int(m["revision"])


def version_key(version):
    return tuple(int(p) if p.isdigit() else p for p in re.split(r"[.]", version))


def minor_of(version):
    return ".".join(version.split(".")[:2])


def major_of(version):
    return version.split(".")[0]


def release_key(tag):
    name, version, revision = parse_tag(tag)
    return version_key(version), revision


def load_releases(path):
    """GitHub releases (REST API objects) whose tag is an image release."""
    releases = json.loads(Path(path).read_text())
    return [r for r in releases if parse_tag(r["tag_name"]) and not r.get("draft")]


def extract_notes(body):
    """The '## Release notes' section of a PR description, or the whole description.

    The section ends at the next H1/H2 heading or at a '---' line, so a trailer after a
    '---' (sign-offs, tool footers) is not released."""
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S).replace("\r\n", "\n")
    m = re.search(r"^##+\s*Release notes\s*$(.*?)(?=^#{1,2}\s|^-{3,}\s*$|\Z)", body, flags=re.M | re.S | re.I)
    notes = (m.group(1) if m else body).strip()
    return notes or "_No release notes were written in the pull request description._"


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def imagetools_raw(ref):
    out = subprocess.run(
        ["docker", "buildx", "imagetools", "inspect", "--raw", ref],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def image_size(ref):
    """{platform: compressed bytes} for a multi-platform image (attestations excluded)."""
    index = imagetools_raw(ref)
    repo = ref.split("@")[0].rsplit(":", 1)[0] if "@" not in ref else ref.split("@")[0]
    sizes = {}
    for m in index.get("manifests", []):
        p = m.get("platform", {})
        if p.get("os") in (None, "unknown"):
            continue
        manifest = imagetools_raw(f"{repo}@{m['digest']}")
        platform = f"{p['os']}/{p['architecture']}" + (f"/{p['variant']}" if p.get("variant") else "")
        sizes[platform] = manifest["config"]["size"] + sum(layer["size"] for layer in manifest["layers"])
    return sizes


# --- subcommands -------------------------------------------------------------------------

def cmd_notes(args):
    print(extract_notes(Path(args.body_file).read_text()))


def cmd_image_notes(args):
    name, version, _ = parse_tag(args.tag)
    earlier = [r for r in load_releases(args.releases) if parse_tag(r["tag_name"])[:2] == (name, version)]
    if not args.pr and not earlier:
        print("- First release.")
    else:
        print(Path(args.notes_file).read_text().rstrip("\n"))


def cmd_pr_comment(args):
    plan = json.loads(Path(args.plan).read_text())
    reports = []
    if args.reports and Path(args.reports).is_dir():
        for f in sorted(Path(args.reports).rglob("*.json")):
            data = json.loads(f.read_text())
            if isinstance(data, dict) and "checks" in data:
                reports.append(data)
    notes = extract_notes(Path(args.body_file).read_text()) if args.body_file else ""

    out = [COMMENT_MARKER, "## 🐳 Base images in this PR", ""]
    if not plan:
        out += ["This PR doesn't change any image, so nothing will be released when it merges."]
        print("\n".join(out))
        return

    out += ["| Image | Release on merge | Status |", "|---|---|---|"]
    suffixes = {"run": "", "build": "-build"}
    for item in plan:
        if item.get("exists"):
            status = f"⛔ `{item['name']}:{item['tag']}` **is already released**: bump the revision in `{item['dir']}/compose.yaml`"
        elif item.get("new_image"):
            status = "🆕 new image"
        elif item.get("new_patch"):
            status = "🆕 new patch version"
        else:
            status = f"🔁 new revision (previous: `r{item['previous_revision']}`)" if item.get("previous_revision") is not None else "🔁 new revision"
        refs = "<br>".join(f"`{args.release_registry}/{item['name']}:{item['tag']}{suffixes.get(v, '-' + v)}`"
                           for v in variant_names(item))
        out.append(f"| [`{item['dir']}`]({args.repo_url}/tree/{args.sha}/{item['dir']}) | {refs} | {status} |")

    out += ["", "### Try the snapshots", ""]
    for item in plan:
        snapshots = item.get("snapshots") or {"run": item.get("snapshot_refs", [])}
        pulls = [refs[0] for refs in snapshots.values() if refs]
        if pulls:
            out.append("```bash\n" + "\n".join(f"docker pull {r}" for r in pulls) + "\n```")
        exact = [refs[1] for refs in snapshots.values() if len(refs) > 1]
        if exact:
            out.append("Exact commit: " + ", ".join(f"`{r}`" for r in exact))
    out.append("")

    if reports:
        checks = ["structure", "pins", "dockle", "trivy", "smoke"]
        out += ["### Checks", "", "| Image | Variant | Platform | " + " | ".join(checks) + " |",
                "|---|---|---|" + "---|" * len(checks)]
        order = {"run": 0, "build": 1}
        for r in sorted(reports, key=lambda r: (r["dir"], order.get(r.get("variant", "run"), 9), r["platform"])):
            by = {c["check"]: c for c in r["checks"]}
            cells = []
            for c in checks:
                if c not in by:
                    cells.append("–")
                else:
                    icon = {"pass": "✅", "skip": "➖"}.get(by[c]["status"], "❌")
                    cells.append(f"{icon} {by[c]['detail']}".replace("|", "\\|"))
            out.append(f"| `{r['dir']}` | {r.get('variant', 'run')} | `{r['platform']}` | " + " | ".join(cells) + " |")
        out.append("")
    elif args.run_url:
        out += [f"Checks did not produce reports; see the [workflow run]({args.run_url}).", ""]

    out += ["### Release notes preview", "",
            "Taken from the `## Release notes` section of this PR's description (or the whole description). "
            "This is what the CHANGELOG and the GitHub Release will say when the PR is squash-merged.", ""]
    for item in plan:
        out += [f"<details><summary><code>{item['name']}@{item['tag']}</code></summary>", "",
                render_changelog_entry(f"{item['name']}@{item['tag']}", notes, args.pr, "YYYY-MM-DD", None, args.repo_url),
                "</details>", ""]
    if args.run_url:
        out.append(f"<sub>Updated by [pr-verify]({args.run_url}) for {args.sha[:7]}.</sub>")
    print("\n".join(out))


def variant_names(item):
    """Variant names of a plan item; older plans have no variants (run only)."""
    return [v["variant"] for v in item.get("variants", [])] or ["run"]


def render_changelog_entry(tag, notes, pr, date, sha, repo_url):
    name, version, revision = parse_tag(tag)
    ref = f" ([#{pr}]({repo_url}/pull/{pr}))" if pr else ""
    commit = f" · `{sha[:7]}`" if sha else ""
    return f"## {version}-r{revision} — {date}{ref}{commit}\n\n{notes.strip()}\n"


def cmd_release_body(args):
    name, version, revision = parse_tag(args.tag)
    notes = Path(args.notes_file).read_text().strip()
    rel = json.loads(Path(args.release_json).read_text())
    platforms = [p for p in rel.get("platforms", "").split(",") if p]
    variants = rel.get("variants") or [{"variant": "run", "ref": rel["ref"], "digest": rel.get("digest", ""), "tags": []}]
    folder = f"images/{name}/{version}"
    purpose = {"run": "distroless runtime: no shell, no package manager",
               "build": "same runtime plus a shell and the package manager, for build stages"}
    out = [
        f"Release of **`{args.registry}/{name}:{version}-r{revision}`**",
        "",
        notes,
        "",
        "### Images",
        "",
        "| Variant | Image | Digest | Tags |",
        "|---|---|---|---|",
        *[f"| {v['variant']} ({purpose.get(v['variant'], '')}) | `{v['ref']}` | `{v['digest']}` | "
          + (", ".join(f"`{t}`" for t in v.get("tags", [])) or "–") + " |" for v in variants],
        "",
        f"- Source: [`{folder}`]({args.repo_url}/tree/{args.sha}/{folder}) at `{args.sha[:7]}`",
        f"- Docs: [`README.md`]({args.repo_url}/blob/{args.sha}/{folder}/README.md)",
        "- SBOM (SPDX): attached to this release, one file per variant and platform; also stored in the registry as a BuildKit attestation.",
        "",
        "### Available platforms",
        "",
        *[f"- `{p}`" for p in platforms],
        "",
        "### Docker pull",
        "",
        "```bash",
        *[f"docker pull {v['ref']}" for v in variants],
        *[f"docker pull --platform={p} {v['ref']}" for v in variants for p in platforms],
        "```",
    ]
    print("\n".join(out))


def cmd_changelog(args):
    path = REPO_ROOT / args.dir / "CHANGELOG.md"
    notes = Path(args.notes_file).read_text()
    entry = render_changelog_entry(args.tag, notes, args.pr, args.date, args.sha, args.repo_url)
    name, version, _ = parse_tag(args.tag)
    header = f"# Changelog: {name} {version}\n\nOne entry per released revision, newest first. Written by the release workflow from the pull request description.\n"
    text = path.read_text() if path.exists() else header
    if f"## {version}-r" not in text and not text.startswith("# Changelog"):
        text = header
    if entry.splitlines()[0] in text:
        print(f"{path.relative_to(REPO_ROOT)}: entry already present", file=sys.stderr)
    else:
        head, sep, rest = text.partition("\n## ")
        text = head.rstrip() + "\n\n" + entry + ("\n## " + rest if sep else "")
    path.write_text(text.rstrip() + "\n")
    print(path.relative_to(REPO_ROOT))


def cmd_floating_tags(args):
    name, version, revision = parse_tag(args.tag)
    others = [parse_tag(r["tag_name"]) for r in load_releases(args.releases)] if args.releases else []
    others = [o for o in others if o and o[0] == name] + [(name, version, revision)]
    me = (version_key(version), revision)
    tags = []
    for label, group in ((version, lambda v: v == version),
                         (minor_of(version), lambda v: minor_of(v) == minor_of(version)),
                         (major_of(version), lambda v: major_of(v) == major_of(version))):
        newest = max((version_key(v), r) for _, v, r in others if group(v))
        if me >= newest:
            tags.append(label)
    print(",".join(dict.fromkeys(tags)))


def latest_per_minor(releases):
    """{(image, minor): release} with the newest patch and revision of every minor version."""
    rows = {}
    for r in releases:
        name, version, revision = parse_tag(r["tag_name"])
        key = (name, minor_of(version))
        if key not in rows or release_key(r["tag_name"]) > release_key(rows[key]["tag_name"]):
            rows[key] = r
    return rows


def cmd_latest(args):
    rows = latest_per_minor(load_releases(args.releases))
    out = []
    for (name, minor), r in sorted(rows.items()):
        _, version, revision = parse_tag(r["tag_name"])
        out.append({"name": name, "minor": minor, "tag": f"{version}-r{revision}", "release_tag": r["tag_name"]})
    print(json.dumps(out, separators=(",", ":")))


def cmd_readme_table(args):
    releases = load_releases(args.releases)
    # One row per image + minor version: its newest patch and revision.
    rows = latest_per_minor(releases)

    lines = [TABLE_START,
             "| Image | Latest | Pull | Size | Updated | SBOM | Changelog | Source | Docs |",
             "|---|---|---|---|---|---|---|---|---|"]
    # Images alphabetically, newest minor first.
    for (name, minor) in sorted(sorted(rows, key=lambda k: version_key(k[1]), reverse=True), key=lambda k: k[0]):
        r = rows[(name, minor)]
        _, version, revision = parse_tag(r["tag_name"])
        tag = f"{version}-r{revision}"
        ref = f"{args.registry}/{name}:{tag}"
        folder = f"images/{name}/{version}"
        # GHCR package page: ghcr.io/<org>/<path>/<name> -> package "<path>/<name>"
        package_name = "/".join(args.registry.split("/")[2:] + [name])
        package = f"https://github.com/orgs/{args.org}/packages/container/package/{package_name.replace('/', '%2F')}"
        try:
            sizes = image_size(ref)
            size = "<br>".join(f"{p.split('/', 1)[1]}: {human_size(s)}" for p, s in sorted(sizes.items()))
        except (subprocess.CalledProcessError, KeyError, json.JSONDecodeError) as e:
            print(f"warning: cannot read size of {ref}: {e}", file=sys.stderr)
            size = "n/a"
        # SBOM assets: sbom-<platform> (run) and sbom-build-<platform> (build variant).
        sboms = {}
        for a in r.get("assets", []):
            if not a["name"].endswith(".spdx.json"):
                continue
            stem = a["name"].removeprefix("sbom-").removesuffix(".spdx.json")
            variant = "build" if stem.startswith("build-") else "run"
            arch = stem.removeprefix("build-").replace("linux-", "")
            sboms.setdefault(variant, []).append(f"[{arch}]({a['browser_download_url']})")
        if set(sboms) <= {"run"}:
            sbom = " ".join(sboms.get("run", [])) or "n/a"
        else:
            sbom = "<br>".join(f"{v}: {' '.join(links)}" for v, links in sorted(sboms.items(), key=lambda kv: kv[0] != "run"))
        pull = f"[`{ref}`]({package})"
        if "build" in sboms:
            pull += f"<br>build: [`{ref}-build`]({package})"
        lines.append(
            f"| **{name} {minor}** | [`{tag}`]({r['html_url']}) | {pull} | {size} | {r['published_at'][:10]} | {sbom} "
            f"| [CHANGELOG]({args.repo_url}/blob/main/{folder}/CHANGELOG.md) | [`{folder}`]({args.repo_url}/tree/main/{folder}) "
            f"| [README]({args.repo_url}/blob/main/{folder}/README.md) |")
    if not rows:
        lines.append("| _No images released yet._ | | | | | | | | |")
    lines.append(TABLE_END)

    readme = REPO_ROOT / "README.md"
    text = readme.read_text()
    if TABLE_START not in text or TABLE_END not in text:
        # A README without the block (one the repository already had): append the section once.
        text = (text.rstrip("\n") + "\n\n## Images\n\n"
                "The newest patch and revision of every minor version, regenerated by the release workflow "
                "([how this repository works](.github/BASE_IMAGES_REPO_README.md)).\n\n"
                f"{TABLE_START}\n{TABLE_END}\n")
    before, _, rest = text.partition(TABLE_START)
    _, _, after = rest.partition(TABLE_END)
    readme.write_text(before + "\n".join(lines) + after)
    print("README.md")


def cmd_image_size(args):
    print(json.dumps(image_size(args.ref)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("notes"); s.add_argument("--body-file", required=True); s.set_defaults(func=cmd_notes)

    s = sub.add_parser("image-notes")
    for a in ("--tag", "--releases", "--notes-file"):
        s.add_argument(a, required=True)
    s.add_argument("--pr", default="")
    s.set_defaults(func=cmd_image_notes)

    s = sub.add_parser("pr-comment")
    s.add_argument("--plan", required=True)
    s.add_argument("--reports")
    s.add_argument("--body-file")
    s.add_argument("--pr", required=True)
    s.add_argument("--sha", required=True)
    s.add_argument("--repo-url", required=True)
    s.add_argument("--release-registry", required=True)
    s.add_argument("--run-url")
    s.set_defaults(func=cmd_pr_comment)

    s = sub.add_parser("release-body")
    for a in ("--tag", "--notes-file", "--registry", "--repo-url", "--sha", "--release-json"):
        s.add_argument(a, required=True)
    s.set_defaults(func=cmd_release_body)

    s = sub.add_parser("changelog")
    for a in ("--dir", "--tag", "--notes-file", "--date"):
        s.add_argument(a, required=True)
    s.add_argument("--repo-url", required=True)
    s.add_argument("--pr"); s.add_argument("--sha")
    s.set_defaults(func=cmd_changelog)

    s = sub.add_parser("floating-tags")
    s.add_argument("--tag", required=True); s.add_argument("--releases")
    s.set_defaults(func=cmd_floating_tags)

    s = sub.add_parser("readme-table")
    for a in ("--releases", "--registry", "--repo-url", "--org"):
        s.add_argument(a, required=True)
    s.set_defaults(func=cmd_readme_table)

    s = sub.add_parser("latest"); s.add_argument("--releases", required=True); s.set_defaults(func=cmd_latest)

    s = sub.add_parser("image-size"); s.add_argument("ref"); s.set_defaults(func=cmd_image_size)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
