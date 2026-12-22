"""Measure the exported STL files layer by layer, the way they are printed. Run after case.py."""
from case import OUT, SEAT, HEAD_DEPTH, HEIGHT, PAD_Z, MOUNTS, BRASS, RING_ID, GLASS_R, BOLT_L
import numpy as np
from shapely import Point, Polygon
import trimesh

def section(part,h):
    result=Polygon()
    for path in part.section([0,0,1],[0,0,h]).discrete:
        result=result.symmetric_difference(Polygon(path[:,:2]))
    assert result.is_valid
    return result

def run():
    shell=trimesh.load_mesh(OUT/'front.stl')
    back=trimesh.load_mesh(OUT/'back.stl')
    depths=np.arange(.125,SEAT,.15)
    radii=[section(shell,z).distance(Point(0,0)) for z in depths]
    assert min(radii)>GLASS_R-.01
    print(len(depths),'front sections. Smallest unobstructed diameter',round(2*min(radii),3))
    assert np.isclose(back.bounds[1,2],HEIGHT-SEAT)
    # Board bolts are normal to the back. The back is flipped around X to print.
    pad_depth=HEIGHT-PAD_Z
    heights=np.r_[np.arange(.125,pad_depth,.15),HEAD_DEPTH-.01,HEAD_DEPTH+.01,pad_depth-.01]
    for h in heights:
        shape=section(back,h)
        for x,y in MOUNTS:
            c=Point(x,-y)
            clearance=shape.distance(c)
            if h<HEAD_DEPTH:
                assert clearance>=2.14,(h,clearance)
            else:
                assert 1.17<clearance<1.19
                external=c.buffer(1.65 if h>pad_depth-.8 else 2.12,quad_segs=96)
                seat=external-c.buffer(1.21,quad_segs=96)
                assert shape.covers(seat), (x,y,h)
        for x,y in BRASS[2:]:
            assert shape.covers(Point(x,-y).buffer(1.65,quad_segs=96))
    print('Head recesses, through holes, screw seats and lower pads pass at',len(heights),'sections')
    # Compare tip reach with the nominal 4 mm post height.
    # This is the nominal STEP insert height, not a measured usable thread depth.
    assert 4-(BOLT_L-(pad_depth-HEAD_DEPTH))>1
    print('Modeled screw extension',round(BOLT_L-pad_depth+HEAD_DEPTH,2),'mm')
if __name__=='__main__':run()
