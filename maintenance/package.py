"""Validate and build the SkillWhisk plugin package and standalone skill."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin/skillwhisk"
SKILL = PLUGIN / "skills/skillwhisk"
MANIFEST = PLUGIN / "plugin.json"
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def validate() -> dict:
    manifest = json.loads(MANIFEST.read_text())
    if manifest["$schema"] != SCHEMA or manifest["name"] != PLUGIN.name:
        raise ValueError("Unexpected manifest schema or package name")
    if not VERSION.fullmatch(manifest["version"]):
        raise ValueError("Expected an X.Y.Z version")
    extension = manifest["extensions"]["com.openai"]
    interface = extension["interface"]
    for field in ("displayName", "shortDescription"):
        if not 0 < len(interface[field].strip()) <= 30:
            raise ValueError(f"{field} must contain 1–30 characters")
    if manifest["author"]["name"] != interface["developerName"]:
        raise ValueError("The package and listing must name the same publisher")
    for key in ("logo", "composerIcon"):
        icon = (PLUGIN / interface[key]).resolve()
        if not icon.is_relative_to(PLUGIN) or not icon.is_file():
            raise ValueError(f"Missing packaged icon: {key}")
    if (PLUGIN / "mcp.json").exists() or (PLUGIN / ".app.json").exists() or extension.get("apps"):
        raise ValueError("The portable package must contain only skills and assets")
    scheme = (SKILL / "SKILL.md").read_text().split("---", 2)
    if len(scheme) != 3 or scheme[0] or not scheme[-1].strip():
        raise ValueError("Missing skill frontmatter or instructions")
    frontmatter = yaml.safe_load(scheme[1])
    if frontmatter["name"] != SKILL.name or not frontmatter["description"].strip():
        raise ValueError("Invalid skill frontmatter")
    agent = yaml.safe_load((SKILL / "agents/openai.yaml").read_text())
    if agent["policy"]["allow_implicit_invocation"] is not True:
        raise ValueError("SkillWhisk must be eligible for implicit invocation")
    references = SKILL / "references"
    index = (references / "catalog-index.md").read_text()
    paths = {references / match for match in re.findall(r"\]\((catalog/[^)]+\.md)\)", index)}
    if not paths or paths != set((references / "catalog").glob("*.md")):
        raise ValueError("The catalog index must link to each packaged category")
    return manifest


def zip_files(target: Path, root: Path, files: list[Path], license_path: str) -> None:
    entries = {path.relative_to(root).as_posix(): path for path in files}
    entries[license_path] = ROOT / "LICENSE"
    with ZipFile(target, "w") as archive:
        for name, path in sorted(entries.items()):
            if path.is_symlink():
                raise ValueError(f"Cannot package a symlink: {path}")
            item = ZipInfo(name)
            item.external_attr = 0o100644 << 16
            archive.writestr(item, path.read_bytes(), ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as archive:
        if archive.testzip() or set(archive.namelist()) != entries.keys():
            raise ValueError(f"Archive verification failed: {target}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "version", "bump", "build"))
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    manifest = validate()
    version = manifest["version"]
    if args.command == "version":
        print(version)
    elif args.command == "bump":
        major, minor, patch = map(int, version.split("."))
        manifest["version"] = f"{major}.{minor}.{patch + 1}"
        manifest["extensions"]["com.openai"]["publication"]["release_notes"] = (
            "Refreshed the SkillWhisk recipe and skill catalog. See the matching GitHub release for details."
        )
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        print(manifest["version"])
    elif args.command == "build":
        args.out.mkdir(parents=True, exist_ok=True)
        plugin_files = [
            MANIFEST,
            *(p for p in (PLUGIN / "assets").rglob("*") if p.is_file()),
            *(p for p in (PLUGIN / "skills").rglob("*") if p.is_file()),
        ]
        skill_files = [p for p in SKILL.rglob("*") if p.is_file()]
        destination = args.out / f"skillwhisk-{version}.zip"
        zip_files(destination, PLUGIN.parent, plugin_files, "skillwhisk/LICENSE")
        print(destination)
        destination = args.out / f"skillwhisk-skill-{version}.zip"
        zip_files(destination, SKILL.parent, skill_files, "skillwhisk/LICENSE")
        print(destination)


if __name__ == "__main__":
    main()
