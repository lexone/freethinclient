#!/usr/bin/env python3
"""Split large media into GitHub release assets, with a verified join manifest."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser();parser.add_argument('iso',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
    if not args.iso.is_file() or args.output.exists():raise SystemExit('Use uma ISO existente e uma pasta nova.')
    args.output.mkdir(parents=True)
    full=hashlib.sha256();parts=[];number=0
    with args.iso.open('rb') as source:
        while True:
            block=source.read(1024*1024)
            if not block:break
            number+=1;name=args.iso.name+f'.part{number:02d}';size=0;digest=hashlib.sha256()
            with (args.output/name).open('xb') as target:
                while block and size<1500*1024*1024:
                    target.write(block);digest.update(block);full.update(block);size+=len(block)
                    if size>=1500*1024*1024:break
                    block=source.read(1024*1024)
            parts.append(dict(name=name,size=size,sha256=digest.hexdigest()))
    manifest=dict(schema=1,iso=dict(name=args.iso.name,size=args.iso.stat().st_size,sha256=full.hexdigest()),parts=parts)
    (args.output/'iso-manifest.json').write_text(json.dumps(manifest,indent=2))
    (args.output/'SHA256SUMS').write_text(''.join(item['sha256']+'  '+item['name']+'\n' for item in parts))
    print('Partes criadas:',len(parts),'SHA-256 final:',full.hexdigest())


if __name__=='__main__':main()
