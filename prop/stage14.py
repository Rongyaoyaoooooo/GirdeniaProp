# test14 arm64 patch for the pinned WitherBlitz release. Run via build.py.
import sys, io, struct, shutil, hashlib, zipfile, subprocess
from pathlib import Path
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64

if not __debug__:
    raise RuntimeError("Patch preconditions require assertions. Disable Python optimization.")
here = Path(__file__).resolve().parent
stock = Path(sys.argv[1])
ndk = Path(sys.argv[2]) / 'toolchains/llvm/prebuilt/windows-x86_64/bin'
with stock.open('rb') as src:
    if hashlib.file_digest(src, 'sha256').hexdigest() != 'c9d3d7fd488b40f7c238ef5d223f74610d8d76702667a931e4b1e848b20e0116':
        raise ValueError('Expected NSMBW-0.5.0-android-arm64.apk')
with zipfile.ZipFile(stock) as z:
    b=bytearray(z.read('lib/arm64-v8a/libmain.so'))
elf=ELFFile(io.BytesIO(b))
md=Cs(CS_ARCH_ARM64,0)
def dump(code):
    for i in code: print(hex(i.address),i.bytes.hex(),i.mnemonic,i.op_str)
root=here.parent/'android/app/src/main'
stage=Path('dds14')
for name in ('java','res'):shutil.copytree(root/name,stage/name,dirs_exist_ok=True)
def replace(path,old,new):
 f=stage/path
 s=f.read_text(encoding='utf8')
 assert s.count(old)==1,old
 f.write_text(s.replace(old,new),encoding="utf8")
j='java/com/wither/nsmbw/'
replace(j+'AppSettings.java','ASPECT_5_3 = 4','ASPECT_5_3 = 3')
replace(j+'AppSettings.java','"touch_controls", true','"touch_controls", false')
replace(j+'SettingsActivity.java','"16:10", "5:3 (DDS)"','"5:3 (DDS)"')
replace('res/values/strings.xml','>NSMBW<','>NSMBW DDS<')
replace(j+'LauncherActivity.java','        setContentView(scroll);\n        restartGameIfAsked(getIntent());','''        setContentView(scroll);
        restartGameIfAsked(getIntent());
        final File localZip = new File(AppFiles.dataDir(this), "import.zip");
        if (!newer && !AppFiles.gameDir(this, false).exists() && localZip.isFile()) {
            runImport(progress -> copyZip(Uri.fromFile(localZip), progress));
        }''')
m=(root/'AndroidManifest.xml').read_text().replace('<manifest xmlns','<manifest package="com.wither.nsmbw" xmlns').replace('android:name=".','android:name="com.wither.nsmbw.')
m=m.replace('<application','<application android:extractNativeLibs="false"')
(stage/'manifest.xml').write_text(m)
def imm(addr,old,new):
 pos=next(elf.address_offsets(addr))
 assert b[pos:pos+4]==bytes.fromhex(old)
 w=struct.unpack_from('<I',b,pos)[0]
 struct.pack_into('<I',b,pos,(w & ~(65535<<5))|(new<<5))
 dump(md.disasm(bytes(b[pos:pos+4]),addr))
imm(0x1b5f354,'00028052',5)
imm(0x1b5f358,'41018052',3)
for lo,hi,r in [(0x1b5f410,0x1b5f41c,9),(0x1b5f4b8,0x1b5f4c4,9),(0x1b5f534,0x1b5f540,8),(0x1b00640,0x1b00644,8)]:
 imm(lo,'a9999952' if r==9 else 'a8999952',0x5555)
 imm(hi,'89f9a772' if r==9 else '88f9a772',0x3fd5)
imm(0x1b5f628,'e8cc8c52',0)
imm(0x1b5f62c,'c8eca772',0x3f70)
assert b.count(b'16:10')==3
b=b.replace(b'16:10\0',b'5:3\0\0\0').replace(b'16:10',b'5:3  ')
# DDS-specific build: reuse the existing native-surface output path
# only for mode 3. Keep the 5:3 projection and 780-unit canvas.
at=next(elf.address_offsets(0x1b5f34c))
assert b[at:at+4].hex()=='e0031f2a'
assert b[at+72:at+80].hex()=='e876339520008052'
struct.pack_into('<I',b,at,0x14000012)
dump(md.disasm(bytes(b[at:at+4]),0x1b5f34c))
# Keep VI vsync clock, but let Vulkan pick Mailbox and avoid waiting on a FIFO.
for a in [0x68cd3f8,0x68cd40c]:
 pos=next(elf.address_offsets(a))
 assert b[pos:pos+4].hex()=='08000012'
 b[pos:pos+4]=bytes.fromhex('e8031f2a')
