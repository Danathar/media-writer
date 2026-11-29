#!/usr/bin/env python3
"""Collect the newest screenshots from CI runs on main into one gallery.

    python3 .github/scripts/collect-screenshots.py OUT_DIR

For each app (SOURCES), the script finds the newest successful run of its
workflow on main that still has the screenshot artifact, downloads that
artifact with `gh`, and copies only the image files into OUT_DIR/<id>/. It
then writes OUT_DIR/manifest.json (which run each image came from) and
OUT_DIR/README.md (the gallery). screenshots.yml force-pushes OUT_DIR to the
`screenshots` branch; the docs on main embed images from that branch.

Needs `gh` with GH_TOKEN and GITHUB_REPOSITORY (owner/repo).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = "screenshots"
IMAGE_SUFFIXES = {".png", ".gif", ".jpg", ".jpeg", ".webp"}

# id: directory on the branch and anchor in the gallery.
# workflow: the file under .github/workflows; artifact: the upload name.
# notes: per-source caption metadata inside the artifact (optional).
SOURCES = [
    {"id": "linux", "title": "Linux app (GTK)", "workflow": "linux.yml",
     "artifact": "media-writer-linux-screenshots-x86_64"},
    {"id": "macos", "title": "macOS app (SwiftUI)", "workflow": "macos-bootsahi-app-build.yml",
     "artifact": "gui-screenshots", "notes": "capture-receipt.json"},
    {"id": "windows", "title": "Windows app (WinUI)", "workflow": "windows-winui-preview.yml",
     "artifact": "winui-native-gallery", "notes": "gallery.json"},
    {"id": "website", "title": "Website (browser ISO builder)", "workflow": "iso-builder-ci.yml",
     "artifact": "e2e-screenshots"},
]


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def newest_run_with_artifact(repo: str, workflow: str, artifact: str) -> dict | None:
    # --status success is filtered client-side: the API's status filter drops
    # runs of some workflows (observed for iso-builder-ci.yml).
    runs = json.loads(gh("run", "list", "-R", repo, "--workflow", workflow, "--branch", "main",
                         "--limit", "40", "--json", "databaseId,headSha,createdAt,event,url,conclusion"))
    for run in (r for r in runs if r["conclusion"] == "success"):
        # Filter by name server-side: a run can have more artifacts than one page holds.
        names = gh("api", f"repos/{repo}/actions/runs/{run['databaseId']}/artifacts?name={artifact}",
                   "--jq", '.artifacts[] | select(.expired | not) | .name').split()
        if artifact in names:
            return run
    return None


def captions(src: dict, folder: Path) -> dict[str, str]:
    """File name -> caption from the artifact's own metadata, if it has any."""
    notes = folder / src.get("notes", "")
    if not src.get("notes") or not notes.is_file():
        return {}
    doc = json.loads(notes.read_text(encoding="utf-8"))
    if src["id"] == "macos":
        return {f["file"]: f.get("fixture_state", "") for f in doc.get("fixtures", [])}
    if src["id"] == "windows":
        return {s["File"]: f"{s.get('Screen', '')} ({s.get('Scene', '')})" for s in doc.get("shots", [])}
    return {}


def title_from_name(name: str) -> str:
    stem = re.sub(r"^\d+[-_]", "", Path(name).stem)
    return stem.replace("-", " ").replace("_", " ").capitalize()


def collect(repo: str, out: Path) -> dict:
    manifest = {"repository": repo, "branch": BRANCH, "sources": []}
    for src in SOURCES:
        run = newest_run_with_artifact(repo, src["workflow"], src["artifact"])
        entry = {"id": src["id"], "title": src["title"], "workflow": src["workflow"],
                 "artifact": src["artifact"], "run": run, "images": []}
        manifest["sources"].append(entry)
        if run is None:
            print(f"{src['id']}: no successful main run of {src['workflow']} has {src['artifact']}", file=sys.stderr)
            continue
        with tempfile.TemporaryDirectory() as tmp:
            gh("run", "download", str(run["databaseId"]), "-R", repo, "-n", src["artifact"], "-D", tmp)
            folder = Path(tmp)
            notes = captions(src, folder)
            dest = out / src["id"]
            dest.mkdir(parents=True, exist_ok=True)
            for path in sorted(folder.rglob("*")):
                if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                    shutil.copyfile(path, dest / path.name)
                    entry["images"].append({"file": path.name,
                                            "caption": notes.get(path.name) or title_from_name(path.name)})
        print(f"{src['id']}: {len(entry['images'])} images from run {run['databaseId']}")
    return manifest


def gallery(manifest: dict) -> str:
    repo = manifest["repository"]
    lines = ["# Screenshots", "",
             f"CI makes these on every run of `main` in [{repo}](https://github.com/{repo}).",
             "`screenshots.yml` collects the newest ones here. Do not edit this branch by hand.", ""]
    for src in manifest["sources"]:
        lines += [f"## {src['title']}", ""]
        run = src["run"]
        if run is None:
            lines += [f"No successful run of `{src['workflow']}` on `main` has `{src['artifact']}`.", ""]
            continue
        lines += [f"From [run {run['databaseId']}]({run['url']}) ({run['event']}, {run['createdAt']}, "
                  f"commit `{run['headSha'][:10]}`).", "", "| Screen | Image |", "|---|---|"]
        for img in src["images"]:
            lines.append(f"| {img['caption']} | ![{img['caption']}]({src['id']}/{img['file']}) |")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        print("GITHUB_REPOSITORY must be owner/repo", file=sys.stderr)
        return 2
    out = Path(argv[1])
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    manifest = collect(repo, out)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out / "README.md").write_text(gallery(manifest), encoding="utf-8")
    return 0 if any(s["images"] for s in manifest["sources"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
