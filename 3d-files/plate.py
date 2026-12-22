"""Write everything a printer needs into print/: 3MF files with both colors in place, the paper template
for the insulating sheet and the battery dummy. Run case.py for both backs first.

The 3MF files hold shapes, names and colors only. There are no printer, filament or account settings in them.
"""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
import trimesh
from case import HERE, OUT, TALL, guard, BAY_Z

NAME = 'deep' if TALL else 'standard'
DUMMY = (26.0, 22.24, 3.46)   # the battery measured for this case, without its wires or seams
WHITE, YELLOW = 0, 1

def solid(number, name, color, mesh):
    points = ''.join(f'<vertex x="{x:.6g}" y="{y:.6g}" z="{z:.6g}"/>' for x, y, z in mesh.vertices)
    faces = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
    return (f'<object id="{number}" type="model" name="{name}" pid="1" pindex="{color}">'
            f'<mesh><vertices>{points}</vertices><triangles>{faces}</triangles></mesh></object>\n')

def project(path):
    front, back, star = (trimesh.load_mesh(OUT / f'{n}.stl') for n in ('front', 'back', 'star'))
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             f'<metadata name="Title">Askflash case, {NAME} back</metadata>\n<resources>\n'
             '<basematerials id="1"><base name="White" displaycolor="#F3EFE4"/><base name="Yellow" displaycolor="#FFD039"/></basematerials>\n'
             + solid(2, 'Front', WHITE, front) + solid(3, 'Back', WHITE, back) + solid(4, 'Star', YELLOW, star) +
             '<object id="5" type="model" name="Back with star"><components><component objectid="3"/><component objectid="4"/></components></object>\n'
             '</resources>\n<build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 40 40 0"/>'
             '<item objectid="5" transform="1 0 0 0 1 0 0 0 1 104 40 0"/></build>\n</model>\n')
    parts = {
        '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        '_rels/.rels': '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        '3D/3dmodel.model': model}
    with ZipFile(path, 'w') as z:
        for name, text in parts.items():   # a fixed date, so that the same shapes give the same file
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0)); info.compress_type = ZIP_DEFLATED
            z.writestr(info, text)
    # Read it back and compare with the STL files.
    scene = trimesh.load_scene(path)
    volumes = sorted(m.volume for m in scene.dump())
    assert np.allclose(volumes, sorted(m.volume for m in (front, back, star)), rtol=1e-5), volumes
    print(path.name, 'read back, 3 closed parts, sizes match')

def template(path):
    """Seen with the back lying open and its USB-C end at the bottom, mirrored it fits too."""
    outline, = guard().slice(BAY_Z - .1).to_polygons()
    points = ' '.join(f'{30 + x:.3f},{19 - y:.3f}' for x, y in outline)
    path.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="59mm" viewBox="0 0 60 59">
<rect width="60" height="59" fill="#fff"/>
<g fill="none" stroke="#202124" stroke-width=".1"><polygon points="{points}"/><path d="M20 46H40M20 45V47M40 45V47"/></g>
<g font-family="Arial, sans-serif" fill="#202124" text-anchor="middle" font-size="2.4">
<text x="30" y="5">Insulating sheet, {NAME} back. Battery plug end</text><text x="30" y="39">USB-C end</text>
<text x="30" y="51">This line is 20 mm when printed at 100%</text><text x="30" y="56">Seen from the component side of the board</text></g></svg>
''')

if __name__ == '__main__':
    project(HERE / 'print' / f'askflash-case-{NAME}.3mf')
    template(HERE / 'print' / f'insulating-sheet-{NAME}.svg')
    block = trimesh.creation.box(extents=DUMMY)
    block.apply_translation([0, 0, DUMMY[2] / 2])
    block.export(HERE / 'print/battery-dummy.stl')