# 500 us PAD cache; no fixed 6.5 ms offset on non-interpolated frames.
imm(0x1b67f2c,'09208152',500000 & 65535)
imm(0x1b67f34,'a907a072',500000 >> 16)
# Native frames must not inherit a future presentation deadline.
# Use the existing no-deadline case. Interpolated slot scheduling is unchanged.
pos=next(elf.address_offsets(0x68b82e4))
assert b[pos:pos+4].hex()=='0ad48552' and b[pos-8:pos].hex()=='e8031faa05000014'
struct.pack_into('<I',b,pos,0x17fffffe)
# Target half-refresh instead of half-refresh minus the old 6.5 ms delay.
pos=next(elf.address_offsets(0x1ba1638))
assert b[pos:pos+8].hex()=='09c958d129813ad1'
b[pos:pos+8]=bytes.fromhex('090100d1290100d1')
# Shift retrace toward the DDS late-sample phase, nominal 11.83 ms at 60 Hz.
offset=3500000
struct.pack_into('<II',b,pos,0x91400109|((offset>>12)<<10),0x91000129|((offset&4095)<<10))
dump(md.disasm(bytes(b[pos:pos+8]),0x1ba1638))
# Place the guest frame boundary after rendering, before input and simulation.
def emit(a,*words):
 pos=next(elf.address_offsets(a))
 struct.pack_into('<'+'I'*len(words),b,pos,*words)
