"""Pike 3D local setup. Default checks run offline. Python 3.11+ recommended."""
import argparse
import os
from pathlib import Path
import shutil
import json
import subprocess
import sys
import tempfile
import venv
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / 'tools'
ENV = ROOT / '.print-env'
PYTHON = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
SOURCES = {
    'KvashaIhor/print-studio': 'bda70052d8d9494ff5cec1d5b4eee3e3735eba33',
    'woolimi/partproof': 'c94748022eabb9bd0de6e0c483dda6cd76d0888c',
    'woolimi/bambu-3mf': 'b68db5fd9c3643ed9d37292c07db78fb3f060b2c',
    'kennetek/gridfinity-rebuilt-openscad': '910e22d8607fd7f5f51ad5e5cbc5287a76810bfd',
}


def run(*args):
    subprocess.run(args, check=True, cwd=ROOT)


def get_source(repo, revision, fetch):
    target = TOOLS / repo.split('/')[1]
    if fetch and not target.exists():
        TOOLS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TOOLS) as tmp:
            run('git', 'init', '-q', tmp)
            run('git', '-C', tmp, 'fetch', '-q', '--depth=1',
                f'https://github.com/{repo}.git', revision)
            run('git', '-C', tmp, 'checkout', '-q', '--detach', revision)
            Path(tmp).rename(target)
    if not (target / '.git').is_dir():
        print(repo, 'missing')
        return False
    head = subprocess.check_output(['git', '-C', target, 'rev-parse', 'HEAD'], text=True).strip()
    changed = subprocess.check_output(['git', '-C', target, 'status', '--porcelain'])
    ok = head == revision and not changed
    print(repo, head[:10], 'verified' if ok else 'different or modified copy')
    return ok


def test_plate(exe):
    # Keep tests separate from the user's files, including on repeat runs.
    folder = Path(tempfile.mkdtemp(prefix='plate-test-', dir=ROOT))
    output = folder / 'plate.3mf'
    run(exe, '-o', output, ROOT / 'plate.scad')
    with zipfile.ZipFile(output) as z:
        model = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.model'))))
    verts = [tuple(float(v.get(k)) for k in 'xyz') for v in model.findall('.//{*}vertex')]
    dims = [max(axis)-min(axis) for axis in zip(*verts)]
    ring = [(x,y,z) for x,y,z in verts if 0.001 < x < 29.999]
    if (model.get('unit', 'millimeter') != 'millimeter' or dims != [30,20,3]
            or len(ring) < 6 or {z for x,y,z in ring} != {0,3}
            or any(abs(((x-15)**2+(y-10)**2)**0.5-2.5) > 0.01 for x,y,z in ring)):
        raise ValueError('Unexpected plate or hole dimensions')
    print('Verified OpenSCAD 3MF dimensions and hole vertices. Unsliced:', output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='download four public sources via Git')
    parser.add_argument('--install', action='store_true', help='fetch and install Python tools in .print-env')
    args = parser.parse_args()
    print('Python', sys.version.split()[0])
    for name in ['git', 'blender', 'freecad', 'bambu-studio', 'BambuStudio', 'solidcraft', 'uv']:
        if path := shutil.which(name):
            print('Found on PATH:', path)
    candidates = [os.getenv('OPENSCAD_PATH'), shutil.which('openscad'),
                  '/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD',
                  r'C:\Program Files\OpenSCAD\openscad.com']
    exe = next((p for p in candidates if p and Path(p).is_file()), None)
    if exe:
        test_plate(exe)
    else:
        print('OpenSCAD not found. Install it or set OPENSCAD_PATH to its executable.')
    checks = [get_source(r, rev, args.fetch or args.install) for r, rev in SOURCES.items()]
    if args.install:
        if not all(checks):
            raise SystemExit('Use a fresh kit for installation. Existing source folders were preserved.')
        if not ENV.exists():
            venv.create(ENV, with_pip=True)
        run(PYTHON, '-m', 'pip', 'install', '-r', TOOLS / 'print-studio/requirements.txt',
            TOOLS / 'bambu-3mf', TOOLS / 'partproof')
    if PYTHON.exists():
        run(PYTHON, '-c', 'import build123d, trimesh, manifold3d, bambu3mf, partproof; print("CAD imports passed")')
        run(PYTHON, '-m', 'pip', 'check')
        run(PYTHON.parent / ('partproof.exe' if os.name == 'nt' else 'partproof'), '--help')
        if all(checks):
            folder = Path(tempfile.mkdtemp(prefix='cad-test-', dir=ROOT))
            mesh = folder / 'plate.stl'
            run(PYTHON, '-c', 'import build123d as b, sys; b.export_stl(b.Box(30,20,3)-b.Cylinder(2.5,5),sys.argv[1])', mesh)
            skill = TOOLS / 'print-studio/skills/print-studio'
            # Test the geometry only. Never use example presets for a user's print.
            env = dict(os.environ, PRINT_STUDIO_CONFIG=str(skill / 'config/printer.example.json'))
            result = subprocess.check_output([PYTHON, skill / 'scripts/check_mesh.py', mesh, '--json'],
                                             cwd=folder, env=env, text=True)
            report = json.loads(result)
            if not report['watertight'] or report['extents_mm'] != [30,20,3] or report['bodies'] != 1:
                raise ValueError('CAD test mesh failed verification')
            print('Verified build123d and print-studio mesh check:', mesh)
    else:
        print('Local Python tools environment has not been created.')
    print('Check app connections, printer profiles and slicing separately.')


if __name__ == '__main__':
    main()
