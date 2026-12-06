"""Download M5 files after the operator confirms applicable data terms."""
import argparse
import json
import shutil
import urllib.request
from pathlib import Path
from .contract import REQUIRED, inspect

BASE = 'https://huggingface.co/datasets/kashif/M5/resolve/849da4b/'

def download(root, accepted=False, opener=urllib.request.urlopen):
    if not accepted:
        raise ValueError('Review original M5 terms and explicitly accept before downloading.')
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for name in REQUIRED:
        target = root / name
        if target.exists():
            continue
        partial = root / (name + '.part')
        try:
            with opener(BASE + name, timeout=120) as response, partial.open('wb') as out:
                shutil.copyfileobj(response, out)
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
    manifest = inspect(root)
    (root / 'manifest.json').write_text(json.dumps({'source': BASE, 'files': manifest}, indent=2))
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--accept-terms', action='store_true')
    args = parser.parse_args()
    print(json.dumps(download(args.root, args.accept_terms), indent=2))