def branch(a,t,link=False):
 assert abs(t-a)<2**27 and (t-a)%4==0
 return (0x94000000 if link else 0x14000000)|(((t-a)//4)&0x3ffffff)
pad=0xa67bc8
assert not any(b[pad:pad+36])
assert b[0x1b605a4:0x1b605a8].hex()=='3a250094' and b[0x1b605c4:0x1b605c8].hex()=='28270094'
assert b[0x1b60894:0x1b60898].hex()=='5a020034'
emit(0x1b605a4,0xd503201f)
emit(0x1b605c4,0xd503201f)
emit(0x1b60894,branch(0x1b60894,pad))
# Honor Battery Saver before the copy in beginFrame consumes the flag.
assert b[0x1b60898:0x1b6089c].hex()=='8aa2fe97'
assert not any(b[pad:pad+40])
emit(pad,0x3400005a,branch(pad+4,0x1b092c0,True),
 0xaa1303e0,0xb900867c,branch(pad+16,0x1b69a8c,True),
 0x11002388,0xaa1303e0,0xb9008668,branch(pad+32,0x1b6a264,True),branch(pad+36,0x1b6089c))
dump(md.disasm(bytes(b[pad:pad+40]),pad))
# EGG AsyncDisplay::beginFrame. Submit before waiting for the retrace.
# GX__CopyDisp already drains GXDrawDone. r31 (w20) holds the display.
q=pad+40
assert not any(b[q:q+16])
assert b[0x23b1050:0x23b1054].hex()=='21d1ff97'
assert b[0x23b1464:0x23b1468].hex()=='1fd2ff97'
emit(0x23b1050,branch(0x23b1050,q))
emit(q,0xb9000e74,branch(q+4,0x23a5ce0,True),branch(q+8,0x23b1054))
emit(0x23b1464,0xd503201f)
dump(md.disasm(bytes(b[q:q+12]),q))

cut=0x750a3b0
labels=dict(retPll=0x1ba16b8,retPad=0x1b688bc,retSensor=0x1b69154,retMerge=0x1b6916c,retKeyboard=0x1b68ca8,retTouch=0x1b68e4c,retPublish=0x1b68ed4,retA=0x407cc08,retB=0x407cc2c,retShake=0x407cd64,success=0x407d1f8,digital=0x7ec36c8)
asm_path=here/'direct14.s'
handheld='--handheld' in sys.argv[3:]
dual='--dual' in sys.argv[3:]
if dual:
    assert handheld
    import rumble
    rumble.prepare(stage/"java")
    replace('res/values/strings.xml','>NSMBW DDS<','>新超级马力欧兄弟Wii<')
    if '--icon' in sys.argv[3:]:
        icon=Path(sys.argv[sys.argv.index('--icon')+1])
        png=icon.read_bytes()
        if png[:8]!=bytes.fromhex('89504e470d0a1a0a') or png[12:16]!=b'IHDR' or len(png)<24:
            raise ValueError('Expected PNG artwork')
        width,height=struct.unpack_from('>II',png,16)
        if width!=height or not width:
            raise ValueError('Expected square icon artwork, got %dx%d' % (width,height))
        draw=stage/'res/drawable'
        draw.mkdir(exist_ok=True)
        shutil.copyfile(icon,draw/'propeller_item.png')
        (draw/'prop_sky.xml').write_text("""<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:angle="90" android:startColor="#1396ED" android:centerColor="#56D9FF" android:endColor="#2374EB"/>
</shape>""",encoding='utf8')
        (draw/'prop_foreground.xml').write_text("""<inset xmlns:android="http://schemas.android.com/apk/res/android" android:inset="24%">
    <bitmap android:src="@drawable/propeller_item" android:gravity="fill" android:filter="true"/>
</inset>""",encoding='utf8')
        replace('res/mipmap-anydpi-v26/ic_launcher.xml','@color/ic_launcher_background','@drawable/prop_sky')
        replace('res/mipmap-anydpi-v26/ic_launcher.xml','@mipmap/ic_launcher_foreground','@drawable/prop_foreground')
    # MapStep: both direct and slow memory paths use only the first
    # three stock buttons. Leave the original animation tables intact.
    imm(0x1c33ca8,'89008052',3)
    imm(0x1c33ef0,'89008052',3)
    order=struct.pack('<5I',0,1,2,4,3)
    assert b.find(order)==b.rfind(order)==0xc8f670
    b[0xc8f670:0xc8f684]=struct.pack('<5I',0,1,2,3,4)
    # Use the unextended E1 pause and map layouts. Leave the runtime's
    # language adapter, input, key caps and native tap navigation intact.
    replace(j+'GameActivity.java','            Os.setenv("WIICOMPILED_RUNTIME_DIR",',
        '            Os.setenv("NSMBW_NO_MENU_PATCH","1",true);\n            Os.setenv("WIICOMPILED_RUNTIME_DIR",')
    for row in ('items.add("Start Menu");','if (inSession) items.add("Leave LAN Game");',
                'if (settings.touchControls()) items.add("Edit Touch Controls");'):
        replace(j+'GameActivity.java','        '+row,'')
    for card in ('options','updates'):
        line='final LinearLayout '+card+' = card('
        path=stage/j/'LauncherActivity.java'
        entry=next(s for s in path.read_text('utf8').splitlines() if line in s)
        replace(j+'LauncherActivity.java',entry,entry+'\n        '+card+'.setVisibility(View.GONE);')
    replace(j+'LauncherActivity.java','intro.addView(mods, matchWidth(dp(10)));','mods.setVisibility(View.GONE);')
    labels.update(afterLifeText=0x5137a0c,hudEmitter=0x61e5000,pickupScore=0x4b4500c,afterPickup=0x2b5ce1c,afterLogo=0x38fe96c,afterNotice=0x38fe978,afterWarning=0x3900e14,queueRead=0x73201a4,afterRead=0x1b999f8,afterProject=0x67dcac4,afterGameUsage=0x7421bf0, afterCourse=0x1b608a0, afterBuffer=0x7421c74, audioTable=0x7ebc000,
                  afterJump=0x1b681f8, afterRun=0x1b6820c, afterExtra=0x1b68484,
                  afterSigns=0x1c38ae4, keyDirs=0xa68000, afterQueue=0x1b99a34)
    replace(j+'GpuDrivers.java','        if (driver == null) return;\n        if (unproven(context).exists()) {',
        '        if (driver == null) return;\n        if (driver.name.startsWith("Turnip A22")) Os.setenv("AURORA_PREWARM","hold",true);\n        if (unproven(context).exists()) {')
    shutil.copyfile(here/'BootScreen.java',stage/j/'BootScreen.java')
    replace(j+'AppFiles.java','private static String readKey(', 'static String readKey(')
    replace(j+'AppSettings.java','getBoolean("skip_start_menu", false)','getBoolean("skip_start_menu", true)')
    replace(j+'GameActivity.java','            nativeSetDeviceName(deviceName());','            nativeSetDeviceName(deviceName());\n            BootScreen.show(this);')
    replace('res/values/themes.xml','@android:color/black','#FFE60010')
    replace('res/values/themes.xml','android:windowBackground">#FF101418','android:windowBackground">#FFE60010')
    shutil.copyfile(here/'CourseRoute.java',stage/j/'CourseRoute.java')
    shutil.copyfile(here/'WiiLayout.java',stage/j/'WiiLayout.java')
    replace(j+'GameActivity.java','public boolean dispatchKeyEvent(android.view.KeyEvent event) {',
        'public boolean dispatchKeyEvent(android.view.KeyEvent event) {\n        if (CourseScreen.startKey(event)) return true;')
    shutil.copyfile(here/'DdsRenderer.java',stage/j/'DdsRenderer.java')
    replace(j+'GameActivity.java','if (nativeReady) nativeTap(x, y);',
        'if (nativeReady && !CourseScreen.lowerControl(x,y)) nativeTap(x, y);')
    shutil.copyfile(here/'WorldView.java',stage/j/'WorldView.java')
    shutil.copyfile(here/'FileView.java',stage/j/'FileView.java')
    shutil.copyfile(here/'TitleView.java',stage/j/'TitleView.java')
    shutil.copyfile(here/'HudEffects.java',stage/j/'HudEffects.java')
    shutil.copyfile(here/'CourseScreen.java',stage/j/'CourseScreen.java')
    replace(j+'GameActivity.java','            nativeSetBackground(false, false);  // the game carries on where it stopped',
        '            nativeSetBackground(false, false);\n            CourseScreen.start(this);')
    replace(j+'GameActivity.java','    protected void onPause() {','    protected void onPause() {\n        CourseScreen.stop();')
    subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android28','-shared','-fPIC','-O2',
        '-Wl,-z,max-page-size=16384',here/'course.c',here/'dds_gl.c','-lEGL','-lGLESv3','-landroid','-ljnigraphics','-ldl','-laaudio','-llog','-o',stage/'libcourse.so'],check=True)
