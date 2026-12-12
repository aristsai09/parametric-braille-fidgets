"""Render orthographic top/front or isometric images using OpenSCAD."""
import os
import json
from pathlib import Path
from common import cli, configurations, parser, run_scad, stem, write_source


def main():
    ap = parser(__doc__)
    ap.add_argument("--view", choices=("top","front","isometric"), default="isometric")
    ap.add_argument("--size", default="1200,1000")
    ap.add_argument("--from-mesh",type=Path,help="Render already-validated exports from this directory")
    args = ap.parse_args()
    camera = {"top":"0,0,0,0,0,0,160", "front":"0,0,0,90,0,0,160", "isometric":"0,0,0,55,0,35,160"}[args.view]
    for p in configurations(args):
        if args.from_mesh:
            from validate import validate
            mesh=args.from_mesh/(stem(p)+'.stl')
            if json.loads(mesh.with_suffix('.json').read_text())['parameters']!=p:
                raise ValueError('Requested rendering parameters do not match the mesh manifest')
            result=validate(mesh)
            if not result['accepted']:
                raise ValueError(f'Cannot render rejected mesh: {result}')
            args.out.mkdir(parents=True,exist_ok=True)
            source=args.out/(stem(p)+'_mesh_'+args.view+'.scad')
            relative=Path(os.path.relpath(mesh,args.out)).as_posix()
            source.write_text(f'import("{relative}", convexity=20);\n')
            destination=source.with_suffix('.png')
        else:
            source=write_source(p,args.out)
            destination = source.with_name(source.stem+"_"+args.view+".png")
        run_scad(source,destination,args.openscad,["--render","--projection=o","--autocenter","--viewall",f"--camera={camera}",f"--imgsize={args.size}"])
        print(destination)


if __name__ == "__main__":
    cli(main)
