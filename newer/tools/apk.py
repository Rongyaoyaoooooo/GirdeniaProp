from pathlib import Path
import zipfile,subprocess,shutil,hashlib,os
root=Path.cwd()
stock=Path('../Wii-DDS-local/NSMBW-0.5.0-android-arm64.apk').resolve()
assert hashlib.file_digest(stock.open('rb'),'sha256').hexdigest()=='c9d3d7fd488b40f7c238ef5d223f74610d8d76702667a931e4b1e848b20e0116'
tools=Path(os.environ['ANDROID_BUILD_TOOLS']).resolve()
android=Path('../Wii-DDS-local/android.jar').resolve()
src=Path('repo/android/app/src/main')
build=Path('work/android')
build.mkdir(exist_ok=True)
lib=root/'b2/libmain.so'
out=root/'test22'
out.mkdir(exist_ok=True)
def patch(f,old,new):
 s=f.read_text();assert s.count(old)==1,(f,old)
 f.write_text(s.replace(old,new),newline='\n')
def prep():
 for k in ('java','res'):shutil.copytree(src/k,build/k,dirs_exist_ok=True)
 m=(src/'AndroidManifest.xml').read_text().replace('<manifest xmlns','<manifest package="com.wither.nsmbw" xmlns').replace('android:name=".','android:name="com.wither.nsmbw.')
 (build/'manifest.xml').write_text(m.replace('<application','<application android:extractNativeLibs="false"'))
 j=build/'java/com/wither/nsmbw'
 patch(build/'res/values/strings.xml','>NSMBW<','>Newer 超级马力欧兄弟 Wii<')
 draw=build/'res/drawable'
 draw.mkdir(exist_ok=True)
 icon=root/'frontend/01-icon.png'
 assert icon.read_bytes()[16:24]==bytes.fromhex('0000004000000040')
 shutil.copyfile(icon,draw/'newer_penguin.png')
 (draw/'newer_sky.xml').write_text('''<shape xmlns:android="http://schemas.android.com/apk/res/android">
 <gradient android:angle="90" android:startColor="#FF981C" android:centerColor="#FFCF39" android:endColor="#FFF290"/>
</shape>''')
 (draw/'newer_item.xml').write_text('''<inset xmlns:android="http://schemas.android.com/apk/res/android" android:inset="23%">
 <bitmap android:src="@drawable/newer_penguin" android:gravity="fill" android:filter="true"/>
</inset>''')
 adaptive=build/'res/mipmap-anydpi-v26/ic_launcher.xml'
 patch(adaptive,'@color/ic_launcher_background','@drawable/newer_sky')
 patch(adaptive,'@mipmap/ic_launcher_foreground','@drawable/newer_item')
 patch(j/'AppSettings.java','"touch_controls", true','"touch_controls", false')
 patch(j/'AppSettings.java','"skip_start_menu", false','"skip_start_menu", true')
 patch(j/'AppSettings.java','return prefs().getBoolean("newer_selected", false);','return false;')
 patch(j/'LauncherActivity.java','intro.addView(tabs, matchWidth(dp(16)));','tabs.setVisibility(View.GONE);')
 patch(j/'LauncherActivity.java','        setContentView(scroll);','''        setContentView(scroll);
        final File localZip = new File(AppFiles.dataDir(this), "import.zip");
        if (opened && !AppFiles.gameDir(this,false).exists() && localZip.isFile())
            runImport(progress -> copyZip(Uri.fromFile(localZip), progress));''')
 patch(j/'LauncherActivity.java','Lang.t("New Super Mario Bros. Wii, recompiled to run natively")','"Newer v1.1.1  ·  RG DDS  ·  简体中文"')
 patch(j/'AppFiles.java','private static final long NEWER_CODE_SIZE = 463252;', 'private static final long NEWER_CODE_SIZE = 460824;')
 check='        String problem = headerProblem(header, newer);'
 code=check+'\n        try {\n'
 for file in ['files/NewerRes/DLCodeUS_1.bin','files/NewerRes/DLRelocsUS_1.bin','files/NewerRes/SystemUS_1.bin','sys/main.dol']:
  sha=hashlib.sha256((Path('source')/file).read_bytes()).hexdigest()
  code+='            if (!"'+sha+'".equals(sha256(new File(root,"'+file+'")))) return "请使用 Newer v1.1.1 美版配套数据。";\n'
 patch(j/'AppFiles.java',check,code+'        } catch (IOException missing) { return "找不到 Newer v1.1.1 的游戏数据。"; }')
 patch(j/'GameActivity.java','            Os.setenv("WIICOMPILED_RUNTIME_DIR",','            Os.setenv("NSMBW_NO_MENU_PATCH","1",true);\n            Os.setenv("WIICOMPILED_RUNTIME_DIR",')
 for name in ('classes','gen'):(build/name).mkdir(exist_ok=True)
 patch(j/'AppFiles.java','private static String sha256(File file)','static String sha256(File file)')
 patch(j/'GameActivity.java','            GpuDrivers.applyToGame(this);','''            java.io.File a22=new java.io.File(AppFiles.dataDir(this),"a22.zip");
            if (a22.isFile() && GpuDrivers.supported() && GpuDrivers.installed(this).isEmpty() &&
                "5f049533a23301ead4b0f0b98ca27c20bd48b3031a1bff43e550892d0f654612".equals(AppFiles.sha256(a22)))
                GpuDrivers.install(this,android.net.Uri.fromFile(a22));
            GpuDrivers.applyToGame(this);''')
 patch(j/'GpuDrivers.java','        if (driver == null) return;\n        if (unproven(context).exists()) {','''        if (driver == null) return;
        if (driver.name.startsWith("Turnip A22")) Os.setenv("AURORA_PREWARM","hold",true);
        if (unproven(context).exists()) {''')
 from dual11 import prepare
 prepare(j,build,tool)
 os.chdir(build)
 tool(tools/'aapt2.exe','compile','--dir','res','-o','compiled.zip')
 tool(tools/'aapt2.exe','link','-I',android,'--manifest','manifest.xml','--min-sdk-version','28','--target-sdk-version','34','--version-code','22','--version-name','1.1.1-dds22','--rename-manifest-package','com.wither.nsmbw.rgdds.newer','--java','gen','-o','base.apk','compiled.zip')
 Path('sources.txt').write_text('\n'.join(p.as_posix() for d in ('java','gen') for p in Path(d).rglob('*.java')))
 tool('javac','-encoding','UTF-8','--release','17','-cp',android,'-d','classes','@sources.txt')
 tool('jar','cf','program.jar','-C','classes','.')
 tool('java','-cp',tools/'lib/d8.jar','com.android.tools.r8.D8','--min-api','28','--lib',android,'--output','dex.zip','program.jar')