if handheld:
    labels['tryRead']=0x1ac1d28
    labels['retZoom']=0x65ecb50
    asm_path=Path('combined.s')
    asm_path.write_bytes((here/'direct14.s').read_bytes()+bytes([10])+(here/'handheld.s').read_bytes() + ((here/'course.s').read_bytes() if dual else b''))
subprocess.run([ndk/'clang.exe','--target=aarch64-linux-android28','-c',asm_path,'-o','direct14.o'],check=True)
subprocess.run([ndk/'ld.lld.exe','-Ttext='+hex(cut),'-e','padIntent','direct14.o','-o','direct14.elf']+['--defsym='+k+'='+hex(v) for k,v in labels.items()],check=True)
obj=ELFFile(io.BytesIO(Path('direct14.elf').read_bytes()))
extra=obj.get_section_by_name('.text')
assert extra['sh_addr']==cut and extra['sh_size']<0x4000
def hook(addr,expect,name):
 assert b[addr:addr+4].hex()==expect,(name,b[addr:addr+4].hex())
 t=obj.get_section_by_name('.symtab').get_symbol_by_name(name)[0]['st_value']
 emit(addr,branch(addr,t))
hook(0x1b688b8,'fc0216aa','padIntent')
hook(0x1b69150,'48279f1a','sensorTest')
hook(0x1b69168,'1c0116aa','sensorMerge')
hook(0x1b68ca0,'a8021caa','keyboard')
hook(0x1b68e44,'a8021caa','dualTouch' if dual else 'touch')
hook(0x1b68ed0,'690200b9','publish')
hook(0x407cc04,'680a080b','channelA')
hook(0x407cc28,'680a080b','channelB')
hook(0x1ba1688,'e9e701b2','recover')
hook(0x407cd60,'48e30011','shake')
if handheld:
    hook(0x65ecb4c,'687e40b9','handheld')
