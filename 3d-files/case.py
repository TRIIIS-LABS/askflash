"""The printed Askflash case, for the bare Waveshare ESP32-S3-Touch-AMOLED-1.43 board. All sizes in mm.

This is design revision 7, the third one printed. +Z points from the display to the phone. Looking at the
back of the case, the USB-C cable leaves at the bottom. Run it to write the STL files:

    python case.py                       standard back, print/standard
    ASKFLASH_LID=deep python case.py     deep back, print/deep
"""
from pathlib import Path
import math, os
import numpy as np
from manifold3d import CrossSection as Section, Manifold as Solid, OpType
import trimesh

HERE = Path(__file__).parent
TALL = os.getenv('ASKFLASH_LID','slim')=='deep'
OUT = HERE / 'print' / ('deep' if TALL else 'standard')
SEG = 256
OD = 55.0
FACE_OD = 48.70
GLASS_SEAT = .05    # nominal cover face, no shelf and no axial preload
BORE = 23.35          # retain insertion clearance above glass and around the flex
GLASS_R = 23.20       # 0.20 radial clearance over nominal cover
GUIDE_R = 1.93        # 0.18 radial clearance over nominal 3.50 posts
SEAT = 7.55           # front/rear split
HEIGHT = 15.55 if TALL else 14.20
CEILING = HEIGHT - .80
PAD_Z = GLASS_SEAT + 10.20
BAY_ROOF = CEILING + .15  # local indent inside the phone-facing wall
BAY_Z = BAY_ROOF - 4.50
BAY_X, BAY_Y, BAY_R = 27.60, 23.80, .95
OFFSET_Y = -2.75
BAY_WALL = 1.50
BARRIER_T = .20    # maximum PET film + adhesive thickness for mockup
POCKET_Z = 11.15
LID_H = HEIGHT-SEAT
RING_OD, RING_ID, RING_T = 55., 44.6, .8
RECESS = .50
RADIAL_GAP = .70
RING_Z = HEIGHT-RECESS
FLASH_H = .35  # two color layers plus two uninterrupted white layers in the recess
SCREW_R = 24.85
ANGLES = (90,220,320)
PILOT_D = 1.8
PILOT_START = 3.20
HEAD_D = 4.30
LAND = 2.25
BRASS = ((-15.75,11.6),(15.75,11.6),(-15.75,-11.5),(15.75,-11.6))
USB_W, USB_H, USB_CORNER = 11.6, 5.2, 2.05
USB_Z = 7.92
# With USB south the two north posts clear the bay. Use socket heads up to Ø4 × 2.
MOUNTS = BRASS[:2]
HEAD_DEPTH = 2.15
HEAD_Z = HEIGHT-HEAD_DEPTH
BOLT_L = 6.0 if TALL else 4.0
BOSS_R = 2.90
CAP_R = 2.15
PASS_R = 1.18
GUIDE_Z = HEIGHT-(6.65 if TALL else 5.30)
# The Askflash star: straight edges with a rounded stroke
MARK = [(57.4,4),(60.7,27.6),(75.6,26.5),(71.8,40.3),(91,49.5),
        (69.3,56.6),(72.5,70.1),(60.2,71),(54.3,92.6),(43,71.5),
        (28.9,78.5),(28.3,63.4),(9,60.7),(25,47.2),(16.5,35.3),
        (28.7,30.6),(28.3,10.9),(44.7,24.2)]


def box(x0,x1,y0,y1,z0,z1):
    return Solid.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))


def disk(r,z0,z1):
    return Solid.cylinder(z1-z0,r,quality=SEG).translate((0,0,z0))


def lathe(points):
    return Section([points]).revolve(SEG)


def radial(part,angle):
    return part.rotate((0,0,angle))


def flash(gap=0):
    path = Section([[((x-49.5)*.215,(48.5-y)*.215) for x,y in reversed(MARK)]])
    return path.offset(.645+gap,quality=48)


def holes(radius,z0,z1):
    cyl = Solid.cylinder(z1-z0,radius,quality=80).translate((SCREW_R,0,z0))
    return Solid.batch_boolean([radial(cyl,a) for a in ANGLES], OpType.Add)


