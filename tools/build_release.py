"""Build installation and source archives from the same reviewed files."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "meter_reader"


def write_verified(target, files):
    with ZipFile(target, "w") as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as archive:
        if archive.testzip() or archive.namelist() != sorted(files):
            raise ValueError(f"Invalid archive: {target.name}")
        for name, content in files.items():
            if archive.read(name) != content:
                raise ValueError(f"Content mismatch: {name}")
    print(target.name, sha256(target.read_bytes()).hexdigest())


def build(destination: Path) -> None:
    manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
    config = json.loads((ROOT / "hacs.json").read_bytes())
    name = f"{PACKAGE.name}.zip"
    if (
        config.get("zip_release") is not True
        or config.get("filename") != name
        or manifest["domain"] != PACKAGE.name
        or f"## {manifest['version']} " not in (ROOT / "CHANGELOG.md").read_text("utf8")
    ):
        raise ValueError("Check hacs.json, changelog, domain and release filename")
    files = {}
    for path in sorted(PACKAGE.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {path}")
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if path == PACKAGE / "LICENSE":
            if path.read_bytes() != (ROOT / "LICENSE").read_bytes():
                raise ValueError("License mismatch")
        elif path.suffix not in {".py", ".png", ".js", ".json"} or path.name.startswith(
            "."
        ):
            raise ValueError(f"Unexpected package file: {path}")
        files[path.relative_to(PACKAGE).as_posix()] = path.read_bytes()
    required = {
        "LICENSE",
        "manifest.json",
        "__init__.py",
        "config_flow.py",
        "wizard.js",
        "brand/icon.png",
        "translations/en.json",
        "translations/de.json",
        "profiles/heitland_m100.json",
    }
    if missing := required - files.keys():
        raise ValueError(f"Missing files: {missing}")
    destination.mkdir(parents=True, exist_ok=True)
    for filename, prefix in (
        (name, ""),
        ("Meter-Reader-HA.zip", "custom_components/meter_reader/"),
    ):
        write_verified(
            destination / filename, {prefix + k: v for k, v in files.items()}
        )
    sources = {"custom_components/meter_reader/" + k: v for k, v in files.items()}
    for pattern in (
        "LICENSE",
        ".gitignore",
        "hacs.json",
        "*.md",
        "docs/images/*.png",
        "examples/esphome/meter-camera.yaml",
        ".github/ISSUE_TEMPLATE/meter-profile.yml",
        ".github/workflows/validate.yml",
        "tests/test_*.py",
        "tools/*.py",
        "tools/layout.html",
    ):
        for path in ROOT.glob(pattern):
            if path.is_symlink() or not path.is_file():
                raise ValueError(path)
            sources[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    write_verified(
        destination / f"Meter-Reader-{manifest['version']}-Source.zip", sources
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    build(parser.parse_args().output)
