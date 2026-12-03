#!/usr/bin/env python3
"""Check local Markdown link targets without network access or file changes."""
import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(paths):
    checked = 0
    broken = []
    files = set()
    for path in paths:
        files.update(path.rglob('*.md') if path.is_dir() else [path])
    for path in sorted(files):
        if any(part in {'.git', 'artifacts', 'node_modules'} for part in path.parts):
            continue
        if not path.is_file():
            broken.append(f'{path}: missing input')
            continue
        fenced = False
        for line_no, line in enumerate(path.read_text().splitlines(), 1):
            if line.lstrip().startswith(('```', '~~~')):
                fenced = not fenced
                continue
            if fenced:
                continue
            targets = re.findall(r'!?\[[^\]\n]*\]\((<[^>]+>|[^)\s]+)(?:\s+"[^"]*")?\)', line)
            definition = re.match(r'^\s*\[[^\]]+\]:\s*(<[^>]+>|\S+)', line)
            if definition:
                targets.append(definition.group(1))
            for target in targets:
                target = target.strip('<>')
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path or url.path.startswith('/'):
                    continue
                checked += 1
                if not (path.parent / unquote(url.path)).exists():
                    broken.append(f'{path}:{line_no}: {target}')
    return checked, broken


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='+', type=Path, help='Markdown files or directories to scan recursively')
    args = parser.parse_args()
    checked, broken = check(args.paths)
    for message in broken:
        print(message)
    print(f'{checked} relative file targets checked; {len(broken)} broken')
    return int(bool(broken))


if __name__ == '__main__':
    raise SystemExit(main())
