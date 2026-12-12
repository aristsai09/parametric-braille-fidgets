"""STL topology and surface checks; no physical performance inference."""
import math
from pathlib import Path
import struct
import numpy as np


def write_stl(path, mesh):
    # ASCII preserves float64 coordinates; binary float32 can collapse tiny
    # valid triangulation facets into open boundaries on rounded CSG surfaces.
    with Path(path).open('w',encoding='ascii',newline='\n') as output:
        output.write('solid braille_fidget_mm\n')
        for tri in mesh:
            normal=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            magnitude=np.linalg.norm(normal)
            if magnitude==0:
                raise ValueError('Cannot export a degenerate triangle')
            normal/=magnitude
            output.write('facet normal '+' '.join(repr(float(v)) for v in normal)+'\nouter loop\n')
            for vertex in tri:
                output.write('vertex '+' '.join(repr(float(v)) for v in vertex)+'\n')
            output.write('endloop\nendfacet\n')
        output.write('endsolid braille_fidget_mm\n')


def relief_variant(mesh, reference, target):
    """Map the exposed dot caps affinely in Z, then apply the printing rotation."""
    from common import check, dot_centers, relief
    check(reference)
    check(target)
    allowed={'relief_index','orientation'}
    if reference['orientation']!='face_up' or any(reference[k]!=target[k] for k in reference if k not in allowed):
        raise ValueError('Variants may change only relief index and orientation from a face-up reference')
    result=mesh.copy()
    vertices=result.reshape(-1,3)
    is_dot=np.zeros(len(vertices),dtype=bool)
    for x,y,z in dot_centers(reference):
        is_dot |= np.linalg.norm(vertices[:,:2]-[x,y],axis=1)<=reference['dot_diameter']/2+1e-5
    is_dot &= vertices[:,2]>reference['thickness']+1e-7
    vertices[is_dot,2]=reference['thickness']+(vertices[is_dot,2]-reference['thickness'])*relief(target)/relief(reference)
    if target['orientation']=='on_edge':
        y=vertices[:,1].copy()
        vertices[:,1]=target['thickness']-vertices[:,2]
        vertices[:,2]=y+target['length']/2
    return result


def read_stl(path):
    data = Path(path).read_bytes()
    if len(data)>=84 and len(data)==84+50*struct.unpack_from("<I",data,80)[0]:
        count = struct.unpack_from("<I",data,80)[0]
        triangles = [struct.unpack_from("<9f",data,84+50*i+12) for i in range(count)]
    else:
        vertices=[]
        for line in data.decode("ascii").splitlines():
            fields=line.split()
            if fields and fields[0]=="vertex":
                if len(fields)!=4:
                    raise ValueError("Malformed ASCII STL vertex")
                vertices.extend(float(x) for x in fields[1:])
        if not vertices or len(vertices)%9:
            raise ValueError("Malformed or empty STL")
        triangles = vertices
    mesh = np.asarray(triangles,dtype=float).reshape(-1,3,3)
    if not len(mesh) or not np.isfinite(mesh).all():
        raise ValueError("Empty or nonfinite STL")
    return mesh


def inspect(mesh):
    vertices, indices = np.unique(mesh.reshape(-1,3),axis=0,return_inverse=True)
    faces=indices.reshape(-1,3)
    edges={}
    incident=[set() for _ in vertices]
    degenerate=0
    for i,face in enumerate(faces):
        for vertex in face:
            incident[vertex].add(i)
        if len(set(face))<3 or np.linalg.norm(np.cross(mesh[i,1]-mesh[i,0],mesh[i,2]-mesh[i,0]))==0:
            degenerate+=1
        for a,b in zip(face,np.roll(face,-1)):
            edges.setdefault((min(a,b),max(a,b)),[]).append((i,1 if a<b else -1))
    neighbors=[set() for _ in faces]
    bad_edges=0
    winding=0
    for edge_faces in edges.values():
        if len(edge_faces)!=2:
            bad_edges+=1
        elif edge_faces[0][1]==edge_faces[1][1]:
            winding+=1
        ids=[entry[0] for entry in edge_faces]
        for face in ids:
            neighbors[face].update(set(ids)-{face})
    def connected(group):
        remaining=set(group)
        count=0
        while remaining:
            count+=1
            stack=[remaining.pop()]
            while stack:
                found=neighbors[stack.pop()] & remaining
                remaining.difference_update(found)
                stack.extend(found)
        return count
    bad_vertices=sum(connected(group)!=1 for group in incident)
    signed=float(np.einsum('ij,ij->i',mesh[:,0],np.cross(mesh[:,1],mesh[:,2])).sum()/6)
    components=connected(range(len(faces)))
    errors=[]
    for failure,message in ((degenerate,"Degenerate triangles"),(bad_edges,"Non-watertight or nonmanifold edges"),
                            (winding,"Inconsistent winding"),(bad_vertices,"Nonmanifold vertices"),
                            (components!=1,"Unexpected disconnected shells"),(signed<=0,"Nonpositive oriented volume")):
        if failure:
            errors.append(message)
    return {"triangles":len(faces),"volume_mm3":signed,"bounds_mm":[mesh.min(axis=(0,1)).tolist(),mesh.max(axis=(0,1)).tolist()],
        "components":components,"watertight":bad_edges==0,"manifold":bad_edges==0 and bad_vertices==0,
        "consistent_winding":winding==0,"errors":errors}


