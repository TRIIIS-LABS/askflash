"""Check that the board, screws, ring and battery fit inside the case, without touching.

    python check.py ESP32-S3-Touch-AMOLED-1_43.stp

The board model belongs to Waveshare and is not included here. Download it from their page, linked in
README.md. Run case.py first. This also needs cadquery-ocp-novtk 8.0.1.1.0.
"""
import sys
from case import board_screws, mounts, BOSS_R, MOUNTS, HEAD_Z, HEAD_DEPTH, BOLT_L, PASS_R, CAP_R, GUIDE_Z, round_box, BAY_R
import numpy as np
from case import GLASS_R, GUIDE_R, BAY_ROOF, FLASH_H, TALL, BAY_Z, BAY_X, BAY_Y, OFFSET_Y, guard, BARRIER_T, RADIAL_GAP
from case import OD, PAD_Z, BRASS, usb_body, sweep, BORE, POCKET_Z, header_pockets
from case import OUT, HERE, SEAT, parts, box, LAND, holes, PILOT_D, flip, disk, GLASS_SEAT, \
    HEIGHT, CEILING, RING_Z, RING_OD, RING_ID, RING_T, SCREW_R, HEAD_D, PILOT_START
import trimesh
import shapely
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS
from OCP.TopLoc import TopLoc_Location

def board(source):
    reader=STEPControl_Reader()
    reader.ReadFile(str(source))
    assert reader.TransferRoots()
    shape=reader.OneShape()
    BRepMesh_IncrementalMesh(shape,.015,False,.12,True)
    solids=TopExp_Explorer(shape,TopAbs_SOLID)
    idx=-1
    while solids.More():
        idx+=1
        # J8 and J10, the I2C and UART sockets, come off the board to make room for the battery.
        # The model holds each of them twice, in detail and simplified.
        if idx in (11,12,278,279):
            solids.Next()
            continue
        faces=TopExp_Explorer(solids.Current(),TopAbs_FACE)
        pts=[]
        while faces.More():
            loc=TopLoc_Location()
            f=TopoDS.Face(faces.Current())
            t=BRep_Tool.Triangulation_s(f,loc)
            if t:
                for i in range(1,t.NbNodes()+1):
                    x,y,z=t.Node(i).Transformed(loc.Transformation()).Coord()
                    pts.append((y,x,1.9-z))
            faces.Next()
        solids.Next()
        if not pts: continue
        yield np.array(pts) + [0,0,GLASS_SEAT-.8]

