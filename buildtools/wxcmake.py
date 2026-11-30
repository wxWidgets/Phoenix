#----------------------------------------------------------------------
# Name:        buildtools/wxcmake.py
# Purpose:     Build the wxWidgets libraries bundled with wxPython using
#              CMake.
#
# Licence:     wxWindows license
#----------------------------------------------------------------------

import glob
import os
import re
import shlex
import shutil
import subprocess
import sys

from buildtools.config import msg, phoenixDir

isWindows = sys.platform.startswith('win')
isDarwin = sys.platform == 'darwin'

# Ninja Multi-Config needs 3.17 and CMAKE_MSVC_DEBUG_INFORMATION_FORMAT 3.25.
MIN_CMAKE_VERSION = (3, 25)


def _fail(text):
    msg('ERROR: ' + text)
    sys.exit(1)


def _findTool(name, moduleName, dirAttr):
    """
    Find a tool on the PATH, or else in the Python package from PyPI that
    provides it, which may be installed without its scripts dir being on the
    PATH.
    """
    path = shutil.which(name)
    if path:
        return path
    try:
        module = __import__(moduleName)
    except ImportError:
        return None
    return shutil.which(name, path=getattr(module, dirAttr, None))


def findCMake():
    cmake = _findTool('cmake', 'cmake', 'CMAKE_BIN_DIR')
    want = '.'.join(str(v) for v in MIN_CMAKE_VERSION)
    if not cmake:
        _fail(f'CMake {want} or newer is needed to build wxWidgets. Install it '
              f'with "pip install cmake ninja" or from https://cmake.org/.')
    output = subprocess.run([cmake, '--version'], capture_output=True,
                            text=True).stdout
    match = re.search(r'version (\d+)\.(\d+)', output)
    if not match or tuple(int(v) for v in match.groups()) < MIN_CMAKE_VERSION:
        _fail(f'CMake {want} or newer is needed to build wxWidgets, but '
              f'{cmake} is "{output.strip()}".')
    return cmake


def findNinja():
    ninja = _findTool('ninja', 'ninja', 'BIN_DIR')
    if not ninja:
        _fail('Ninja is needed to build wxWidgets. Install it with '
              '"pip install ninja" or from https://ninja-build.org/.')
    return ninja


def getSettings(debug=False, gtk2=False, cairoRoot=None, noMSEdge=False,
                rpathOrigin=False, macArch=None, prefix=None):
    """
    Return the CMake cache values for the wxWidgets build wxPython needs. The
    wxUSE_ values set to ON or OFF here are also checked in the generated
    setup.h by checkSetupH(). Values that depend on an option are also given
    when the option is not used, as CMake would keep them from an earlier run.
    """
    settings = {
        'wxBUILD_SHARED':           'ON',
        'wxBUILD_MONOLITHIC':       'OFF',
        'wxBUILD_SAMPLES':          'OFF',
        'wxBUILD_TESTS':            'OFF',
        'wxBUILD_DEMOS':            'OFF',
        # make_allmo() builds the message catalogs
        'wxBUILD_LOCALES':          'OFF',

        'wxUSE_AUTOID_MANAGEMENT':  'ON',
        'wxUSE_DEBUGREPORT':        'OFF',
        'wxUSE_DISPLAY':            'ON',
        'wxUSE_GRAPHICS_CONTEXT':   'ON',
        'wxUSE_OPENGL':             'ON',
        'wxUSE_SOUND':              'ON',
        'wxUSE_UIACTIONSIMULATOR':  'ON',
    }
    if prefix:
        settings['CMAKE_INSTALL_PREFIX'] = os.path.abspath(prefix)
    elif not isWindows:
        settings['CMAKE_INSTALL_PREFIX'] = '/usr/local'

    if isWindows:
        settings.update({
            'CMAKE_CONFIGURATION_TYPES':    'Debug;Release',
            # Keep the debug info in the release DLLs' PDB files
            'CMAKE_MSVC_DEBUG_INFORMATION_FORMAT': 'ProgramDatabase',
            # No "_custom" at the end of the DLL names
            'wxBUILD_VENDOR':               '',

            'wxUSE_ACCESSIBILITY':          'ON',
            'wxUSE_AFM_FOR_POSTSCRIPT':     'OFF',
            'wxUSE_DATEPICKCTRL_GENERIC':   'ON',
            'wxUSE_DIALUP_MANAGER':         'OFF',
            'wxUSE_IFF':                    'ON',
            'wxUSE_INICONF':                'OFF',
            'wxUSE_POSTSCRIPT':             'ON',
            'wxUSE_WEBVIEW_EDGE':           'OFF' if noMSEdge else 'ON',
            'wxUSE_WINRT':                  'OFF',
            'wxUSE_WINSOCK2':               'ON',
        })
        settings['wxUSE_CAIRO'] = 'ON' if cairoRoot else 'OFF'
        if cairoRoot:
            settings['CAIRO_INCLUDE_DIRS'] = os.path.join(cairoRoot, 'include', 'cairo')
        return settings

    # Use the same optimization as configure --enable-optimise, without the
    # stripping (-s) or debug info (-g) that wxWidgets adds to Release builds.
    settings['CMAKE_BUILD_TYPE'] = 'Debug' if debug else ''
    optimise = '' if debug else '-O2 '
    settings['CMAKE_C_FLAGS'] = (optimise + os.environ.get('CFLAGS', '')).strip()
    settings['CMAKE_CXX_FLAGS'] = (optimise + os.environ.get('CXXFLAGS', '')).strip()
    ldflags = os.environ.get('LDFLAGS', '')

    if isDarwin:
        if macArch == 'default':
            macArch = 'arm64,x86_64'
        settings['CMAKE_OSX_ARCHITECTURES'] = (
            macArch.replace(',', ';') if macArch
            else os.environ.get('CMAKE_OSX_ARCHITECTURES', ''))
        settings['CMAKE_OSX_DEPLOYMENT_TARGET'] = \
            os.environ.get('MACOSX_DEPLOYMENT_TARGET', '10.10')
        for lib in ['LIBJPEG', 'LIBPNG', 'LIBTIFF', 'LIBWEBP', 'REGEX']:
            settings['wxUSE_' + lib] = 'builtin'
        rpath = '@loader_path'
    else:
        settings.update({
            'wxBUILD_TOOLKIT':      'gtk2' if gtk2 else 'gtk3',
            'wxUSE_LIBMSPACK':      'OFF',
            'wxUSE_LIBSDL':         'ON',
            'wxUSE_PRIVATE_FONTS':  'ON',
        })
        rpath = '$ORIGIN'
    settings['CMAKE_BUILD_WITH_INSTALL_RPATH'] = 'ON' if rpathOrigin else 'OFF'
    settings['CMAKE_INSTALL_RPATH'] = rpath if rpathOrigin else ''
    settings['CMAKE_SHARED_LINKER_FLAGS'] = ldflags.strip()
    return settings


