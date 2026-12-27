"""Interactive local CAD setup. Run with --scan for inventory only."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from check_tools import ROOT, SOURCES, PYTHON, TOOLS, ENV

SKILLS = {
    'CAD and mesh checks': 'print-studio/skills/print-studio/SKILL.md',
    'Assembly checks': 'partproof/SKILL.md',
    '3MF packaging': 'bambu-3mf/SKILL.md',
    'Custom bins': 'gridfinity-rebuilt-openscad/README.md',
}


def first_request(found):
    """Plan the next action from local files without running downloaded code."""
    missing = []
    for job, relative in SKILLS.items():
        path = TOOLS / relative
        if path.is_file():
            print(job, path)
        else:
            missing.append(job)
    libs = [ENV / 'Lib/site-packages', *ENV.glob('lib/python*/site-packages')]
    for package in ('build123d', 'trimesh', 'manifold3d', 'bambu3mf', 'partproof'):
        if not any(list(lib.glob(package + '-*.dist-info')) for lib in libs):
            missing.append(package)
    if missing or not PYTHON.is_file():
        print('Missing workspace components:', ', '.join(missing) or 'Python interpreter')
        if not found['Git']:
            print('Git is required to fetch the toolkit.')
        print('With approval, fetch', ', '.join(SOURCES), 'and install dependencies in .print-env.')
        print('After approval run:', subprocess.list2cmdline([sys.executable, 'check_tools.py', '--install']))
    else:
        print('Reuse workspace tools with', PYTHON, 'and verify outputs for this job.')
    print('Verify a test export before the first build. If blocked, follow GUIDED SETUP in print-guide.txt.')


# PATH aliases, macOS bundle executable, Windows path, winget ID, brew name, Linux package
APPS = {
    'Git': (['git'], '', 'Git/cmd/git.exe', 'Git.Git', 'git', 'git'),
    'OpenSCAD': (['openscad'], 'OpenSCAD/OpenSCAD', 'OpenSCAD/openscad.com',
                 'OpenSCAD.OpenSCAD', 'openscad', 'openscad'),
    'uv': (['uv'], '', '', 'astral-sh.uv', 'uv', ''),
    'FreeCAD': (['freecad', 'FreeCAD'], 'FreeCAD/FreeCAD', 'FreeCAD*/bin/FreeCAD.exe',
                'FreeCAD.FreeCAD', 'freecad', 'freecad'),
    'Blender': (['blender'], 'Blender/Blender', 'Blender Foundation/Blender*/blender.exe',
                'BlenderFoundation.Blender', 'blender', 'blender'),
    'Bambu Studio': (['bambu-studio', 'BambuStudio', 'bambu-studio-bin'], 'BambuStudio/BambuStudio',
                     'Bambu Studio/bambu-studio.exe', 'BambuLab.BambuStudio', 'bambu-studio', ''),
}


def find(name, system):
    aliases, bundle, pattern, *_ = APPS[name]
    if name == 'OpenSCAD' and os.getenv('OPENSCAD_PATH'):
        exe = Path(os.environ['OPENSCAD_PATH'])
        if exe.is_file():
            return str(exe.absolute())
    for alias in aliases:
        if exe := shutil.which(alias):
            return os.path.abspath(exe)
    if system == 'Darwin' and bundle:
        for base in [Path('/Applications'), Path.home() / 'Applications']:
            exe = base / bundle.replace('/', '.app/Contents/MacOS/')
            if exe.is_file():
                return str(exe)
    if system == 'Windows' and pattern:
        for exe in Path(os.getenv('ProgramFiles', 'C:/Program Files')).glob(pattern):
            if exe.is_file():
                return str(exe)
    if system == 'Linux' and name == 'Bambu Studio':
        for base in [Path.home() / '.local/share', Path('/var/lib')]:
            if (base / 'flatpak/app/com.bambulab.BambuStudio').exists():
                return 'Flatpak com.bambulab.BambuStudio'


def installer(name, system):
    winget, brew, linux = APPS[name][-3:]
    if system == 'Windows' and shutil.which('winget'):
        return ['winget', 'install', '--exact', '--id', winget]
    if system == 'Darwin' and shutil.which('brew'):
        flags = [] if name in ('Git', 'uv') else ['--cask']
        return ['brew', 'install', *flags, brew]
    if system == 'Linux':
        if name == 'Bambu Studio' and shutil.which('flatpak'):
            return ['flatpak', 'install', '--user', 'flathub', 'com.bambulab.BambuStudio']
        if linux:
            for manager in ['apt-get', 'dnf']:
                if shutil.which(manager):
                    prefix = [] if os.geteuid() == 0 else ['sudo']
                    return [*prefix, manager, 'install', linux]
    if name == 'uv' and sys.prefix == sys.base_prefix:
        return [sys.executable, '-m', 'pip', 'install', '--user', 'uv']


def approve(question):
    try:
        return input(question + ' [y/N] ').strip().lower() in ('y', 'yes')
    except EOFError:
        return False


def run(command, env=None, timeout=None):
    try:
        return subprocess.run(command, cwd=ROOT, env=env, timeout=timeout).returncode == 0
    except (OSError, subprocess.TimeoutExpired) as error:
        print(error)
        return False


def register(client, name, command, env):
    scope = 'user-wide' if client == 'codex' else 'local to this folder'
    if not approve(f'Register {name} in {client} ({scope})? This enables assistant access to CAD.'):
        return
    def query(*args):
        return subprocess.run([client, 'mcp', *args], cwd=ROOT, capture_output=True,
                              text=True, timeout=25)
    try:
        if client == 'codex':
            listing = query('list', '--json')
            if listing.returncode:
                raise ValueError()
            exists = any(item['name'] == name for item in json.loads(listing.stdout))
            variables = [arg for key, value in env.items() for arg in ('--env', f'{key}={value}')]
            add = ['add', name, *variables, '--', *command]
        else:
            current = query('get', name)
            exists = current.returncode == 0
            if not exists and 'No MCP server found' not in current.stdout + current.stderr:
                raise ValueError()
            config = dict(type='stdio', command=command[0], args=command[1:], env=env)
            add = ['add-json', '--scope', 'local', name, json.dumps(config)]
        if exists:
            print('Preserved existing entry. Check its configuration in your assistant.')
            return
        if not run([client, 'mcp', *add]):
            print('Registration failed.')
            return
        saved = query('get', name, *(['--json'] if client == 'codex' else []))
        if saved.returncode:
            raise ValueError()
        if client == 'codex':
            transport = json.loads(saved.stdout)['transport']
            if [transport['command'], *transport['args']] != command or (transport.get('env') or {}) != env:
                raise ValueError()
        print('Registered. Restart your assistant and repeat the tool check there.')
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        print('Could not confirm configuration. Inspect the entry manually before retrying.')


def connectors(found, clients):
    uv = found['uv']
    uvx = shutil.which('uvx')
    if not uv or not uvx:
        print('For optional connections install uv and put uv and uvx on PATH.')
        return
    for app, tool in [('OpenSCAD', 'check_openscad'), ('FreeCAD', 'get_freecad_version'),
                      ('Blender', 'get_scene_info')]:
        if not found[app]:
            continue
        env = {}
        if app == 'OpenSCAD':
            env['OPENSCAD_PATH'] = found[app]
            command = [uvx, 'openscad-mcp@0.6.1']
        elif app == 'FreeCAD':
            lib = Path(os.getenv('FREECAD_PATH', '/usr/lib/freecad/lib'))
            if not lib.is_dir() and not os.getenv('FREECAD_PATH'):
                lib = Path(found[app]).parent
            python = os.getenv('FREECAD_PYTHON', '/usr/bin/python3' if sys.platform == 'linux' else sys.executable)
            env.update(FREECAD_PATH=str(lib), QT_QPA_PLATFORM='offscreen')
            command = [uvx, '--python', python, '--with', 'mcp<2', '--from',
                       'freecad-robust-mcp==0.6.1', 'freecad-mcp', '--mode', 'embedded']
        else:
            env['BLENDER_MCP_DISABLE_TELEMETRY'] = '1'
            command = [uvx, '--with', 'mcp<2', 'mcp-for-blender@2.5.2']
            print('Use a blank Blender scene. The local add-on allows code execution.')
            if approve('Download and run mcp-for-blender 2.5.2 install-addon to install or replace the add-on?'):
                if not run([*command, 'install-addon'], {**os.environ, **env}):
                    print('Add-on install failed. See the Blender instructions in the guide.')
            print('Enable the add-on in Blender and start its local server before testing.')
        print(app, command, env)
        if not approve(f'Allow uv to download and run this connector and MCP SDK to test {tool}?'):
            continue
        probe = [uv, 'run', '--no-project', '--with', 'mcp>=1.20,<2', 'probe.py', tool, *command]
        if not run(probe, {**os.environ, **env}, timeout=180):
            print(app, 'connection failed. Skipping registration. See START-HERE.txt.')
            continue
        print(tool, 'passed.')
        for client in clients:
            register(client, app.lower(), command, env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--first-run', action='store_true', help='plan setup or reuse for an assistant')
    parser.add_argument('--scan', action='store_true', help='only inspect local paths')
    args = parser.parse_args()
    system = platform.system()
    print(system, platform.machine(), 'Python', platform.python_version())
    found = {name: find(name, system) for name in APPS}
    for name, path in found.items():
        print(name, path or 'missing')
    clients = [name for name in ['codex', 'claude'] if shutil.which(name)]
    print('Assistant CLIs', clients or 'none detected (manual registration)')
    print('Workspace Python', PYTHON if PYTHON.exists() else 'missing')
    if args.first_run:
        first_request(found)
        return
    if args.scan or not sys.stdin.isatty():
        print('Inventory only. Run wizard.py in an interactive terminal to set up tools.')
        return
    print('Choose only what you need. Git enables the public toolkit, uv enables optional connections.')
    for name, path in found.items():
        if path:
            continue
        command = installer(name, system)
        if not command:
            print(name, 'needs manual installation. See print-guide.txt.')
        elif approve('Install ' + name + ' using ' + subprocess.list2cmdline(command) + '?'):
            if run(command):
                found[name] = find(name, system)
            if not found[name]:
                print(name, 'unconfirmed. Reopen the terminal and rerun after installation.')
            else:
                print('Found', found[name])
    if found['OpenSCAD']:
        os.environ['OPENSCAD_PATH'] = found['OpenSCAD']
    checks = [sys.executable, 'check_tools.py']
    if found['Git']:
        os.environ['PATH'] = str(Path(found['Git']).parent) + os.pathsep + os.environ.get('PATH', '')
        print('Public projects:', ', '.join(SOURCES))
        if approve('Fetch missing sources into tools/ and run local checks?'):
            checks.append('--fetch')
    if run(checks):
        if '--fetch' in checks and approve('Review tools/ first. Download and install third-party dependencies in .print-env and test CAD?'):
            if not run([sys.executable, 'check_tools.py', '--install']):
                print('Toolkit installation or validation failed. See output above.')
    else:
        print('Local checks failed. See output above.')
    if approve('Set up optional live CAD connections (MCP)?'):
        connectors(found, clients)
    print('Setup finished. Printer profiles and slicing require separate verification.')


if __name__ == '__main__':
    main()