def surface_heights(mesh, x, y):
    """Intersect an infinite vertical ray with every triangle, using barycentric XY weights."""
    a,b,c=mesh[:,0],mesh[:,1],mesh[:,2]
    denominator=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
    valid=np.abs(denominator)>1e-12
    a,b,c,denominator=a[valid],b[valid],c[valid],denominator[valid]
    u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/denominator
    v=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/denominator
    valid=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
    return (u*a[:,2]+v*b[:,2]+(1-u-v)*c[:,2])[valid]


def geometric_checks(mesh,p,tolerance=0.03):
    from common import check, dot_centers, relief
    check(p)
    design=mesh.copy()
    if p["orientation"]=="on_edge":
        design[:,:,1]=mesh[:,:,2]-p["length"]/2
        design[:,:,2]=p["thickness"]-mesh[:,:,1]
    errors=[]
    lower,upper=design.min(axis=(0,1)),design.max(axis=(0,1))
    expected_lower=np.array([-p["width"]/2,-p["length"]/2,0])
    expected_upper=np.array([p["width"]/2,p["length"]/2,p["thickness"]+relief(p)])
    if not (np.allclose(lower,expected_lower,atol=tolerance,rtol=0) and np.allclose(upper,expected_upper,atol=tolerance,rtol=0)):
        errors.append("Mesh dimensions differ from design envelope")
    if abs(mesh[:,:,2].min())>tolerance:
        errors.append("Print orientation is not grounded")
    measured=[]
    centers=dot_centers(p)
    # Measure each apex and footprint against the actual exported triangles.
    for x,y,z in centers:
        heights=surface_heights(design,x,y)
        top=max(heights,default=-math.inf)
        measured.append(top-p["thickness"] if math.isfinite(top) else None)
        if abs(top-z)>tolerance:
            errors.append("Missing dot or incorrect relief")
        if p["efficient"]:
            below=heights[heights<=p["thickness"]+tolerance]
            if len(below) and p["thickness"]-min(below)<p["wall"]-tolerance:
                errors.append("Reading roof thinner than configured wall")
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            inside=surface_heights(design,x+dx*p["dot_diameter"]*0.4,y+dy*p["dot_diameter"]*0.4)
            if max(inside,default=-math.inf)<=p["thickness"]+tolerance:
                errors.append("Dot footprint is undersized")
            gap=min(p['dot_spacing_x']-p['dot_diameter'],p['dot_spacing_y']-p['dot_diameter'],
                    p['cell_pitch']-p['dot_spacing_x']-p['dot_diameter'])
            outside_radius=p['dot_diameter']/2+gap/4
            outside=surface_heights(design,x+dx*outside_radius,y+dy*outside_radius)
            if max(outside,default=-math.inf)>p['thickness']+tolerance:
                errors.append('Dot footprint is oversized')
    apex_vertices=design.reshape(-1,3)
    apex_vertices=apex_vertices[np.abs(apex_vertices[:,2]-expected_upper[2])<=1e-4]
    apices=np.unique(np.round(apex_vertices[:,:2],4),axis=0)
    if len(apices)!=len(centers):
        errors.append("Unexpected apex count")
    elif len(apices):
        matched=[]
        for center in centers:
            distances=np.linalg.norm(apices-np.array(center[:2]),axis=1)
            matched.append(apices[distances.argmin()])
            if distances.min()>tolerance:
                errors.append("Dot center position or spacing differs from specification")
        for i in range(len(centers)):
            for j in range(i):
                expected=np.linalg.norm(np.array(centers[i][:2])-centers[j][:2])
                measured_distance=np.linalg.norm(matched[i]-matched[j])
                if abs(measured_distance-expected)>tolerance:
                    errors.append('Dot center-to-center distance differs from specification')
    return {"dot_count_expected":len(centers),"dot_count_measured":len(apices),
        "measured_relief_mm":measured,"errors":sorted(set(errors)),
        "limitations":["Structural thickness is constrained analytically, not proven globally on mesh.",
            "Self-intersection detection and physical readability/fatigue are not established.",
            "The 0.10 mm median absolute relief-error target requires physical measurements."]}