def tool(*a):subprocess.run(list(map(str,a)),check=True)
def finish():
 os.chdir(build)
 tool(root/'tools/ndk/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-strip.exe','--strip-unneeded','-o','libmain.so',lib)
 shutil.copyfile('base.apk','full.apk')
 with zipfile.ZipFile('full.apk','a') as apk,zipfile.ZipFile('dex.zip') as dex,zipfile.ZipFile(stock) as z:
  apk.write('libcourse.so','lib/arm64-v8a/libcourse.so')
  for file in (root/'work/lower').rglob('*'):
   if file.is_file():apk.write(file,'assets/'+file.relative_to(root/'work').as_posix(),compress_type=zipfile.ZIP_DEFLATED)
  apk.write(root/'test05/ui.ddsfont','assets/lower/ui.ddsfont',compress_type=zipfile.ZIP_DEFLATED)
  for n in dex.namelist():
   if n.endswith('.dex'):apk.writestr(n,dex.read(n))
  from home_card import add_card
  add_card(apk, "NewerWii", "com.wither.nsmbw.rgdds.newer")
  for n in z.namelist():
   if n.startswith('assets/girdenia/'):continue
   if n.startswith(('lib/','assets/')) and not n.endswith('/') and n!='assets/newer-module.properties':
    if n.endswith('/libmain.so'):apk.write('libmain.so',n)
    elif n.startswith('assets/runtime/'):
     apk.write(root/'b2'/n[15:],n,compress_type=z.getinfo(n).compress_type)
    else:
     so=Path(n).name
     path,=(root/'b2').rglob(so)
     tool(root/'tools/ndk/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-strip.exe','--strip-unneeded','-o',so,path)
     apk.write(so,n,compress_type=z.getinfo(n).compress_type)
 dest=out/'Newer-Wii-RGDDS-1.1.1-test22-unsigned.apk'
 tool(tools/'zipalign.exe','-f','-P','16','4','full.apk','unsigned.apk')
 shutil.copyfile('unsigned.apk',dest)
 tool(tools/'zipalign.exe','-c','-P','16','4',dest)
 with zipfile.ZipFile(dest) as apk:
  assert apk.testzip() is None and apk.read('lib/arm64-v8a/libmain.so')==Path('libmain.so').read_bytes()
 print(dest,hashlib.file_digest(dest.open('rb'),'sha256').hexdigest())
import sys
if 'finish' in sys.argv:finish()
else:prep()
