"""Compare validated baseline/efficient solid volumes, not slicer time or filament usage."""
import json
import math
from common import cli, configurations, export, parser
from validate import validate


def main():
    ap=parser(__doc__)
    ap.add_argument("--density",type=float,default=1.24,help="Assumed bulk material density in g/cm^3")
    args=ap.parse_args()
    if not math.isfinite(args.density) or args.density<=0:
        raise ValueError("Density must be positive and finite")
    results=[]
    for p in configurations(args):
        volumes=[]
        for efficient in (False,True):
            path=export(dict(p,efficient=efficient),args.out,args.openscad)
            result=validate(path)
            if not result["accepted"]:
                raise ValueError(f"Comparison rejected invalid geometry: {result}")
            volumes.append(result["topology"]["volume_mm3"])
        if volumes[1]>=volumes[0]:
            raise ValueError("Efficient geometry did not reduce volume")
        results.append({"family":p["family"],"baseline_volume_mm3":volumes[0],"efficient_volume_mm3":volumes[1],
            "volume_reduction_percent":100*(1-volumes[1]/volumes[0]),
            "density_g_cm3":args.density,"solid_mass_estimate_g":[v*args.density/1000 for v in volumes],
            "limitations":"Geometric solid mass only. Slicer infill, supports, extrusion, actual filament use and print time are not measured. Fatigue and roof bridging require physical testing."})
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    cli(main)
