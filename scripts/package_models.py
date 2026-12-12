"""Package six validated face-up examples and their previews for repository distribution."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from common import ROOT, cli, defaults, stem
from validate import validate


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,default=ROOT/'out'/'release')
    ap.add_argument('--previews',type=Path,default=ROOT/'out'/'previews')
    args=ap.parse_args()
    records=[]
    model_dir=ROOT/'models'
    preview_dir=ROOT/'assets'/'previews'
    model_dir.mkdir(parents=True,exist_ok=True)
    preview_dir.mkdir(parents=True,exist_ok=True)
    for family in range(1,7):
        name=stem(dict(defaults(),family=family))
        source=args.input/(name+'.stl')
        result=validate(source)
        if not result['accepted']:
            raise ValueError(f'Packaging rejected: {result}')
        destination=model_dir/f'family_{family:02d}.stl'
        shutil.copyfile(source,destination)
        shutil.copyfile(source.with_suffix('.json'),destination.with_suffix('.json'))
        verified=validate(destination)
        if not verified['accepted']:
            raise ValueError(f'Packaged mesh rejected: {verified}')
        for view in ('isometric','top'):
            image=args.previews/(name+'_mesh_'+view+'.png')
            if not image.is_file():
                raise ValueError(f'Missing preview {image}')
            shutil.copyfile(image,preview_dir/f'family_{family:02d}_{view}.png')
        records.append({'file':destination.name,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),
            'triangles':verified['topology']['triangles'],'volume_mm3':verified['topology']['volume_mm3'],
            'dot_count':verified['geometry']['dot_count_measured'],'mesh_validation_passed':True,
            'physical_validation':False})
    (model_dir/'index.json').write_text(json.dumps({'units':'mm','reconstruction_preset':'v3','models':records},indent=2)+'\n')
    print(json.dumps(records,indent=2))


if __name__=='__main__':
    cli(main)
