"""Build axis-aligned distorted sphere geometry with exact axial tips."""
import math


def vertices_faces(body, segments=96, rings=96):
    if segments<4 or rings<2: raise ValueError('mesh resolution')
    a,b,c=[v/6371000 for v in body['axes_m']]; s=body['skew']; direction=1 if body['id']=='A' else -1
    vertices=[]
    for i in range(rings+1):
        u=-math.cos(math.pi*i/rings); r=math.sin(math.pi*i/rings)
        x=direction*a*(u+s*(5*u**3-3*u)/2)
        for j in range(segments):
            angle=2*math.pi*j/segments
            vertices.append((x,b*r*math.cos(angle),c*r*math.sin(angle)))
    faces=[]
    for i in range(rings):
        for j in range(segments):
            k=i*segments+j; l=i*segments+(j+1)%segments
            faces.append((k,l,l+segments,k+segments) if direction==1 else (l,k,k+segments,l+segments))
    return vertices,faces
