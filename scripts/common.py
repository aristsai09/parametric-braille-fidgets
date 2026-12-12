"""Shared configuration, analytic design checks and OpenSCAD invocation."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = ROOT / "src" / "parameters.scad"
FAMILIES = {1: "oval", 2: "paired_springs", 3: "horseshoe", 4: "paddles", 5: "ladder", 6: "spiral"}


def defaults():
    # Literal assignments are the single source of parameter defaults.
    values = {}
    for name, value in re.findall(r"^(\w+)\s*=\s*([^;]+);", PARAMETERS.read_text(), re.M):
        values[name] = json.loads(value)
    return values


def check(p):
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    reference = defaults()
    require(set(p) == set(reference), "Unknown or missing parameter")
    for key, value in p.items():
        if isinstance(reference[key], (int, float)) and not isinstance(reference[key], bool):
            require(type(value) in (int, float) and math.isfinite(value), f"{key} must be finite numeric")
    require(type(p["efficient"]) is bool, "efficient must be a boolean")
    require(p["family"] in FAMILIES and type(p["family"]) is int, "Unknown family")
    require(30 <= p["width"] <= 70 and 50 <= p["length"] <= 100, "Envelope out of range")
    require(12 <= p["head_depth"] <= p["length"]/3, "Invalid head_depth")
    require(0 < p["minimum_feature"] <= min(p["wall"], p["grip"]), "Structural features too thin")
    g = p["grip"] + p["reinforcement"]
    require(p["reinforcement"] >= 0 and g <= p["width"]/6, "Grip exceeds mechanism clearance")
    require(2*p["wall"] <= p["thickness"] <= 12, "Insufficient roof or excessive thickness")
    require(0 < p["edge_radius"] < min(p["wall"], g/2, p["thickness"]/2), "Rounding erodes structural features")
    require(0 < p["dot_diameter"] < min(p["dot_spacing_x"], p["dot_spacing_y"]), "Dots overlap")
    require(p["cell_pitch"] > p["dot_spacing_x"]+p["dot_diameter"], "Cells overlap")
    levels = p["relief_settings"]
    require(isinstance(levels, list) and len(levels)==3 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in levels), "Three positive relief settings required")
    require(type(p["relief_index"]) is int and 0 <= p["relief_index"] < 3, "Invalid relief_index")
    require(p["finishing_compensation"] >= 0 and relief(p) <= p["dot_diameter"], "Invalid relief compensation")
    require(0.2 <= p["dot_curvature"] <= 1, "dot_curvature must be between 0.2 and 1")
    require(p["guard_clearance"] >= p["dot_diameter"] and 0 < p["guard_height"] < relief(p), "Guard may obstruct reading")
    require(isinstance(p["cells"],list) and len(p["cells"])>0, "Empty cell sequence")
    for cell in p["cells"]:
        require(isinstance(cell,list) and all(type(d) is int and 1<=d<=6 for d in cell) and len(set(cell))==len(cell), "Invalid or duplicated dot number")
    require(any(p["cells"]), "At least one raised dot is required")
    bw, bd = reading_bounds(p)
    require(bw+2*p["guard_clearance"] <= p["width"]-2*p["edge_radius"], "Braille exceeds head width; enlarge width or shorten text")
    require(bd+2*p["guard_clearance"]+p["wall"] <= p["head_depth"]-2*p["edge_radius"], "Braille exceeds head depth")
    require(p["orientation"] in ("face_up","on_edge"), "Unknown orientation")
    require(type(p["resolution"]) is int and 12 <= p["resolution"] <= 128 and p["resolution"]%4==0, "resolution must be a multiple of four in [12,128]")
    # Prevent adjacent spring/ladder segments from merging at extreme settings.
    require((p["length"]-p["head_depth"])/6 > 1.5*g, "Insufficient mechanism clearance")
    if p["family"]==6:
        require(0.6*min(p["width"]/2-2*g,(p["length"]-p["head_depth"])/2-g)>g+p["minimum_feature"], "Spiral turns lack clearance")
    return p


def relief(p):
    return p["relief_settings"][p["relief_index"]] + p["finishing_compensation"]


def reading_bounds(p):
    w = (len(p["cells"])-1)*p["cell_pitch"]+p["dot_spacing_x"]+p["dot_diameter"]
    d = 2*p["dot_spacing_y"]+p["dot_diameter"]
    angle = math.radians(p["character_rotation"])
    return abs(math.cos(angle))*w+abs(math.sin(angle))*d, abs(math.sin(angle))*w+abs(math.cos(angle))*d


def dot_centers(p):
    result = []
    a = math.radians(p["character_rotation"])
    for i, cell in enumerate(p["cells"]):
        for n in cell:
            x = (i-(len(p["cells"])-1)/2)*p["cell_pitch"] + (-1 if n<=3 else 1)*p["dot_spacing_x"]/2
            y = (1-(n-1)%3)*p["dot_spacing_y"]
            result.append([x*math.cos(a)-y*math.sin(a), (p["length"]-p["head_depth"])/2+x*math.sin(a)+y*math.cos(a), p["thickness"]+relief(p)])
    return result


def transform(point, p, inverse=False):
    x,y,z = point
    if p["orientation"] == "face_up":
        return [x,y,z]
    return [x,z-p["length"]/2,p["thickness"]-y] if inverse else [x,p["thickness"]-z,y+p["length"]/2]


def parser(description):
    result = argparse.ArgumentParser(description=description)
    result.add_argument("--family", choices=[str(x) for x in FAMILIES]+["all"], default="all")
    result.add_argument("--text", default="a", help="Uncontracted Latin letters, integers and spaces; text must fit the head")
    result.add_argument("--preset", choices=("v1","v2","v3"), default="v3", help="Reconstruction preset, not a recovered historical version")
    result.add_argument("--set", action="append", default=[], metavar="NAME=JSON")
    result.add_argument("--out", type=Path, default=ROOT/"out")
    result.add_argument("--openscad", help="Path to OpenSCAD executable (or set OPENSCAD)")
    return result


def configurations(args):
    from encoding import encode
    p = defaults()
    presets = json.loads((ROOT/"presets/reconstruction.json").read_text())
    p.update(presets[getattr(args,"preset","v3")]["parameters"])
    p["cells"] = encode(args.text)
    for override in args.set:
        name, sep, value = override.partition("=")
        if not sep or name not in p or name in ("family","cells"):
            raise ValueError(f"Invalid override {override!r}; use --family and --text for family/cells")
        try:
            p[name] = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Override {name} must be JSON; quote string values") from exc
    for family in FAMILIES if args.family=="all" else [int(args.family)]:
        yield check(dict(p, family=family))


def executable(explicit=None):
    path = explicit or os.environ.get("OPENSCAD") or shutil.which("openscad")
    if not path and os.name=="nt":
        candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files"))/"OpenSCAD"/"openscad.com"
        if candidate.exists():
            path = str(candidate)
    if not path:
        local = ROOT/".tools"/"OpenSCAD-2026.11-RC1-x86-64"/"openscad.com"
        if local.exists():
            path = str(local)
    if not path:
        raise RuntimeError("OpenSCAD unavailable. Install OpenSCAD and pass --openscad PATH or set OPENSCAD. No STL was generated.")
    return path


def stem(p):
    return f"family_{p['family']:02d}_h{p['relief_index']}_{p['orientation']}_{'efficient' if p['efficient'] else 'baseline'}"


def write_source(p, directory):
    check(p)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory/(stem(p)+".scad")
    # Relative include keeps generated entrypoints relocatable with the repository.
    content = "\n".join(f"{k} = {json.dumps(v, allow_nan=False)};" for k,v in p.items())+"\n"
    include_path = Path(os.path.relpath(ROOT/"src/assembly.scad",directory)).as_posix()
    content += f'$fn = resolution;\ninclude <{include_path}>\n'
    path.write_text(content, encoding="utf-8")
    return path


def run_scad(source, destination, binary=None, options=()):
    command = [executable(binary), "--backend=Manifold", "-o",str(destination),*options,str(source)]
    if destination.suffix=='.stl':
        command[1:1]=['--export-format=asciistl']
    completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if completed.returncode or re.search(r"\b(ERROR|WARNING):", completed.stderr) or not destination.exists() or not destination.stat().st_size:
        destination.unlink(missing_ok=True)
        raise RuntimeError(f"OpenSCAD failed: {completed.stderr.strip()}")
    return completed.stderr


def write_manifest(p,destination,method='OpenSCAD CSG export'):
    manifest = {"parameters":p,"expected_dot_count":len(dot_centers(p)),
        "dot_apices_design_mm":dot_centers(p),"units":"mm",
        "generation_method":method,
        "stl_format":"ASCII, full-precision coordinates",
        "reconstruction":True,"physical_validation":False,
        "support_review_required":True,
        "material_note":"Compliance and fatigue require material-specific physical testing; rigid filament is not a substitute for a flexible material."}
    destination.with_suffix(".json").write_text(json.dumps(manifest,indent=2)+"\n")


def export(p, directory, binary=None):
    source = write_source(p,directory)
    destination = source.with_suffix(".stl")
    run_scad(source,destination,binary)
    write_manifest(p,destination)
    return destination


def cli(main):
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(str(exc)) from exc