def usb_body(w,h,r,center,stop):
    # Rounded plug in the XZ plane, extending out along -Y.
    profile=Section.square((w-2*r,h-2*r),center=True).offset(r,quality=80)
    return profile.extrude(38+stop).rotate((90,0,0)).translate((0,stop,center))


def ports():
    # Keep both buttons inside the sealed sidewall. Only a slim plug passes through.
    return usb_body(USB_W,USB_H,USB_CORNER,USB_Z,-21.6)


def header_pockets():
    # Relief in both side rails above the GPIO sockets.
    tool = Section.square((4.5,9.2),center=True).offset(.5,quality=48)
    return Solid.batch_boolean([
        tool.extrude(POCKET_Z-SEAT+.1).translate((x,0,SEAT-.1))
        for x in (-16.25,16.25)],OpType.Add)


def round_box(w,h,r,z0,z1,offset_x=0,offset_y=OFFSET_Y):
    shape=Section.square((w-2*r,h-2*r),center=True).offset(r, quality=48)
    return shape.extrude(z1-z0).translate((offset_x,offset_y,z0))


def bay():
    inside=round_box(BAY_X,BAY_Y,BAY_R,BAY_Z-.3,CEILING+.3)
    rail=round_box(BAY_X+2*BAY_WALL,BAY_Y+2*BAY_WALL,BAY_R+BAY_WALL,BAY_Z,CEILING+.12)
    rail -= inside
    # Remove the top left corner, provide a return path across the top rail.
    # View is from the component side with USB down. The lid flips for printing.
    rail -= box(-17,-4,2.,14.,BAY_Z-.5,CEILING+.5)
    rail -= header_pockets()
    # Keep an unobstructed path for the USB-C receptacle and RTC socket.
    if not TALL:
        rail -= box(-5.65,5.65,-19,-14.25,BAY_Z-.3,10.05)
        rail -= box(-17,-13.35,-9.6,-4.95,BAY_Z-.3,10.15)
        rail -= box(14.5,17,-10.65,-4.95,BAY_Z-.3,10.15)
        rail -= box(14.5,17,4.95,10.65,BAY_Z-.3,10.15)
    for x,y in BRASS:
        rail -= disk(2.25,BAY_Z-.5,CEILING+.5).translate((x,y,0))
    return rail


def guard():
    # Clearance test for a 27.3 x 26.4 mm non-metallic sheet. Not a printed part.
    film=round_box(27.30,26.40,1.10,BAY_Z-BARRIER_T,BAY_Z)
    if not TALL:
        # Keep the sheet over the full pouch but clear of projecting plugs.
        film -= box(-5.75,5.75,-19,-14.25,8,15)
        film -= box(-17,-4,8.65,15,8,15)
        film -= box(9.4,14.2,8.85,15,8,15)
    return film


def sweep(z):
    # Continuous slope at the pilot tips. The rear tangent meets the seam.
    r0, shoulder = FACE_OD/2, 26.62
    k = (OD/2-shoulder)*4.1/(SEAT-PILOT_START)
    if z <= PILOT_START:
        t=z/PILOT_START
        return r0+(shoulder-r0)*t+((shoulder-r0)-k*PILOT_START)*(t-t**3)/2
    t=max(0,(SEAT-z)/(SEAT-PILOT_START))
    return OD/2 - (OD/2-shoulder)*(.7*t**5+.3*t**2)


def housing():
    # Open, straight-through front with a small edge break at the build plate.
    outer=[(sweep(z),z) for z in np.linspace(0,SEAT-.15,68)]
    body=lathe([(GLASS_R+.12,0), *outer,(OD/2-.12,SEAT),(BORE,SEAT),
                (BORE,1.85),(GLASS_R,1.55),(GLASS_R,.18)])
    # Keep the display flex loose through insertion and at rest.
    body -= box(-23.35,-21.9,-6.2,6.2,2.35,SEAT+.2)
    return body-ports()-holes(PILOT_D/2,PILOT_START,SEAT+.5)


def mounts(radius,lo,hi):
    return Solid.batch_boolean([disk(radius,lo,hi).translate((x,y,0))
                                for x,y in MOUNTS],OpType.Add)


