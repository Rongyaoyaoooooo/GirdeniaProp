from pathlib import Path
import shutil
g=Path('../GirdeniaProp/prop')
def prepare(j,build,tool):
 for k in ('CourseRoute','WiiLayout','FileView','HudEffects','DdsRenderer','TitleView','CourseScreen','WorldView'):
  shutil.copyfile(g/(k+'.java'),j/(k+'.java'))
 f=j/'GameActivity.java'
 s=f.read_text().replace('nativeSetBackground(false, false);  // the game carries on where it stopped','nativeSetBackground(false, false);\n            CourseScreen.start(this);').replace('protected void onPause() {','protected void onPause() {\n        CourseScreen.stop();').replace('public boolean dispatchKeyEvent(android.view.KeyEvent event) {','public boolean dispatchKeyEvent(android.view.KeyEvent event) {\n        if(CourseScreen.startKey(event))return true;')
 f.write_text(s.replace('catch(IOException | RuntimeException e) { Log.w("CourseScreen","World unavailable','catch(RuntimeException e) { Log.w("CourseScreen","World unavailable'))
 shutil.copyfile(Path(__file__).parent/'map08/WorldView.java',j/'WorldView.java')
 f=j/'FileView.java'
 s=f.read_text().replace('229,229,229,443,443','348,348,348,443,443').replace('for(int i=0;i<X.length;i++) {','for(int i=0;i<X.length;i++) { if(i==3 || i==4)continue;').replace('if(Math.abs(x-X[i])','if(i!=3 && i!=4 && Math.abs(x-X[i])')
 f.write_text(s)
 f=j/'CourseScreen.java'
 s=f.read_text().replace('new File(AppFiles.gameDir(host,false),','new File(AppFiles.gameDir(host,false).getParentFile(),').replace('files/Stage/%02d-%02d.arc','lower/routes/%02d-%02d.arc')
 f.write_text(s)
 for k in ('WorldView','FileView','CourseScreen'):
  f=j/(k+'.java')
  s=f.read_text().replace('new File(root.getParentFile(),"lower/maps.json")','CourseScreen.asset("live.json")').replace('new File(root.getParentFile(),"ui.ddsfont")','CourseScreen.asset("ui.ddsfont")')
  if k=='CourseScreen':
   x=s.index("            File file=new File(AppFiles.gameDir")
   y=s.index("            new Thread",x)
   s=s[:x]+s[y:]
   s=s.replace('CourseRoute loaded=new CourseRoute(file);','CourseRoute loaded=new CourseRoute(asset(String.format(Locale.ROOT,"routes/%02d-%02d.arc",id/100,id%100)));')
   s=s.replace('    static void start(Activity activity) {',"""
    private static Context app;
    static synchronized File asset(String key) throws IOException {
        File out=new File(app.getCacheDir(),"newer08/"+key);
        if(!out.isFile()){
            out.getParentFile().mkdirs();
            File part=new File(out.getPath()+".tmp");
            try(java.io.InputStream in=app.getAssets().open("lower/"+key)){
                java.nio.file.Files.copy(in,part.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            }
            java.nio.file.Files.move(part.toPath(),out.toPath(),java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
        return out;
    }
    static void start(Activity activity) {
        app=activity.getApplicationContext();""")
  f.write_text(s)
 s=(g/'course.c').read_text().replace('MAP_PAGE','13')
 def change(a,b,val):
  nonlocal s
  x=s.index(a);y=s.index(b,x)
  s=s[:x]+val+s[y:]
 s=s.replace('#include "world_map.h"', 'static u32 currentNode,contextBytes;').replace('u32 call[116];','u32 call[256];').replace('memcpy(call,cpu,sizeof(call));','memcpy(call,cpu,contextBytes);')
 change('    if(scene==3) {\n        sampleWorld','    gridPad(v,',"""
    if(scene==3){
        static u32 count,mask;
        // KP scene includes every level in its text initialization. Trust the
        // live player profile, never the last label created during preload.
        u32 hero=menuObject(0x294);
        float x=hero?scalar(hero+0xac):0, y=hero?-scalar(hero+0xb0):0;
        if(hero && x>0 && x<32768 && y>0 && y<32768) {
            v[SCREEN]=13;v[SAVED]=currentNode;
            v[TIME]=portraitIndex(word(0x80354e60));
            v[X]=(int)(x+.5f);v[Y]=(int)(y+.5f);
        }else v[FADE]=511;
        u32 cmd=atomic_exchange(&command,0);
        if(!v[FADE] && (cmd>>8)==13 && !(blocked && blocked())){
            mask=(cmd&255)==10?0x10:0x200;count=3;
        }
        if(v[FADE])count=0;
        atomic_store(stats+7,count?mask:0);if(count)count--;
    }else navigate(v,scene,object,moving);
 """)
 change('        Dl_info info;', '    }\n    atomic_store(&command',"""
        typedef u32 (*Observer)(u32,u32,u32*,u32);
        typedef bool(*Pickup)(const u32*); void (*attach)(Observer,Pickup)=(void(*)(Observer,Pickup))dlsym(handle,"NewerAttach");
        if(!r || !attach)return JNI_FALSE;
        displayEvent=eventfd(0,EFD_NONBLOCK|EFD_CLOEXEC);
        if(displayEvent<0)return JNI_FALSE;
        writeWord=(bool(*)(u32,u32))dlsym(handle,"_ZN6Memory10TryWrite32Ejj");
        blocked=(bool(*)(void))dlsym(handle,"_ZN13InputBindings12InputBlockedEv");
        read32=r;
        static _Atomic u32 storage[32];
        stats=storage;
        int (*size)(void)=(int(*)(void))dlsym(handle,"NewerContextSize");
        if(!size || size()>1024 || size()<152)return JNI_FALSE;
        contextBytes=size();
        constructItem=(void(*)(u32*))dlsym(handle,"func_80064610");
        startSystemSe=(void(*)(u32*))dlsym(handle,"func_80195380");
        attach(observe,reservePickup);
 """)
 s=s.replace('return *(volatile const u32 *)(overlay+offset);','return blocked && blocked();')
 s=s.replace('JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_CourseScreen_connect','''static u32 observe(u32 sda,u32 pad,u32* cpu,u32 node) {
    if(!atomic_load(&enabled))return 0;
    atomic_store(stats+10,pad&15);
    currentNode=node;atomic_store(stats+12,pad&4096);sample(sda,cpu);
    return (atomic_load(stats+16)?131072:0)|atomic_load(stats+7)|(atomic_load(stats+11)?65536:0);
 }
 JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_CourseScreen_connect''')
 s=s.replace('if(!frames && !held) return;', 'if(!frames && !held) {atomic_store(stats+7,0);return;}')
 s=s.replace('bool house=scene==5 && mode==0 && (course>>24)<9 && room>=25 && room<=28;', 'bool house=false;').replace('bool castle=scene==5 && mode==0 && (course>>16)==40;', 'bool castle=false;')
 s=s.replace('if(scene==5 && mode==2 && menuObject(0x2bb))','if(scene==5 && mode==2)').replace('world<9 && stage<42','world<10 && stage<42')
 s=s.replace('if(last!=v[SCREEN])','if(last!=v[SCREEN] || tick%300==0)').replace('screen=%d scene=%u mode=%u",last,scene,mode','screen=%d scene=%u mode=%u course=%x node=%u",last,scene,mode,course,currentNode')
 (build/'course.c').write_text(s)
 tool('tools/ndk/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe','--target=aarch64-linux-android28','-shared','-fPIC','-O2','-Wl,-z,max-page-size=16384',build/'course.c',g/'dds_gl.c','-lEGL','-lGLESv3','-landroid','-ljnigraphics','-ldl','-laaudio','-llog','-lm','-o',build/'libcourse.so')
