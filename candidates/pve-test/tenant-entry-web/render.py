#!/usr/bin/env python3
"""Render isolated static candidates; never applies resources or changes a Gateway."""
import argparse
import json
from pathlib import Path
import re

PROFILES = {'PORTAL_PATH_IMAGE': 'portal-web', 'JIANSHEN_PATH_IMAGE': 'tianquan-jianshen-web',
            'YUHENG_PATH_IMAGE': 'yuheng-web', 'TIANSHU_PATH_IMAGE': 'tianshu-web'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True, help='JSON object containing the four immutable candidate image references')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    images = json.loads(args.images.read_text())
    if not isinstance(images, dict) or set(images) != set(PROFILES):
        parser.error('Expected exactly the four candidate image keys')
    source = Path(__file__).with_name('web-path.template.yaml').read_text()
    legacy = Path(__file__).resolve().parents[3] / 'overlays/pve-test'
    old_images = '\n'.join((legacy / wave / 'web.yaml').read_text() for wave in ['wave-a', 'wave-b'])
    for key, repository in PROFILES.items():
        value = images[key]
        expression = r'harbor\.k8s\.internal\.egon\.top/stellar-enclosure/' + re.escape(repository) + r'@sha256:[a-f0-9]{64}'
        if not isinstance(value, str) or re.fullmatch(expression, value) is None:
            parser.error(key + ' must be an immutable Harbor reference for ' + repository)
        if value in old_images:
            parser.error(key + ' must reference a separately built fixed-path image, not the old root artifact')
        source = source.replace('${' + key + '}', value)
    if '${' in source:
        parser.error('Unresolved template variable')
    with args.output.open('x') as target:
        target.write(source)

if __name__ == '__main__':
    main()