def check(points):
    solids=parts()
    for key in solids:
        path=OUT/(key+'.stl')
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and mesh.body_count==1, path
        assert abs(mesh.bounds[0,2])<.001
        assert abs(mesh.volume-solids[key].volume())<.005
    shell,lid,mark=solids.values()
    lid=flip(lid)
    mark=flip(mark)
    case=shell+lid+mark
    assert len(case.decompose())==1 and case.status().name=='NoError'
    assert (shell^lid).volume()<1e-6 and (lid^mark).volume()<1e-6
    ring=disk(RING_OD/2,RING_Z,RING_Z+RING_T)-disk(RING_ID/2,0,HEIGHT+2)
    assert (case^ring).volume()<1e-6
    assert RING_Z+RING_T>HEIGHT
    assert RING_ID/2 < SCREW_R-HEAD_D/2 < SCREW_R+HEAD_D/2 < RING_OD/2
    assert abs(OD-RING_OD)<1e-8 and abs(RING_Z+RING_T-(15.85 if TALL else 14.50))<1e-8
    assert OD/2-SCREW_R-HEAD_D/2>.499
    assert np.isclose(case.bounding_box()[3],OD/2)
    # Every critical print plane falls on the 0.20 + n x 0.15 mm layer grid.
    for depth in (HEAD_DEPTH, HEIGHT-GUIDE_Z, FLASH_H, HEIGHT-BAY_ROOF, HEIGHT-BAY_Z, HEIGHT-PAD_Z, PILOT_START, SEAT, HEIGHT-POCKET_Z, HEIGHT-CEILING,
                  HEIGHT-RING_Z, HEIGHT-SEAT-LAND, HEIGHT-SEAT):
        assert np.isclose((depth-.2)/.15,round((depth-.2)/.15)), depth
    under=SEAT+LAND
    screws=holes(2,under,under+2)+holes(1,under-6,under)
    assert under+2 < RING_Z and under-6>PILOT_START
    assert ((lid+ring)^screws).volume()<1e-6
    assert ((shell^screws)-holes(1.01,under-6,SEAT)).volume()<1e-6
    assert (shell^holes(PILOT_D/2,PILOT_START,SEAT)).volume()<1e-6
    # Screw heads stay below the lid. Tip exposure is measured from the
    # bearing face. Only the two designated M2 threads may receive shanks.
    direct=board_screws()
    grip=HEAD_Z-PAD_Z
    bite=BOLT_L-grip
    assert np.isclose(bite,2.85 if TALL else 2.20)
    assert 1.99 < bite < 3 and np.isclose(HEIGHT-HEAD_Z-2,.15)
    assert max(np.hypot(*p) for p in MOUNTS)+CAP_R < RING_ID/2-.5
    assert ((case+ring+screws)^direct).volume()<1e-6
    stock=mounts(CAP_R,PAD_Z+.8,HEAD_Z)-mounts(PASS_R,PAD_Z+.75,HEAD_Z+.1)
    assert (stock-lid).volume()<1e-6
    assert (mounts(1.69,PAD_Z,PAD_Z+.12)-mounts(PASS_R,PAD_Z-.05,PAD_Z+.2)-lid).volume()<1e-6
    assert (mounts(CAP_R,HEAD_Z,HEIGHT+.2)^lid).volume()<1e-6
    fullbay=round_box(BAY_X,BAY_Y,BAY_R,BAY_Z,BAY_ROOF)
    assert ((case+direct)^fullbay).volume()<1e-6
    print('M2 x',BOLT_L,'board screw plastic grip',round(grip,2),'thread engagement', round(bite,2),'recess and full battery bay clear')
    # Check the overmold at the actual receptacle centerline from STEP.
    for dx in (-.10,.10):
        for dz in (-.15,.0,.15):
            cable=usb_body(11.,4.6,1.8,7.92+dz,-22.5).translate((dx,0,0))
            assert (case^cable).volume()<1e-6
    assert (lid^header_pockets()).volume()<1e-6
    assert HEIGHT-POCKET_Z>=.349 and HEIGHT-CEILING>=.799
    assert min(sweep(z) for z in np.linspace(PILOT_START,SEAT,120))-SCREW_R-PILOT_D/2>.78
    assert SCREW_R-PILOT_D/2-BORE>.599
    print('Case, logo, ring, M2 heads, pilot walls, header pockets and 11 x 4.6 rounded USB envelope OK')
    print('STEP solid vertices',len(points),'bounds',points.min(axis=0),points.max(axis=0))
    x,y,z=points.T
    assert abs(z.max()-10.75)<.01 and z.max()<POCKET_Z
    # Maximum of all parts except the two tall headers.
    headers=(abs(x)>=13.99)&(abs(x)<=18.51)&(abs(y)<=4.61)
    assert np.isclose(z[~headers].max(),10.25)
    assert CEILING>z[~headers].max()
    print('Top with/without headers',z.max(),z[~headers].max())
    assert np.isclose(PAD_Z-z[~headers].max(),0)
    assert np.isclose(POCKET_Z-z.max(),.40)
    for bx,by in BRASS:
        assert np.isclose(z[np.hypot(x-bx,y-by)<1.76].max(),PAD_Z)
    glass=points[z<1.2]
    rad=np.hypot(*glass[:,:2].T)
    assert np.isclose(glass[:,2].min(),.05)
    # No overlap over the display even if seated from the front.
    assert (disk(GLASS_R-.01,-1,SEAT+.01)^shell).volume()<1e-6
    print('Face setback',GLASS_SEAT,'full-height clear bore',2*GLASS_R)
    # Leave space for a 26 x 22.24 x 3.46 mm rigid gauge and 1.04 mm height reserve.
    # +/-0.35 mm total lateral allowance on all walls including corner rounding.
    dummy=box(-13.35,13.35,OFFSET_Y-11.47,OFFSET_Y+11.47,BAY_Z,BAY_ROOF)
    assert np.isclose(BAY_ROOF-BAY_Z-3.46,1.04)
    assert np.isclose(HEIGHT-BAY_ROOF,.65)
    assert np.isclose(HEIGHT-BAY_ROOF-FLASH_H,.30)
    assert np.isclose(GLASS_R-rad.max(),.20)
    assert np.isclose(GUIDE_R-1.75,.18)
    film=guard()
    connector=box(-13.25,-5.00,6.0 if TALL else 8.85,14.7,6.25,10.05)
    # Approximate path for the wires exiting via the BAT-side gate. Actual bends need a bench check.
    lead=box(-12.9,-6.0,10.75,13.8,9.8,12.9)+box(-12.9,-6.0,8.75,13.8,11.2,12.9)
    for key,obj in dict(dummy=dummy,film=film,plug=connector,lead=lead).items():
        clash=((case+screws+direct)^obj)
        assert clash.volume()<1e-6,(key,clash.volume(),clash.bounding_box())
    assert (dummy^film).volume()<1e-6 and (connector^film).volume()<1e-6
    assert (lead^film).volume()<1e-6
    assert np.isclose(RADIAL_GAP,.70)
    print('Pocket, sheet, clear BAT body + assumed mated plug to 10.05 mm and open lead passage OK')

    # The STEP U1 body is too short. Add its actual package height limit,
    # referenced directly to the screw seats.
    flash_limit=6.25+2.16
    flash_envelope=box(-2.2,6.6,-10.9,-4.7,6.25,flash_limit)
    assert ((film+case+dummy)^flash_envelope).volume()<1e-6
    print('Guard above corrected U1 height', round(BAY_Z-BARRIER_T-flash_limit,2),'mm')
    assert BAY_Z-BARRIER_T-flash_limit>.28
    assert (dummy^connector).volume()<1e-6
    assert (dummy^lead).volume()<1e-6
    assert BAY_X>=27.60 and BAY_Y>=23.80
    ring_land=RING_ID-2*RADIAL_GAP
    assert abs(ring_land-43.20)<1e-5
    # Check sampled surface vertices in 0.05 mm Z bins.
    points_at_thread=np.zeros(len(z),bool)
    for bx,by in MOUNTS:
        points_at_thread |= (np.hypot(x-bx,y-by)<1.76) & (z>PAD_Z-3.1)
    for obj,name in [(shell,'shell'),(lid,'lid'),(direct,'board bolts'),(screws,'screws'),(film,'film'),(dummy,'pocket')]:
        fails=[]
        # Sample immediately below the brass bearing faces, where contact is intended.
        zp=z-.001
        bins=np.floor((zp+1e-6)*20).astype(int)
        for level in np.unique(bins):
            loops=obj.slice((level+.5)/20).to_polygons()
            if not loops: continue
            geometry=shapely.Polygon()
            for loop in loops:
                geometry=geometry.symmetric_difference(shapely.Polygon(loop))
            sel=(bins==level)
            if name=='board bolts': sel &= ~points_at_thread
            # Include a 0.10 mm lateral tolerance for assembly misalignment.
            mask=shapely.contains_xy(geometry.buffer(.1),x[sel],y[sel])
            if mask.any(): fails.append(points[sel][mask])
        if fails:
            bad=np.vstack(fails)
            print(name,len(bad),'overlaps',bad.min(axis=0),bad.max(axis=0))
            raise ValueError('Check interference')
        print(name,'clear at sampled vertices')

if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit(__doc__)
    check(np.vstack(list(board(sys.argv[1]))))
