"""Generate reconstructed fidgets; --batch covers six height/orientation combinations."""
from concurrent.futures import ThreadPoolExecutor
from common import check, cli, configurations, export, parser, write_manifest, write_source


def main():
    ap = parser(__doc__)
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--source-only", action="store_true", help="Write configured SCAD entrypoints without claiming mesh generation")
    ap.add_argument("--jobs", type=int, default=1, help="Concurrent family builds (1 to 4)")
    ap.add_argument("--validate", action="store_true", help="Reject exports that fail mesh and Braille checks")
    args = ap.parse_args()
    configs = list(configurations(args))
    if not 1 <= args.jobs <= 4:
        raise ValueError('--jobs must be between 1 and 4')
    def build_family(p):
        variants = [check(dict(p,relief_index=h,orientation=o)) for h in range(3) for o in ("face_up","on_edge")] if args.batch else [p]
        reference = dict(p,orientation='face_up')
        mesh = None
        if args.batch and not args.source_only:
            from mesh import read_stl
            from validate import validate
            base=export(reference,args.out,args.openscad)
            result=validate(base)
            if not result['accepted']:
                raise ValueError(f'Reference export rejected: {result}')
            mesh=read_stl(base)
        for variant in variants:
            if args.source_only:
                path=write_source(variant,args.out)
            elif args.batch:
                from mesh import relief_variant, write_stl
                path=write_source(variant,args.out).with_suffix('.stl')
                write_stl(path,relief_variant(mesh,reference,variant))
                write_manifest(variant,path,'OpenSCAD reference with affine dot-relief mapping and rigid print orientation')
            else:
                path=export(variant,args.out,args.openscad)
            if (args.validate or args.batch) and not args.source_only:
                from validate import validate
                result = validate(path)
                if not result['accepted']:
                    raise ValueError(f'Export rejected: {result}')
            print(path,flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(build_family,configs))


if __name__ == "__main__":
    cli(main)
