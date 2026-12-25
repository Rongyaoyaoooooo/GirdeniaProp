from pathlib import Path
import hashlib,struct,shutil
from dual08 import prepare as base
g=Path('../GirdeniaProp/prop')
def prepare(j,build,tool):
 # Prepare the same two boot assets used by E1 outside the hashed game tree.
 lower=Path('work/lower')
 for path,name,sha in [
 ('extracted/files/Layout/logoScreen/logoScreen.arc','logoScreen.arc','aa5b5d6072862da9a94d46929f1f33ba10fad5552ba9a83c0da69785de8112e9'),
 ('frontend52/03-coin.wav','coin.wav','87dcfb3e54a7ee58dc776a2ee75c0133ba9229aadfd73f8eb786db93f18b8b1e')]:
  src=Path('../Wii-DDS-local')/path
  assert hashlib.sha256(src.read_bytes()).hexdigest()==sha
  shutil.copyfile(src,lower/name)
 rel='files/US/Layout/openingTitle/openingTitle.arc'
 b=bytearray((Path('source')/rel).read_bytes())
 assert hashlib.sha256(b).hexdigest()=='e1723127733f4521a99de52d9daa431bb100e80842565e0fb3bfecfd238cdd21'
 p=b.index(b'T_Press_00',b.index(b'txt1'))-12
 assert b[p:p+4]==b'txt1'
 b[p+8]&=254;b[p+10]=0
 struct.pack_into('>ff',b,p+60,0,0)
 out=Path('test11/overlay')/rel
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(b)
 base(j,build,tool)
 def sub(f,a,b):
  s=f.read_text();assert s.count(a)==1,(f,a)
  f.write_text(s.replace(a,b))
 f=j/'BootScreen.java'
 s=(g/f.name).read_text()
 a=s.index('            if(AppFiles.newerActive')
 z=s.index('            System.loadLibrary',a)
 f.write_text(s[:a]+'''            CourseScreen.bootContext(host);
            File file=CourseScreen.asset("logoScreen.arc");
'''+s[z:].replace('new File(dir,"coin.wav")','CourseScreen.asset("coin.wav")'))
 sub(j/'CourseScreen.java','private static Context app;','private static Context app;\n    static void bootContext(Activity host) {app=host.getApplicationContext();}')
 sub(j/'GameActivity.java','nativeSetDeviceName(deviceName());','nativeSetDeviceName(deviceName());\n            BootScreen.show(this);')
 sub(j/'GameActivity.java','if (nativeReady) nativeTap(x, y);','if (nativeReady && !CourseScreen.lowerControl(x,y)) nativeTap(x, y);')
 sub(j/'AppFiles.java','private static String readKey(', 'static String readKey(')
 sub(j/'LauncherActivity.java','if (opened && settings.skipStartMenu() && AppFiles.gameReady(this))','if (opened && AppFiles.gameReady(this))')
 sub(j/'LauncherActivity.java','if (!settings.autoUpdate()) {\n                startActivity(GameActivity.intent(this));','if (opened) {\n                startActivity(GameActivity.intent(this));')
 f=build/'res/values/themes.xml'
 sub(f,'@android:color/black','#FFE60010')
 sub(f,'android:windowBackground">#FF101418','android:windowBackground">#FFE60010')
 f=build/'course.c'
 sub(f,'static u32 observe(', 'static u32 (*bootPhase)(void);\nstatic u32 observe(')
 sub(f,'currentNode=node;', 'atomic_store(stats+6,bootPhase?bootPhase():1);currentNode=node;')
 sub(f,'attach(observe,reservePickup);','bootPhase=(u32(*)(void))dlsym(handle,"NewerBootPhase");\n        attach(observe,reservePickup);')
 if int(__import__('sys').argv[1])>=12:
  from menu12 import patch_menu
  patch_menu(j,f,sub)
 from theme20 import apply
 apply(j,sub)
 import runpy
 runpy.run_path(str(g/'rumble.py'))['prepare'](build/'java')
 tool('tools/ndk/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe','--target=aarch64-linux-android28','-DNEWER_THEME','-shared','-fPIC','-O2','-Wl,-z,max-page-size=16384',f,g/'dds_gl.c','-lEGL','-lGLESv3','-landroid','-ljnigraphics','-ldl','-laaudio','-llog','-lm','-o',build/'libcourse.so')
