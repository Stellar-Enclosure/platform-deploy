"""Render isolated static candidates; never applies resources or changes a Gateway."""
import argparse
import json
from pathlib import Path

from .common import CANDIDATES, OVERLAYS, Refusal, immutable_image, reject

HERE = CANDIDATES / "tenant-entry-web"
TEMPLATE = HERE / "web-path.template.yaml"
STATIC_IMAGES = {
    "portal": ("PORTAL_PATH_IMAGE", "portal-web"),
    "jianshenWeb": ("JIANSHEN_PATH_IMAGE", "tianquan-jianshen-web"),
    "yuhengWeb": ("YUHENG_PATH_IMAGE", "yuheng-web"),
    "tianshuWeb": ("TIANSHU_PATH_IMAGE", "tianshu-web"),
}
PROFILES = dict(STATIC_IMAGES.values())


def write_candidate(images, output):
    reject(not isinstance(images, dict) or set(images) != set(PROFILES),
           "Expected exactly the four candidate image keys")
    source = TEMPLATE.read_text()
    old_images = "\n".join((OVERLAYS / wave / "web.yaml").read_text() for wave in ("wave-a", "wave-b"))
    for key, repository in PROFILES.items():
        value = images[key]
        reject(not immutable_image(value, repository),
               key + " must be an immutable Harbor reference for " + repository)
        reject(value in old_images,
               key + " must reference a separately built fixed-path image, not the old root artifact")
        source = source.replace("${" + key + "}", value)
    reject("${" in source, "Unresolved template variable")
    with output.open("x") as target:
        target.write(source)


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--images", type=Path, required=True,
                        help="JSON object containing the four immutable candidate image references")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    images = json.loads(args.images.read_text())
    try:
        write_candidate(images, args.output)
    except Refusal as error:
        parser.error(str(error))
