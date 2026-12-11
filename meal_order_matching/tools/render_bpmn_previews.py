#!/usr/bin/env python3
"""Render the descriptive BPMN views with pinned bpmn-js, without edits.

Requires Python Playwright, a Playwright Chromium installation (or --browser),
and a local bpmn-js@18.33.1 package directory supplied with --bpmn-js.
This checks viewer import and produces SVG/PNG previews, not engine validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BPMN = ROOT / "meal_order_matching" / "bpmn"
VERSION = "18.33.1"
FILES = ("Meal_Order_Matching.bpmn", "Meal_Order_Collaboration.bpmn",
         "Meal_Order_Lifecycle.bpmn")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpmn-js", required=True, type=Path,
                        help="Installed bpmn-js package directory")
    parser.add_argument("--browser", help="Optional Chromium executable path")
    parser.add_argument("--output", type=Path, default=BPMN / "previews")
    args = parser.parse_args()
    version = json.loads((args.bpmn_js / "package.json").read_text())["version"]
    if version != VERSION:
        parser.error(f"Expected bpmn-js {VERSION}, found {version}")
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"renderer": "bpmn-js", "version": version, "models": []}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=args.browser,
            args=["--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 2400, "height": 1600},
                                device_scale_factor=1)
        for name in FILES:
            model = BPMN / name
            raw = model.read_bytes()
            page.set_content('<html><head><style>html,body,#canvas{width:100%;'
                             'height:100%;margin:0;background:white}</style></head>'
                             '<body><div id="canvas"></div></body></html>')
            page.add_style_tag(path=str(args.bpmn_js / "dist/assets/diagram-js.css"))
            page.add_script_tag(path=str(args.bpmn_js / "dist/bpmn-viewer.development.js"))
            result = page.evaluate("""async xml => {
                const viewer = new BpmnJS({container: '#canvas'});
                const {warnings} = await viewer.importXML(xml);
                viewer.get('canvas').zoom('fit-viewport');
                const {svg} = await viewer.saveSVG();
                return {svg, warnings: warnings.map(w =>
                    ({message: w.message, id: w.element?.id || null}))};
            }""", raw.decode("utf-8"))
            (args.output / f"{model.stem}.svg").write_text(result["svg"], encoding="utf-8")
            view_box = re.search(r'viewBox="([^"]+)"', result["svg"])
            if view_box is None:
                raise ValueError(f"Renderer supplied no viewBox for {name}")
            _, _, width, height = map(float, view_box.group(1).split())
            width, height = math.ceil(width), math.ceil(height)
            page.set_viewport_size({"width": width, "height": height})
            page.set_content('<html><head><style>html,body{margin:0;background:white}'
                             'img{display:block}</style></head><body></body></html>')
            page.evaluate("""async ({svg,width,height}) => {
                const img = document.createElement('img');
                img.width=width; img.height=height;
                img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
                document.body.appendChild(img); await img.decode();
            }""", {"svg": result["svg"], "width": width, "height": height})
            page.locator("img").screenshot(path=str(args.output / f"{model.stem}.png"))
            report["models"].append({"file": name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "warnings": result["warnings"], "width": width, "height": height})
        browser.close()
    (args.output / "import_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if any(model["warnings"] for model in report["models"]):
        raise SystemExit("Viewer import warnings recorded; review the report")


if __name__ == "__main__":
    main()
