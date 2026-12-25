"""Build an unsigned RG DDS APK from the pinned upstream Android release."""
import argparse
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, **kwargs)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('stock', 'ndk', 'tools', 'android-jar', 'out'):
        p.add_argument('--'+name, required=True, type=lambda v: Path(v).resolve())
    p.add_argument('--handheld', action='store_true', help='test18 adaptive stage camera')
    p.add_argument('--dual', action='store_true', help='test58 persistent display with handheld camera')
    p.add_argument('--icon',type=Path,help='Local transparent propeller item PNG for the adaptive icon')
    a = p.parse_args()
    if a.icon and not a.dual:
        p.error('--icon requires --dual')
    if a.dual:
        a.handheld = True
    if a.out.exists():
        p.error('Output already exists. Choose an unused path.')
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='prop-') as tmp:
        root = Path(tmp)
        run(sys.executable, '-B', here/'stage14.py', a.stock, a.ndk, *(['--handheld'] if a.handheld else []), *(['--dual'] if a.dual else []), *(['--icon',a.icon.resolve()] if a.icon else []), cwd=root)
        work = root/'dds14'
        def tool(*args):
            run(*args, cwd=work)
        aapt = a.tools/'aapt2.exe'
        align = a.tools/'zipalign.exe'
        tool(aapt, 'compile', '--dir', 'res', '-o', 'compiled.zip')
        tool(aapt, 'link', '-I', a.android_jar, '--manifest', 'manifest.xml',
             '--min-sdk-version', '28', '--target-sdk-version', '34',
             '--version-code', '64' if a.dual else '60', '--version-name', '0.5.0-dds59' if a.dual else '0.5.0-dds18' if a.handheld else '0.5.0-dds14',
             '--rename-manifest-package', 'com.wither.nsmbw.rgdds',
             '--java', 'gen', '-o', 'app.apk', 'compiled.zip')
        sources = sorted(f.relative_to(work).as_posix() for d in ('java','gen')
                         for f in (work/d).rglob('*.java'))
        (work/'sources.txt').write_text('\n'.join(sources), encoding='utf-8')
        tool('javac', '-encoding', 'UTF-8', '--release', '17', '-cp', a.android_jar,
             '-d', 'classes', '@sources.txt')
        tool('jar', 'cf', 'program.jar', '-C', 'classes', '.')
        tool('java', '-cp', a.tools/'lib/d8.jar', 'com.android.tools.r8.D8',
             '--min-api', '28', '--lib', a.android_jar, '--output', 'dex.zip', 'program.jar')
        with zipfile.ZipFile(work/'app.apk','a') as out, zipfile.ZipFile(work/'dex.zip') as dex, zipfile.ZipFile(a.stock) as stock:
            for n in dex.namelist():
                if n.endswith('.dex'):
                    out.writestr(n, dex.read(n))
            if a.dual:
                out.write(work/'libcourse.so', 'lib/arm64-v8a/libcourse.so')
            from home_card import add_card
            add_card(out, "PropWii", "com.wither.nsmbw.rgdds")
            for n in stock.namelist():
                if n.startswith("assets/girdenia/"):
                    continue
                if n.startswith(('assets/', 'lib/')) and not n.endswith('/'):
                    if n == 'lib/arm64-v8a/libmain.so':
                        out.write(work/'libmain.so',n)
                    else:
                        out.writestr(n,stock.read(n),compress_type=stock.getinfo(n).compress_type)
        tool(align, '-P', '16', '4', 'app.apk', 'aligned.apk')
        tool(align, '-c', '-P', '16', '4', 'aligned.apk')
        with zipfile.ZipFile(work/'aligned.apk') as apk:
            if apk.testzip() or not {'classes.dex','lib/arm64-v8a/libmain.so'} <= set(apk.namelist()):
                raise ValueError('APK verification failed')
        with a.out.open('xb') as dest, (work/'aligned.apk').open('rb') as src:
            shutil.copyfileobj(src, dest)
    print(a.out)

if __name__ == '__main__':
    main()