def board_screws():
    return mounts(2,HEAD_Z,HEAD_Z+2) + mounts(1,HEAD_Z-BOLT_L,HEAD_Z)


def back():
    # The sticker sits on an open shelf. Only the center registers the ring.
    inner=RING_ID/2-RADIAL_GAP
    lid=lathe([(0,CEILING),(22.55,CEILING),(22.55,SEAT+.25),
               (22.8,SEAT),(OD/2-.12,SEAT),(OD/2,SEAT+.15),(OD/2,RING_Z),(inner,RING_Z),
               (inner,HEIGHT),(0,HEIGHT)])
    # Reinforce screw wells on the inside, leaving the barrel untouched.
    lid += holes(2.75,SEAT,CEILING+.05) ^ disk(23.5,SEAT,CEILING+.05)
    # Rounded well with an open corner for the leads on the BAT side.
    # Keep adhesive and the insulating guard away from the aperture and posts.
    lid -= round_box(BAY_X,BAY_Y,BAY_R,CEILING-.1,BAY_ROOF)
    lid += bay()
    # Flat bearing surfaces at the tops of the four brass inserts.
    # Upper two are bolted. Lower two are supported and guided without fasteners.
    for x,y in BRASS:
        if (x,y) in MOUNTS:
            # The counterbore has a structural wall, including under its seat.
            # Leave a shoulder for the brass and then flare out toward the roof.
            boss=lathe([(0,PAD_Z),(1.72,PAD_Z),(1.72,PAD_Z+.15),
                        (BOSS_R,PAD_Z+.75),(BOSS_R,CEILING+.15),(0,CEILING+.15)])
            boss=boss.translate((x,y,0))
            if x<0:
                boss-=box(-13.1,-7,7,17,PAD_Z-.05,CEILING+.3)
            lid+=boss
        else:
            lid += disk(1.70,PAD_Z,CEILING+.05).translate((x,y,0))
        guide = lathe([(GUIDE_R+.30,GUIDE_Z),(3.15,GUIDE_Z),(3.15,CEILING+.10),
                       (GUIDE_R,CEILING+.10),(GUIDE_R,GUIDE_Z+.30)])
        guide = guide ^ box(-.70,4,0,4,GUIDE_Z-.2,CEILING+.2)
        if x<0: guide=guide.mirror((1,0,0))
        if y<0: guide=guide.mirror((0,1,0))
        lid += guide.translate((x,y,0))
    # The openings approach the edge of the white island. Scallop the
    # first 0.5 mm to avoid feather edges. Keep the ring shelf continuous.
    lid -= mounts(2.85,RING_Z,HEIGHT+.20)
    lid -= mounts(PASS_R,PAD_Z-.5,HEIGHT+1) + mounts(CAP_R,HEAD_Z,HEIGHT+1)
    lid -= holes(1.2,SEAT-.5,HEIGHT+1)+holes(HEAD_D/2,SEAT+LAND,HEIGHT+1)
    lid -= flash().extrude(FLASH_H+1).translate((0,0,HEIGHT-FLASH_H))
    return lid-ports()


def flip(solid):
    # Self-inverse. The skin and the yellow logo share the same first layer.
    return solid.rotate((180,0,0)).translate((0,0,HEIGHT))


def as_mesh(solid):
    obj = solid.to_mesh()
    mesh = trimesh.Trimesh(obj.vert_properties[:,:3], obj.tri_verts, process=True)
    mesh.update_faces(mesh.nondegenerate_faces(height=1e-6))
    mesh.remove_unreferenced_vertices()
    return mesh


def parts():
    logo=flash().extrude(FLASH_H).translate((0,0,HEIGHT-FLASH_H))
    return {'front':housing(), 'back':flip(back()), 'star':flip(logo)}


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    pieces = parts()
    for name,obj in pieces.items():
        mesh = as_mesh(obj)
        print(name, obj.status(), np.round(mesh.extents,3), round(mesh.volume/1000,2),
              'cc', mesh.is_volume,mesh.body_count)
        assert mesh.is_volume and mesh.body_count == 1
        mesh.export(OUT / (name+'.stl'))
