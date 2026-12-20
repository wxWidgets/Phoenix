#!/usr/bin/env python3
"""
Turn a wheel built on Ubuntu 24.04 into a manylinux_2_39 wheel for the
architecture it was built on.

wxGTK has to use the system's GTK, GLib, X11 and Wayland libraries: when part
of that stack is bundled in the wheel, wx crashes or hangs at startup on other
distros. So the only libraries bundled are those matched by GRAFT, which are
self-contained but have sonames that differ between distros or often aren't
installed, and everything else is loaded from the system.

The direct system dependencies are checked against
manylinux_required_system_libs.txt, so that a new one has to be added there on
purpose, since users of the wheel will need to have it installed.

Requires auditwheel and patchelf.

Usage: repair_manylinux_wheel.py WHEEL OUTDIR
"""

import os
import platform
import re
import subprocess
import sys
import tempfile
import zipfile

from elftools.elf.dynamic import DynamicSection
from elftools.elf.elffile import ELFFile

PLATFORM = f'manylinux_2_39_{platform.machine()}'
GRAFT = re.compile(r'^lib(tiff|jpeg|jbig|deflate|Lerc|webp|webpdemux|webpdecoder|sharpyuv|pcre2-32)\.so')
# glibc's dynamic loader, which is named differently on each architecture
LOADER = re.compile(r'^ld-linux')
SYSTEM_LIBS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'manylinux_required_system_libs.txt')


def shared_objects(top):
    for root, _, files in os.walk(top):
        for name in files:
            if '.so' in name:
                yield os.path.join(root, name)


def needed(path):
    with open(path, 'rb') as f:
        for section in ELFFile(f).iter_sections():
            if isinstance(section, DynamicSection):
                return {tag.needed for tag in section.iter_tags('DT_NEEDED')}
    return set()


def resolved_deps(path, wxdir):
    """All the libraries the dynamic loader would load from the system."""
    env = dict(os.environ, LD_LIBRARY_PATH=wxdir)
    out = subprocess.run(['ldd', path], env=env, capture_output=True, text=True,
                         check=True).stdout
    deps = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1] == '=>':
            if parts[2] == 'not':
                sys.exit(f'{os.path.basename(path)}: {parts[0]} not found')
            if not parts[2].startswith(wxdir):
                deps.add(parts[0])
    return deps


def read_system_libs():
    with open(SYSTEM_LIBS) as f:
        return {line.split('#')[0].strip() for line in f} - {''}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    wheel, outdir = sys.argv[1:]

    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(wheel).extractall(tmp)
        wxdir = os.path.join(tmp, 'wx')
        ours = {os.path.basename(p) for p in shared_objects(tmp)}
        direct = set()
        deps = set()
        for so in shared_objects(tmp):
            direct |= needed(so) - ours
            deps |= resolved_deps(so, wxdir)

    direct = {lib for lib in direct if not GRAFT.match(lib) and not LOADER.match(lib)}
    expected = read_system_libs()
    new = sorted(direct - expected)
    if new:
        sys.exit('The wheel needs system libraries not listed in {}:\n  {}\n'
                 'Add them there if users of the wheel can be expected to have '
                 'them installed.'.format(os.path.basename(SYSTEM_LIBS), '\n  '.join(new)))
    for lib in sorted(expected - direct):
        print(f'Note: {lib} is listed in {os.path.basename(SYSTEM_LIBS)} but not used')

    excludes = sorted(lib for lib in deps if not GRAFT.match(lib))
    cmd = ['auditwheel', 'repair', '--plat', PLATFORM, '-w', outdir]
    for lib in excludes:
        cmd += ['--exclude', lib]
    cmd.append(wheel)
    print(f'Loaded from the system: {" ".join(excludes)}', flush=True)
    subprocess.run(cmd, check=True)


if __name__ == '__main__':
    main()