if dual:
    # Only the plain file screen. Keep DrawToggle under modal windows.
    assert b[0x1bdbdc0:0x1bdbdc4].hex()=='390c0094'
    assert b[0x1bdcd90:0x1bdcd94].hex()=='48070037'
    emit(0x1bdbdc0,0xd503201f)
    emit(0x1bdcd90,branch(0x1bdcd90,0x1bdce78))
    # E1: skip dLogoScreen's layout draw and accept only its boot check.
    assert b[0x5c0ce08:0x5c0ce0c].hex()=='fd7bbba9'
    emit(0x5c0ce08,0x52800028,0xb9000c08,0xd65f03c0) # cpu->gpr[3]=1; ret
    assert b[0x38f92d0:0x38f92d4].hex()=='680e40b9'
    emit(0x38f92d0,0x52800028)
    # Do not activate ControllerInformation (+0x209), including slow writes.
    for addr,word in [(0x38fa02c,'28008052'),(0x38fa0c4,'29008052'),
                      (0x38fa12c,'21008052'),(0x38fa144,'21008052')]:
        imm(addr,word,0)
    # Preserve fade, warning flags and sound readiness. Go directly to
    # NandCommandEndWait instead of KeyWait, which starts the prompt cue.
    imm(0x38fb3d0,'09c98e52',0x76c8)
    hook(0x38fe968,'1fc000f8','logoDone')
    hook(0x38fe974,'fd7bbca9','bootNotice')
    hook(0x3900e10,'fd7bbca9','bootWarning')
    hook(0x67dcac0,'6208201e','canvasProject')
    hook(0x7421bec,'d65400f0','gameUsage')
    hook(0x7421c70,'c85400f0','lowBuffer')
    hook(0x1b681f4,'e9021812','faceJump')
    hook(0x1b68208,'ff061772','faceRun')
    hook(0x1b68480,'eb021512','faceExtra')
    hook(0x1c389c0,'e0c30491','keyboardSigns')
    assert b[0x1c3817c:0x1c38180].hex()=='bf1600f1'
    emit(0x1c3817c,0xf1000ebf) # controller: only replace the first three cells
    # freq * channels * 2 * 56 ms instead of 120 ms, both copies.
    for q in (0x1b9999c,0x1b99a04):
        assert b[q:q+8].hex()=='09dd78d3281108cb'
        emit(q,0xd379e109,0xcb081128)
        dump(md.disasm(bytes(b[q:q+8]),q))
    hook(0x1b999f4,'ec195e95','queueReadTuned')
    hook(0x1b99a30,'1f4133eb','queueSample')
    # Redirect only the 2D life/collection emitters. Keep the game's
    # counter updates, world effects, coin100 and audio intact.
    emitter=obj.get_section_by_name('.symtab').get_symbol_by_name('dualHudEmitter')[0]['st_value']
    for site in (0x38cf478,0x38cf658,0x38d6de0,0x38d7d84):
        assert b[site:site+4]==struct.pack('<I',branch(site,labels['hudEmitter'],True))
        emit(site,branch(site,emitter,True))
    # NetplayUi::Draw only. Remove the file toolbar and its focus,
    # suppress both fallback settings buttons and their input regions.
    for site,old,value in ((0x1bda1c0,'faa9fc97',0), (0x1bda198,'fbacfc97',0),
                           # Skip the matching window expansion in Draw as well.
                           (0x1bda898,'37580194',1), (0x1bdacd8,'1d570194',1),
                           (0x1bdce88,'bb4e0194',1), (0x1bdced0,'9f4e0194',1)):
        assert b[site:site+4].hex()==old
        emit(site,0x52800000 | (value<<5))  # mov w0, #value
    hook(0x5137a08,'fd7bbda9','dualLifeText')
    hook(0x2b5ce18,'7da07f94','reservePickup')
    hook(0x1b6089c,'a8835fb8','courseSample')
dump(md.disasm(extra.data(),cut))
# Expand file between RX and RELRO without moving any existing virtual address.
h=elf.header
def qword(pos,val): struct.pack_into('<Q',b,pos,val)
for i,seg in enumerate(elf.iter_segments()):
 pos=h.e_phoff+i*h.e_phentsize
 if seg['p_offset']>=cut:qword(pos+8,seg['p_offset']+0x4000)
 if i==1:
  assert seg['p_flags']==5 and seg['p_memsz']==seg['p_filesz']==cut
  qword(pos+32,cut+extra['sh_size']);qword(pos+40,cut+extra['sh_size'])
 if i==3:
  assert seg['p_flags']==6 and seg['p_vaddr']+seg['p_memsz']==labels['digital']
  qword(pos+40,seg['p_memsz']+(112 if dual else 24 if handheld else 16))
for i,sec in enumerate(elf.iter_sections()):
 if sec['sh_offset']>=cut:qword(h.e_shoff+i*h.e_shentsize+24,sec['sh_offset']+0x4000)
qword(40,h.e_shoff+0x4000)
b[cut:cut]=extra.data().ljust(0x4000,bytes(1))

(stage/'libmain.so').write_bytes(b)
