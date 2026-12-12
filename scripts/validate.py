"""Reject invalid source parameters or exported STL topology/dot geometry."""
import argparse
import json
from pathlib import Path
from common import check, cli
from mesh import geometric_checks, inspect, read_stl


def validate(path):
    manifest=path.with_suffix(".json")
    if not manifest.exists():
        raise ValueError(f"Missing configuration manifest: {manifest}")
    p=check(json.loads(manifest.read_text())["parameters"])
    mesh=read_stl(path)
    topology=inspect(mesh)
    geometry=geometric_checks(mesh,p)
    return {"file":str(path),"accepted":not(topology["errors"] or geometry["errors"]),"topology":topology,"geometry":geometry}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+",type=Path,help="STL files or output directories")
    args=ap.parse_args()
    paths=[]
    for path in args.paths:
        paths.extend(sorted(path.glob("*.stl")) if path.is_dir() else [path])
    if not paths:
        raise ValueError("No STL files found; validation did not run")
    results=[validate(path) for path in paths]
    print(json.dumps(results,indent=2,allow_nan=False))
    if not all(result["accepted"] for result in results):
        raise SystemExit(1)


if __name__=="__main__":
    cli(main)
