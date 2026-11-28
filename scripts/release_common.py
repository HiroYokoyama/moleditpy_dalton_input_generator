"""Shared release steps for the Dalton Input Generator plugin.

Subcommands (driven by .github/workflows/release.yml):
  verify  --version X.Y.Z   check PLUGIN_VERSION matches
  package --version X.Y.Z   build the release ZIP
  publish --version X.Y.Z   create the GitHub release with the ZIP asset
  notify  --version X.Y.Z   dispatch the moleditpy-plugins registry update
"""

import argparse
import ast
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "scripts" / "release-config.json").read_text())


def verify(version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release version")
    tree = ast.parse((ROOT / CONFIG["source"]).read_text(encoding="utf-8"))
    values = [
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "PLUGIN_VERSION"
            for t in node.targets
        )
    ]
    if values != [version]:
        raise ValueError(
            f"Requested version {version} does not match PLUGIN_VERSION: {values}"
        )
    print(f"PLUGIN_VERSION == {version}: OK")


def package(version):
    verify(version)
    archive = ROOT / CONFIG["archive"].format(version=version)
    package_dir = ROOT / CONFIG["package"]
    excluded = ["*/__pycache__/*", "*/.git/*", "*.pyc", *CONFIG.get("exclude", [])]
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(package_dir.rglob("*")):
            relative = path.relative_to(ROOT).as_posix()
            if path.is_file() and not any(
                fnmatch.fnmatch(relative, pat) for pat in excluded
            ):
                zf.write(path, relative)
        for extra in CONFIG.get("include", []):
            extra_path = ROOT / extra
            if extra_path.is_file():
                zf.write(extra_path, extra)
    print(f"Built {archive.name}")


def publish(version):
    package(version)
    archive = CONFIG["archive"].format(version=version)
    subprocess.run(
        [
            "gh", "release", "create", f"v{version}", archive,
            "--title", f"{CONFIG['title']} v{version}",
            "--notes", f"{CONFIG['title']} {version}",
        ],
        cwd=ROOT,
        check=True,
    )


def notify(version):
    token = os.environ.get("REGISTRY_PAT")
    if not token:
        print("REGISTRY_PAT not set; skipping registry dispatch")
        return
    payload = json.dumps(
        {
            "event_type": "plugin-release",
            "client_payload": {
                "repo": os.environ.get("GITHUB_REPOSITORY", ""),
                "tag": f"v{version}",
            },
        }
    ).encode()
    request = urllib.request.Request(
        "https://api.github.com/repos/HiroYokoyama/moleditpy-plugins/dispatches",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        method="POST",
    )
    urllib.request.urlopen(request)
    print("Registry dispatch sent")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["verify", "package", "publish", "notify"])
    parser.add_argument("--version", required=True)
    args = parser.parse_args(argv)
    {"verify": verify, "package": package, "publish": publish,
     "notify": notify}[args.command](args.version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
