from pathlib import Path
import struct,re
def title():
 rel='files/US/Layout/openingTitle/openingTitle.arc'
 b=bytearray((Path('test11/overlay')/rel).read_bytes())
 def u16(p):return struct.unpack_from('>H',b,p)[0]
 def u32(p):return struct.unpack_from('>I',b,p)[0]
 # Preserve all logo/er/tick poses. Hermite slopes scale inversely
 # with time, so their screen-space trajectories stay the same.
 for p,old,new in [(1416,161,73),(2472,61,13),(3372,11,6)]:
  assert b[p:p+4]==b'pai1' and u16(p+8)==old
  scale=(new-1)/(old-1)
  struct.pack_into('>H',b,p+8,new)
  for m in re.finditer(b'RLPA|RLVC|RLMC',b[p:p+u32(p+4)]):
   t=p+m.start()
   for i in range(b[t+4]):
    a=t+u32(t+8+4*i)
    assert b[a+2]==2
    for k in range(u16(a+4)):
     q=a+u32(a+8)+12*k
     assert q+12<=p+u32(p+4)
     frame,v,slope=struct.unpack_from('>3f',b,q)
     struct.pack_into('>3f',b,q,frame*scale,v,slope/scale)
 out=Path('test12/overlay')/rel
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(b)
if __name__=='__main__':title()
def patch_menu(j,f,sub):
 title()
 sub(f,"name[2]=='1'?\"_01\":\"_00\"","name[2]=='1'?\"_00\":\"_01\"")
 # Keep file taps while the native cursor is animating, then commit
 # directly from SelectWait. The selected slot still goes through WPAD.
 sub(f,'if(scene==10) {\n        u32 file=', 'bool fileMoving=false;\n    if(scene==10) {\n        u32 file=')
 sub(f,'v[SCREEN]=state==0x80992050?4:6;', 'fileMoving=state==0x80992010; v[SCREEN]=4;')
 sub(f,'bool moving=false;', 'bool moving=fileMoving;')
 sub(f,'    titleInput(frame);','''    // Never leak an old confirm into the next setup screen.
    if(menu>=4 && menu<=12 && menu!=screen) frames=held=0;
    titleInput(frame);''')
 sub(f,'    if(screen!=1 && screen!=2) return;', '''    static u32 prev,age;
    if(screen!=1 && screen!=2) {prev=age=0;return;}
    if(screen==1) {
        // dEventOpeningTitle: +208 state manager. Its third and fourth
        // states run inPress and then listen for a button edge.
        u32 obj=menuObject(0x2bb);
        u32 state=obj?word(obj+0x23c):0;
        if(state!=prev) {
            __android_log_print(ANDROID_LOG_INFO,"PropMenu","title obj=%x state=%x frame=%u",obj,state,age);
            prev=state;
        }
        if(!v[FADE])age++;
        bool known=state>=0x80991e10 && state<=0x80991f10;
        v[CAN_USE]=state==0x80991ed0 || (!known && age>=120);
        if(state==0x80991f10)life=pulse=gap=0;
    }else prev=age=0;''')
 sub(f,'if((cmd>>8)==screen && !life) life=240;', '''if((cmd>>8)==screen && !life) life=240;
    if(screen==1 && !v[CAN_USE]){
        atomic_store(stats+7,0);
        if(life)--life;
        return;
    }''')
 c=j/'CourseScreen.java'
 sub(c,'int page=next[0]!=0 ? 0 :','int page=next[0]!=0 || (screen==1 && next[22]==0) ? 0 :')
 sub(c,'if(menuPage==1) state[10]=TitleView.phase(now);','if(v[12]==1 || v[12]==2) state[10]=TitleView.phase(now);')
 sub(c,'if(t<1 || menuPage==1) postOnAnimation(redraw);','if(t<1 || v[12]==1 || v[12]==2) postOnAnimation(redraw);')

 sub(c,'else if(landscape!=null && menuPage==1) landscape.background(c,now);','else if(landscape!=null && (v[12]==1 || v[12]==2)) landscape.background(c,now);')
 # Slot cards are arranged horizontally on the touch screen. Mirror
 # left/right onto the original vertical list, suppressing up/down.
 sub(f,'    atomic_store(stats+11,active);','''    if(v[SCREEN]==4 && !v[FADE] && atomic_load(&setupVisible) &&
       !atomic_load(stats+7)) {
        atomic_store(stats+11,1);
        atomic_store(stats+7,raw==4?1:raw==8?2:0);
        pending=0;
        return;
    }
    atomic_store(stats+11,active);''')