def parseCMakeArgs(args):
    """
    Return the cache values set with -D in a list of extra CMake arguments.
    """
    values = {}
    for arg in args:
        match = re.match(r'-D([^:=]+)(:[^=]*)?=(.*)$', arg)
        if match:
            values[match.group(1)] = match.group(3)
    return values


def checkSetupH(buildDir, settings):
    """
    Check that wxWidgets didn't turn off (or on) any of the features in
    settings, which it may do with only a warning, e.g. when a library a
    feature needs isn't found.
    """
    expected = {}
    for name, value in settings.items():
        if name.startswith('wxUSE_') and value.upper() in ('ON', 'OFF'):
            expected[name] = '1' if value.upper() == 'ON' else '0'

    setupFiles = sorted(glob.glob(os.path.join(buildDir, 'lib', '**', 'setup.h'),
                                  recursive=True))
    if not setupFiles:
        _fail('No setup.h found in ' + buildDir)
    errors = []
    for setupFile in setupFiles:
        text = open(setupFile).read()
        for name, value in sorted(expected.items()):
            for found in re.findall(r'#define\s+%s\s+(\d+)' % name, text):
                if found != value:
                    errors.append('%s is %s in %s' % (name, found, setupFile))
    if errors:
        _fail('wxWidgets was configured differently than wxPython needs, see '
              'the CMake output above for why:\n    ' + '\n    '.join(errors))


def removeOtherBuild(buildDir, marker, kind):
    """
    Remove a build dir made by the other build system, so that its files
    don't get mixed in. Only build dirs in Phoenix's build folder are removed.
    """
    if not os.path.exists(os.path.join(buildDir, marker)):
        return
    ourBuild = os.path.realpath(os.path.join(phoenixDir(), 'build'))
    try:
        ours = os.path.commonpath([os.path.realpath(buildDir), ourBuild]) == ourBuild
    except ValueError:
        # On different drives
        ours = False
    if not ours:
        _fail('%s has a %s build of wxWidgets. Remove it, or use another '
              '--build_dir.' % (buildDir, kind))
    msg('Removing the %s build in %s' % (kind, buildDir))
    shutil.rmtree(buildDir)


def _run(cmd, cwd=None):
    msg(shlex.join(cmd))
    if subprocess.run(cmd, cwd=cwd).returncode != 0:
        _fail('Command failed: ' + shlex.join(cmd))


def configure(wxDir, buildDir, settings, extraArgs=(), fresh=False):
    cmake = findCMake()
    ninja = findNinja()
    removeOtherBuild(buildDir, 'config.status', 'configure')
    os.makedirs(buildDir, exist_ok=True)

    generator = 'Ninja Multi-Config' if isWindows else 'Ninja'
    cmd = [cmake, '-S', wxDir, '-B', buildDir, '-G', generator,
           '-DCMAKE_MAKE_PROGRAM=' + ninja]
    if fresh:
        cmd.append('--fresh')
    cmd += ['-D%s=%s' % item for item in sorted(settings.items())]
    cmd += list(extraArgs)
    _run(cmd)

    allSettings = dict(settings)
    allSettings.update(parseCMakeArgs(extraArgs))
    checkSetupH(buildDir, allSettings)


def build(buildDir, configs=(None,), jobs=None, verbose=False, extraArgs=()):
    cmake = findCMake()
    for config in configs:
        cmd = [cmake, '--build', buildDir]
        if config:
            cmd += ['--config', config]
        if jobs:
            cmd += ['--parallel', str(jobs)]
        if verbose:
            cmd.append('--verbose')
        if extraArgs:
            cmd += ['--'] + list(extraArgs)
        _run(cmd)


def install(buildDir, destdir=None):
    cmake = findCMake()
    env = dict(os.environ)
    if destdir:
        env['DESTDIR'] = destdir
    cmd = [cmake, '--install', buildDir]
    msg(shlex.join(cmd))
    if subprocess.run(cmd, env=env).returncode != 0:
        _fail('Command failed: ' + shlex.join(cmd))
