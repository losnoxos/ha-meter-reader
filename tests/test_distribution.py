"""Offline release checks for both local and CI builds."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "meter_reader"


def leaves(data, prefix=""):
    if not isinstance(data, dict):
        return {prefix}
    return set().union(*(leaves(v, f"{prefix}.{k}") for k, v in data.items()))


class DistributionTest(unittest.TestCase):
    def test_profile(self):
        from custom_components.meter_reader.profiles.m100 import validate_geometry

        layout = json.loads((PACKAGE / "profiles/heitland_m100.json").read_bytes())
        axes, wheels = validate_geometry(layout)
        assert axes.shape == (4, 2) and len(wheels) == 5
        for invalid in (
            {"layout": "raw_640x480_v1"},
            {"wheels": layout["wheels"][::-1]},
            {"dials": [[0, 0]] * 4},
            {"script": "unexpected"},
        ):
            with self.assertRaises(ValueError):
                validate_geometry(layout | invalid)

    def test_migration_files(self):
        for name in (
            "CONTRIBUTING.md",
            "MIGRATION.md",
            "tools/layout.html",
            ".github/ISSUE_TEMPLATE/meter-profile.yml",
        ):
            assert (ROOT / name).is_file()
        yaml = (ROOT / "examples/esphome/meter-camera.yaml").read_text(encoding="utf-8")
        for key in [
            "key: !secret meter_camera_api_key",
            "password: !secret wifi_password",
            "ssid: !secret wifi_ssid",
            "idle_framerate: 0 fps",
            "resolution: 640x480",
        ]:
            assert key in yaml
        assert "web_server:" not in yaml

    def test_release(self):
        manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
        hacs = json.loads((ROOT / "hacs.json").read_bytes())
        assert (PACKAGE / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
        assert hacs["zip_release"] and hacs["filename"] == manifest["domain"] + ".zip"
        assert manifest["version"] in (ROOT / "CHANGELOG.md").read_text(
            encoding="utf-8"
        )
        assert manifest["codeowners"] == ["@losnoxos"]
        assert (PACKAGE / "brand" / "icon.png").is_file()
        for name in (
            "README",
            "README.de",
            "GUIDE",
            "GUIDE.de",
            "SECURITY",
            "INSTALL",
            "CHANGELOG",
            "CONTRIBUTING",
            "MIGRATION",
        ):
            assert (ROOT / (name + ".md")).stat().st_size > 100

    def test_documentation_images(self):
        install = (ROOT / "INSTALL.md").read_text("utf8")
        german, english = install.split("## English\n")
        for suffix, guide, steps in (
            ("", "GUIDE.de.md", german),
            ("-en", "GUIDE.md", english),
        ):
            docs = steps + (ROOT / guide).read_text("utf8")
            for name in (
                "calibration",
                "camera",
                "confirm",
                "summary",
                "device",
                "mobile",
                "diagnosis",
                "energy",
            ):
                image = ROOT / "docs" / "images" / f"{name}{suffix}.png"
                assert f"(docs/images/{image.name})" in docs
                assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
                if suffix:
                    assert (
                        image.read_bytes()
                        != image.with_name(f"{name}.png").read_bytes()
                    )

    def test_local_install_dependencies(self):
        manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
        assert {"camera", "frontend", "http", "panel_custom", "websocket_api"} <= set(
            manifest["dependencies"]
        )
        assert "numpy>=2.3.2" in manifest["requirements"]

    def test_editor_links(self):
        from homeassistant.helpers import config_validation as cv

        from custom_components.meter_reader.config_flow import editor_link

        def validate(data):
            if isinstance(data, dict):
                for v in data.values():
                    validate(v)
            else:
                cv.string_with_no_html(data)

        for lang in ("de", "en"):
            data = json.loads((PACKAGE / "translations" / f"{lang}.json").read_bytes())
            validate(data)
            assert set(data["config"]["step"]) == {
                "user",
                "calibration",
                "finish",
                "summary",
            }
            for section, key in (("options", "calibrate"),):
                link = data[section]["step"][key]["description"].format(
                    **editor_link("test")
                )
                assert (
                    'href="/meter-reader?entry=test"' in link
                    and 'target="_blank"' in link
                    and "</a>" in link
                )

    def test_translation_coverage(self):
        de, en = (
            json.loads((PACKAGE / "translations" / (lang + ".json")).read_bytes())
            for lang in ("de", "en")
        )
        assert leaves(de) == leaves(en)
        from custom_components.meter_reader.sensor import SENSORS

        assert set(en["entity"]["sensor"]) == set(SENSORS)
        for steps in (de, en):
            assert steps["options"]["step"]["init"]["menu_options"].keys() == {
                "schedule",
                "periods",
                "source",
                "retention",
                "test",
                "correct",
                "calibrate",
            }
