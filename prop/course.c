// E1 stage observer. Only the game thread reads PPC objects. The display
// thread copies one coherent sample without ever blocking simulation.
#include <jni.h>
#include <aaudio/AAudio.h>
#include <android/log.h>
static void gameUsage(AAudioStreamBuilder *builder) {
    AAudioStreamBuilder_setUsage(builder,AAUDIO_USAGE_GAME);
}
static void tuneStream(AAudioStream *s) {
    if (!s || AAudioStream_getDirection(s)!=AAUDIO_DIRECTION_OUTPUT) return;
    int burst=AAudioStream_getFramesPerBurst(s);
    if (burst<=0) return;
    int target=burst>=768 ? burst+512 : 2*burst;
    int rate=AAudioStream_getSampleRate(s);
    if (target<rate/100) target=rate/100;
    int old=AAudioStream_getBufferSizeInFrames(s);
    int now=target<old ? AAudioStream_setBufferSizeInFrames(s,target) : old;
    __android_log_print(ANDROID_LOG_INFO,"PropSound","rate=%d burst=%d frames=%d -> %d",rate,burst,old,now);
}
#include <stdbool.h>
#include <stdint.h>
#include <stdatomic.h>
#include <dlfcn.h>
#include <string.h>

typedef uint32_t u32;
typedef bool (*Reader)(u32, u32 *);
static Reader read32;
// Slightly accelerate SDL's existing resampler only when the game runs
// ahead of the output clock. Average across several mixer callbacks to
// avoid following the 20 ms sawtooth on Bluetooth.
static bool (*setRatio)(void *,float);
static int paceQueue(int bytes,void *stream,int channels,int rate) {
    static void *prev;
    static int count;
    static float mean,ratio;
    if(!stream || channels!=2 || rate!=32000) return bytes;
    if(prev!=stream) {
        prev=stream; mean=0; count=0; ratio=1;
    }
    mean+=((float)bytes-mean)/32;
    if(++count==16) {
        count=0;
        float delta=(mean-2432.0f)/384000.0f;
        if(delta<0) delta=0;
        if(delta>0.005f) delta=0.005f;
        float next=1.0f+delta;
        if((next>ratio+0.00025f || next<ratio-0.00025f || (next==1 && ratio!=1))
           && setRatio(stream,next)) ratio=next;
    }
    return bytes;
}
static _Atomic u32 *stats;
static u32 word(u32 a) {
    u32 v = 0;
    return read32(a, &v) ? v : 0;
}
static float scalar(u32 a) {
    u32 bits = word(a);
    float v;
    memcpy(&v, &bits, 4);
    return v;
}
enum { COURSE, PAUSED, LIVES, COINS, SCORE, TIME, SAVED, FOUND, POSITION, AREA, X, Y, SCREEN, CURSOR, CHARACTER, PICK_X, PICK_Y, FADE, WIPE_CENTER, DELIVERY, ITEM_X, ITEM_Y, CAN_USE, COUNT };
static _Atomic int values[COUNT];
static atomic_uint sequence;
static atomic_bool enabled, setupVisible;
JNIEXPORT void JNICALL Java_com_wither_nsmbw_CourseScreen_setupVisible(JNIEnv *env,jclass cls,jboolean shown) {
    atomic_store(&setupVisible,shown);
    if(stats && !shown) atomic_store(stats+16,0);
}

// E1 80162d00. The player can be absent during transitions.
static u32 player(void) {
    u32 id = word(0x80354e10);
    if (!id) return 0;
    u32 node = word(0x80377a70 + (id & 7)*8);
    for (int i=0; node && i<128; ++i, node=word(node+4)) {
        u32 p = word(node+8);
        if (p && word(p)==id) return p;
    }
    return 0;
}
// EVENT_OPENING_TITLE in the E1 process tree. Scene 5 is shared
// with playable courses and the idle replays.
static u32 menuObject(u32 profile) {
    u32 node=word(0x80377a10);
    for(int budget=4096;node && budget>0;--budget) {
        u32 owner=word(node+16);
        if(owner && (word(owner+8)>>16)==profile) return owner;
        u32 child=word(node+4);
        if(child) { node=child; continue; }
        while(node && --budget>0) {
            u32 next=word(node+12);
            if(next) { node=next; break; }
            node=word(node);
        }
    }
    return 0;
}
// A single eventfd wakes the Android display queue. The game never waits
// for a surface, an allocation, or a call into the Java VM.
#include <sys/eventfd.h>
#include <unistd.h>
static int displayEvent=-1;
static atomic_uint command, epoch;
static bool (*writeWord)(u32,u32);
static bool (*blocked)(void);
// Offsets in the pinned Android runtime Ui, relative to its screen field.
static volatile const unsigned char *overlay;
static unsigned overlayField(unsigned offset) {
    return *(volatile const u32 *)(overlay+offset);
}

JNIEXPORT jint JNICALL Java_com_wither_nsmbw_CourseScreen_events(JNIEnv *env,jclass cls) {
    return displayEvent<0 ? -1 : dup(displayEvent);
}
JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_CourseScreen_choose(JNIEnv *env,jclass cls,jint screen,jint item) {
    if(!atomic_load(&enabled) || (screen>2 && atomic_load(&values[FADE])) || screen!=atomic_load(&values[SCREEN])) return JNI_FALSE;
    if(item<0 || !(screen==14 ? item<=4 || item==7 : screen==13 ? item<208 : screen==4 ? item<=7 : screen==12 ? item==0 || item==7 : screen==11 ? item==7 : screen==9 ? item<=1 :
        screen==7 || screen==8 || screen==10 ? (item==7 || (item<=3 && (screen!=10 || item))) :
        (screen==1 || screen==2) && item==7)) return JNI_FALSE;
    unsigned empty=0;
    return atomic_compare_exchange_strong(&command,&empty,(screen<<8)|(item+1));
}

// The title and attract replay poll edges only after their opening fade.
// Keep an early press local to that screen. Cancel on the first outgoing
// fade after a pulse, so it cannot confirm a save or skip another screen.
static void titleInput(int *v) {
    static unsigned owner,life,pulse,gap,serial;
    unsigned screen=v[SCREEN], generation=atomic_load(&epoch);
    if(owner!=screen || serial!=generation) {
        owner=screen;
        serial=generation;
        life=pulse=gap=0;
    }
    if(screen!=1 && screen!=2) return;
    unsigned cmd=atomic_exchange(&command,0);
    // E1 also locks input for its logo animation after the fade.
    if((cmd>>8)==screen && !life) life=240;
    if((v[FADE] && (pulse || gap)) || (life && blocked && blocked()))
        life=pulse=gap=0;
    unsigned mask=0;
    if(life) {
        if(!v[FADE]) {
            if(gap) --gap;
            else {
                if(!pulse) pulse=3;
                mask=0x100;
                if(!--pulse) gap=7;
            }
        }
        if(!--life) pulse=gap=0;
    }
    // The title has no cursor. Keep the start button depressed while
    // its first press is waiting for the original animation to finish.
    v[CURSOR]=life!=0;
    atomic_store(stats+7,mask);
}
// Called at beginPad. Apply taps to the live E1 cursor before WPAD confirm.
static void navigate(int *frame,u32 scene,u32 object,bool moving) {
    unsigned screen=frame[SCREEN],cursor=frame[CURSOR];
    static unsigned serial,menu,target,frames,held,mask;
    unsigned next=atomic_load(&epoch);
    titleInput(frame);
    if(screen==1 || screen==2) {
        frames=held=0;
        return;
    }
    if(serial!=next || frame[FADE]) {
        serial=next;
        frames=held=0;
    }
    unsigned request=atomic_exchange(&command,0);
    if(request && !frame[FADE] && !frames && !held && (request>>8)==screen) {
        menu=screen;
        target=(request&255)-1;
        frames=90;
        __android_log_print(ANDROID_LOG_INFO,"PropMenu","game action %u screen %u cursor %u",target,screen,cursor);
    }
    if(!frames && !held) return;
    if((menu==4 ? (scene!=10 || overlayField(0)!=0) : screen!=menu) || (blocked && blocked())) {
        frames=held=0;
    } else if(held) {
        held--;
    } else if(frames && --frames && screen==menu && !moving) {
        if(menu==14) {
            // WPAD 2, screen up/down/left/right and 1. Never write a
            // selection into the setup layouts from the castle.
            static const u32 buttons[]={0x100,2,1,8,4};
            mask=target==7 ? 0x200 : buttons[target];
            held=3;
            frames=0;
            atomic_store(stats+7,mask);
            return;
        }
        if(menu>=7) {
            // Only the current, settled E1 object may receive a tap. Let its
            // normal WPAD handler validate availability and run animations.
            u32 field=0,value=target;
            if(menu!=12 && target!=7 && target!=cursor) {
                if(menu==8) { field=object+0x2e0; value=4-target; }
                else field=object+(menu==9?0x6c8:0x26c);
            }
            frames=0;
            if(!field || (writeWord && writeWord(field,value) && word(field)==value)) {
                mask=target==7?0x200:0x100;
                held=3;
                if(target!=7) frame[CURSOR]=target;
            }
            atomic_store(stats+7,held?mask:0);
            return;
        }
        if(menu==4 && cursor<5 && target<5 && cursor!=target) {
            u32 file=menuObject(0x2d5);
            if(!file || word(file+0x238)!=0x80992050 || !writeWord ||
               !writeWord(file+0x2a4,target) || word(file+0x2a4)!=target) {
                frames=0;
                atomic_store(stats+7,0);
                return;
            }
            cursor=frame[CURSOR]=target;
        }
        mask=target==5?0x1000:target==6?0x10:target==7?0x200:0x100;
        frames=0;
        held=3;
    }
    atomic_store(stats+7,held?mask:0);
}
// E1 nw4r::lyt::Pane tree. Only alter live setup layouts. Other scenes
// reuse characterChange.arc, including in-game controller management.
static bool guestPane(u32 p) {
    return !(p&3) && ((p>=0x80000000 && p<0x817fff00) || (p>=0x90000000 && p<0x93ffff00));
}
static void setupPane(u32 p,int depth,int *budget,int count) {
    if(depth>12 || --*budget<0 || !guestPane(p)) return;
    char name[17]={0};
    for(int i=0;i<16;i+=4) {
        u32 chunk=__builtin_bswap32(word(p+0xbc+i));
        memcpy(name+i,&chunk,4);
        if(!chunk) break;
    }
    if((count==-2 && !strcmp(name,"N_cSArrow_00")) ||
       (count==-1 && (!strcmp(name,"P_InfoBaseS_00") || !strcmp(name,"P_InfoBase_00"))) ||
       !strcmp(name,"N_back") || (!count && !strcmp(name,"N_yesnoButton_0"))) {
        writeWord(p+0x2c,0x45000000); // move the parent and its cursor anchors together
    }
    if(count>0 && !strncmp(name,"P_",2) && name[2]>='1' && name[2]<='4' &&
       (!strcmp(name+3,"_02") || !strcmp(name+3,name[2]=='1'?"_01":"_00"))) {
        // A single centered live preview of the current party size.
        writeWord(p+0x2c,name[2]-'0'==count?0:0x45000000);
        writeWord(p+0x30,0x41a00000);
    }
    u32 head=p+0x14;
    for(u32 n=word(head);n!=head && guestPane(n) && *budget>0;n=word(n))
        setupPane(n-4,depth+1,budget,count);
}
static void setupPreview(u32 obj,int count) {
    if(!atomic_load(&setupVisible) || !guestPane(obj) || !writeWord) return;
    for(int off=0x70;off<(count<0?0x260:0x600);off+=4) {
        u32 p=word(obj+off);
        if(guestPane(p) && word(p+0xbc)==0x526f6f74 && word(p+0xc0)==0x50616e65) {
            int budget=180;
            setupPane(p,0,&budget,count);
            break;
        }
    }
}
// E1 refreshes card contents from +0x2e0 in its selection wait state.
// Set the final index once. Never dispatch a horizontal scroll or confirm.
static void gridPad(int *v,u32 card,bool moving) {
    static unsigned previous,pending;
    unsigned raw=atomic_load(stats+10);
    unsigned edge=raw & ~previous;
    previous=raw;
    bool active=!v[FADE] && v[SCREEN]==8 && atomic_load(&setupVisible) && writeWord;
    atomic_store(stats+11,active);
    if(!active || atomic_load(stats+7) || (blocked && blocked())) {
        pending=0;
        return;
    }
    if(edge) pending=edge;
    if(moving || !pending) return;
    unsigned key=pending;
    pending=0;
    int pos=v[CURSOR],next=pos;
    if(key==1 && pos<2) next+=2;
    if(key==2 && pos>=2) next-=2;
    if(key==4 && pos<3) next++;
    if(key==8 && pos>0) next--;
    if(pos!=next && writeWord(card+0x2e0,4-next) && word(card+0x2e0)==4-next)
        v[CURSOR]=next;
}

// E1 mPlayerType orders Blue before Yellow. FileView's character
// cards and the shared portrait texture set order Yellow before Blue.
static unsigned portraitIndex(unsigned type) {
    static const unsigned portrait[]={0,1,3,2};
    return portrait[type&3];
}
#include "world_map.h"
// P1 course reserve. Only the request crosses threads. E1 r28 indexes
// mushroom, fire, propeller, penguin, mini and ice in that order.
static void (*constructItem)(u32 *);
static void (*startSystemSe)(u32 *);
// E1 SE_SYS_STOCK_ITEM and SE_SYS_STOCK_ITEM_USE. Submit only on the
// simulation thread, through the game's own mixer and volume settings.
static void reserveSound(const u32 *cpu,unsigned cue) {
    u32 audio=word(0x8042a488);
    if(!startSystemSe || !writeWord || !guestPane(audio) ||
       cpu[1]<0x80001000 || cpu[1]>=0x81800000) return;
    _Alignas(16) u32 call[116];
    memcpy(call,cpu,sizeof(call));
    u32 sp=(cpu[1]-96)&~15u;
    if(!writeWord(sp,cpu[1])) return;
    call[1]=sp; call[3]=audio; call[4]=cue; call[5]=1;
    startSystemSe(call);
}
static u32 reserve, reserveCourse;
// E1 dMj2dGame_c. Keep the extension in the slot before its CRC at
// +0x97c. Never claim a nonzero word from another mod or a newer format.
static u32 reserveOwner, reserveSaved;
static u32 reserveAddress(u32 sda) {
    u32 mgr=sda?word(sda-0x5640):0, header;
    if(!guestPane(mgr) || !read32(mgr+0x24,&header)) return 0;
    unsigned slot=(header>>8)&255;
    if(slot>=3) return 0;
    u32 file=mgr+0x6c0+slot*0x980;
    return word(file)>>24==14 ? file+0x978 : 0;
}
static u32 unpackReserve(u32 raw) {
    return raw>=0x44445301 && raw<=0x44445306 ? raw&255 : 0;
}
static void syncReserve(u32 address) {
    u32 raw;
    if(!address || address!=reserveOwner || reserveSaved==reserve ||
       !writeWord || !read32(address,&raw) || (raw && !unpackReserve(raw))) return;
    u32 next=reserve ? 0x44445300|reserve : 0;
    if(writeWord(address,next) && word(address)==next) reserveSaved=reserve;
}
enum { FLIGHT_TICKS=15 };
static unsigned delivery,storeCue;
static float propellerY;
static atomic_uint useRequest;

JNIEXPORT void JNICALL Java_com_wither_nsmbw_CourseScreen_useReserve(JNIEnv *env,jclass c) {
    if(atomic_load(&enabled) && atomic_load(&values[CAN_USE]))
        atomic_store(&useRequest,atomic_load(&values[COURSE]));
}
static bool reservePickup(const u32 *cpu) {
    unsigned next=cpu[28]+1;
    if(cpu[29]!=2 || cpu[5]!=0 || !reserveCourse || !constructItem ||
       next>6 || !next) return false;
    // A released item can fill the empty slot again on a redundant pickup.
    if(reserve && (next==1 || reserve==next)) return false;
    delivery=0;
    reserve=next;
    storeCue=25;
    return true;
}
static bool dropItem(const u32 *cpu,u32 p,unsigned item) {
    // Give dActor_c::construct its own E1 context and aligned stack area.
    // Keep the vector alive until the constructor has copied it.
    // EN_ITEM settings are block IDs. Bit 7 forces the full power-up
    // even if the recipient has since shrunk.
    static const u32 setting[]={0,8,9,21,17,25,14};
    if(!constructItem || !writeWord || item<1 || item>6 ||
        cpu[1]<0x80001000 || cpu[1]>=0x81800000) return false;
    _Alignas(16) u32 call[116];
    memcpy(call,cpu,sizeof(call));
    u32 sp=(cpu[1]-96)&~15u, pos=sp+48;
    // E1 red-coin reward at 80a94410: P1, full item, camera top + 2, Z=0.
    u32 cam=word(0x80429e00);
    if(!cam) return false;
    float y=item==3 ? propellerY : scalar(cam+0x3c)+2.f;
    u32 bits;
    memcpy(&bits,&y,4);
    if(!writeWord(sp,cpu[1]) || !writeWord(pos,word(p+0xac)) ||
       !writeWord(pos+4,bits) || !writeWord(pos+8,0)) return false;
    call[1]=sp; call[3]=60; call[4]=(item==3 ? 0x80 : 0x2080)|setting[item];
    call[5]=pos; call[6]=0; call[7]=0;
    constructItem(call);
    if(!call[3]) return false;
    return true;
}
// E1 daPyDemoMng_c::setDemoMode writes +4 (goal sequence = 1).
// Also check the individual player, including scripted movement, frozen
// actors and dAcPyKey_c::update using forced rather than live input.
static bool playerControl(u32 sda,u32 p) {
    if(!sda || !guestPane(p)) return false;
    u32 mgr=word(sda-0x59ec),mode,demo,stop,key,flags,status;
    return guestPane(mgr) && read32(mgr+4,&mode) && mode==0 &&
        read32(p+0x1460,&demo) && !(demo>>24) &&
        read32(sda-0x5988,&stop) && !(stop&0x0f000000) &&
        read32(p+0xea4,&key) && key<4 &&
        read32(p+0xeb4,&flags) && !(flags&0x181) &&
        read32(p+0x1020,&status) && !(status&(1u<<(118-96)));
}
static void reserveFrame(int *v,u32 scene,u32 mode,const u32 *cpu,u32 sda) {
    static bool held;
    bool minus=atomic_load(stats+12)!=0;
    bool pressed=minus && !held;
    held=minus;
    unsigned requested=atomic_exchange(&useRequest,0);
    // A goal can span several frames without a timer, followed by the map
    // and a life card. Keep only the item, never an in-flight request.
    static bool cleared;
    u32 address=(reserveCourse || v[COURSE]) ? reserveAddress(sda) : 0;
    if(reserveOwner && address && address!=reserveOwner) {
        reserveOwner=reserveCourse=reserve=delivery=storeCue=0;
        cleared=false;
        requested=0;
    }
    if(scene==10 || scene==6 || scene==8 || (scene==5 && (mode==2 || mode==3))) {
        reserveCourse=reserve=0;
        reserveOwner=0;
        cleared=false;
    } else if(scene!=5 || mode!=0 || v[SCREEN]==14 || v[SCREEN]==16) {
        if(reserveCourse && !cleared) reserve=0;
        syncReserve(address);
        if(reserveOwner) reserve=0; // next entry reads its own file
        reserveOwner=0;
        reserveCourse=0;
        cleared=false;
    }
    if(reserveCourse && sda && reserve) {
        u32 mgr=word(sda-0x59ec);
        if(guestPane(mgr) && word(mgr+4)==1) cleared=true;
    }
    if(!v[COURSE] || v[FADE] || reserveCourse!=(unsigned)v[COURSE]) delivery=storeCue=0;
    if(!v[COURSE]) return;
    if(reserveCourse!=(unsigned)v[COURSE]) {
        if(reserveCourse && !cleared) reserve=0;
        syncReserve(address);
        reserveCourse=v[COURSE];
        cleared=false;
    }
    if(!reserveOwner && address) {
        u32 raw;
        if(read32(address,&raw) && (!raw || unpackReserve(raw))) {
            reserveOwner=address;
            reserve=reserveSaved=unpackReserve(raw);
        }
    }
    syncReserve(address);
    if(!reserve) return;
    if(storeCue && !v[PAUSED] && --storeCue==0) reserveSound(cpu,185);
    u32 p=player(), cam=word(0x80429e00);
    bool playable=scene==5 && mode==0 && cam && v[TIME]>0 && !v[PAUSED] &&
        !v[FADE] && !(blocked && blocked()) && playerControl(sda,p);
    if(!playable) delivery=0;
    else {
        if(delivery) {
            if(--delivery==0 && dropItem(cpu,p,reserve)) {
                reserve=0;
                syncReserve(address);
                reserveSound(cpu,186);
            }
        } else if(pressed || requested==reserveCourse) {
            // Anchor height at the press, so a jump during the flight can catch it.
            propellerY=scalar(p+0xb0)+38.f;
            storeCue=0;
            delivery=FLIGHT_TICKS;
        }
    }
    if(cam && p && (delivery || reserve!=(unsigned)atomic_load(&values[CURSOR]))) {
        float w=scalar(cam+0x40),h=scalar(cam+0x44);
        float x=w>1 ? (scalar(p+0xac)-scalar(cam+0x38))/w : .5f;
        float target=delivery ? propellerY : scalar(p+0xb0)+14.f;
        float y=h>1 ? (scalar(cam+0x3c)-target)/h : .5f;
        v[ITEM_X]=(x>=0 && x<=1)?(int)(1200*x):600;
        v[ITEM_Y]=delivery && reserve!=3 ? 108 : (y>=0 && y<=1)?(int)(720*y):360;
    }
    v[CAN_USE]=playable && reserve && !delivery;
    v[DELIVERY]=delivery ? 1+(FLIGHT_TICKS-delivery)*1000/FLIGHT_TICKS : 0;
    v[CURSOR]=reserve;
}

// E1 dFader_c::calc uses the current mFaderBase_c at r13-0x5240.
// Match the game's frame counter even for the shaped wipes. Bit 8
// blocks new input through the final zero-alpha frame. Bits 9..23
// carry the radius, or coverage in thousandths if bit 24 is set.
static unsigned fadeState(u32 sda,int *center) {
    u32 f=sda?word(sda-0x5240):0;
    if(!guestPane(f)) return 0;
    u32 status=word(f+4);
    if(status==1 || status>3) return 0;
    if(!status) return 511;
    // The four layout wipes advance their BRLAN players instead of
    // mCurrFrame. Their black window pane follows the authored alpha.
    u32 calc=word(word(f)+0x1c);
    if(calc==0x8001b580 || calc==0x8001bd70 || calc==0x8001c340 || calc==0x8001c860) {
        u32 pane=word(f+0x1b0);
        if(guestPane(pane)) {
            unsigned opacity=word(pane+0xb8)>>24;
            if(opacity>=254) opacity=255;
            if(calc==0x8001bd70) {
                // The pipe wipe translates a scalloped panel from Y=490 to 10.
                float t=(490.f-scalar(pane+0x30))/480.f;
                if(t>=0 && t<=1) return 0x1000000|((unsigned)(t*1000+.5f)<<9)|256|opacity;
            }
            // The three window wipes shrink to 16 units.
            // The outer 8 units on each side are its black border.
            unsigned radius=0;
            if(calc==0x8001b580) {
                // CenterPosSet moves the root; the animated window stays local.
                u32 root=word(f+0x1ac);
                if(guestPane(root)) {
                    // BRLYT uses a 608 by 456 canvas before the upper display stretch.
                    float x=scalar(root+0x2c)/608.f+.5f;
                    float y=.5f-scalar(root+0x30)/456.f;
                    if(x>=-.5f && x<=1.5f && y>=-.5f && y<=1.5f) {
                        x=x<0?0:x>1?1:x;
                        y=y<0?0:y>1?1:y;
                        *center=1+(int)(x*960+.5f)+((int)(y*720+.5f)<<16);
                    }
                }
            }
            if(calc!=0x8001bd70 && word(f+(calc==0x8001b580?0x1bc:0x1b4))==1) {
                float opening=scalar(pane+0x4c)-16.f;
                float scale=scalar(pane+0x44);
                if(opening>.01f && opening<=14 && scale>0 && scale<=1024) {
                    float factor=calc==0x8001b580 ? 225.f : 305.f;
                    radius=(unsigned)((opening-.01f)*scale*factor/456.f);
                }
            }
            return (radius<<9)|256|opacity;
        }
    }
    unsigned duration=word(f+8)&65535, frame=word(f+12)>>16;
    unsigned alpha=duration && frame<duration ? frame*255/duration : 255;
    return 256 | (status==2 ? 255-alpha : alpha);
}

// The stage number stays unchanged through doors and pipes. During the
// handoff E1 can release a layout before the next fader is ready.
// Only bridge a committed dNext request, never a queued multiplayer wait.
static unsigned transferFade(u32 sda, unsigned fade) {
    static unsigned frames;
    u32 next=sda ? word(sda-0x56c0) : 0;
    if(!guestPane(next) || (word(next+0x18)>>8)!=0x010101) {
        frames=0;
        return fade;
    }
    if(frames<32) ++frames;
    if(fade) return fade;
    if(atomic_load(&values[FADE])==511) return 511;
    return 256 | (frames*255/32);
}

static void sample(u32 sda,u32 *cpu) {
    static unsigned tick;
    if (!atomic_load(&enabled)) return;
    ++tick;
    int v[COUNT] = {0};
    u32 scene = word(0x80428730) & 65535;
    atomic_store(stats,scene);
    if (tick%600==0) {
        static u32 lastN,lastSum,lastDropped;
        u32 n=atomic_load(stats+1), sum=atomic_load(stats+2), dropped=atomic_load(stats+3);
        if (n!=lastN) __android_log_print(ANDROID_LOG_INFO,"PropSound","queue mean %u bytes in %u blocks, dropped %u",
                (sum-lastSum)/(n-lastN), n-lastN, dropped-lastDropped);
        lastN=n; lastSum=sum; lastDropped=dropped;
    }
    u32 mode = word(0x8042a204);
    static bool entered,fromTitle;
    if(scene==5 || scene==10 || scene==3 || scene==8 || atomic_load(stats+6)==2) entered=true;
    if(scene==10 || scene==3) fromTitle=false;
    v[SCREEN]=entered ? 3 : 0;
    // Keep the lower panel dark behind the black pre-course life card.
    // E1 scene 6 reloads the title with no live fader. A replay also
    // clears its mode before the next stage is ready.
    bool bridge=scene==6 || (fromTitle && scene==5 && mode==0);
    if(entered) v[FADE]=(scene==7 || bridge) ? 511 : fadeState(sda,&v[WIPE_CENTER]);
    v[FADE]=transferFade(scene==5 && mode!=2 && mode!=3 ? sda : 0,v[FADE]);
    if(scene==5 && mode==2 && menuObject(0x2bb)) {
        fromTitle=true;
        v[SCREEN]=1;
    } else if((scene==5 && mode==3) || (scene==8 && fromTitle)) v[SCREEN]=2;
    // E1 updates the actual selection at the start of its move animation.
    // Publish this for rendering immediately. Keep input gated on SelectWait.
    if(scene==10) {
        u32 file=menuObject(0x2d5);
        u32 state=file?word(file+0x238):0;
        if((state==0x80992050 || state==0x80992010) && overlayField(0)==0) {
            u32 cursor=word(file+0x2a4);
            if(cursor<5) {
                v[SCREEN]=state==0x80992050?4:6;
                v[CURSOR]=cursor;
            }
        }
    }
    u32 object=0;
    bool moving=false;
    // 7 story count, 8 P1 character, 9 final choice, 10 multiplayer
    // count, 11 waiting for peers, 12 controller re-entry.
    if(scene==10 && v[SCREEN]==3 && !overlayField(0)) {
        u32 sp=menuObject(0x2bc), state=sp?word(sp+0x9c):0;
        u32 ch=menuObject(0x2b6), cs=ch?word(ch+0x5c8):0;
        if(state>=0x80995400 && state<=0x80995580 && word(sp+0x26c)<4)
            setupPreview(sp,1+word(sp+0x26c));
        if(ch && cs>=0x80994528 && cs<=0x809947a8) setupPreview(ch,0);
        if(state==0x809954c0 || state==0x80995500 || state==0x80995480) {
            u32 pos=word(sp+0x26c);
            static int countPage=7;
            if(state!=0x80995480) countPage=state==0x80995500?10:7;
            if(pos<4) {
                v[SCREEN]=countPage;
                v[CURSOR]=pos;
                object=sp;
                moving=state==0x80995480;
            }
        } else if(cs==0x809945a8) {
            u32 card=word(ch+0x74);
            if(card && (word(card+8)>>16)==0x2df) {
                // P1 uses a grid, so the old horizontal-only arrows mislead.
                setupPreview(word(card+0x78),-2);
                u32 indicator=word(card+0x7c);
                if(indicator && (word(indicator+8)>>16)==0x2e2) setupPreview(indicator,-1);
                u32 pos=word(card+0x2e0);
                if(pos>=1 && pos<=4) {
                    u32 phase=word(card+0x254);
                    if(phase==0x80990d38 && word(ch+0x6c4)>1) v[SCREEN]=11;
                    else if(phase==0x80990b78 || phase==0x80990bf8) v[SCREEN]=8;
                    else if(word(ch+0x6c4)>1 && phase==0x80990a78) v[SCREEN]=12;
                    v[CURSOR]=4-pos;
                    object=card;
                    moving=phase==0x80990bf8;
                }
            }
        } else if((cs==0x809946e8 ||
                  (cs==0x809946a8 && atomic_load(&values[SCREEN])==9)) &&
                  word(ch+0x6c8)<2) {
            // The six-frame button change still belongs to Ready. Keep
            // its panel mounted, but let SelectWait consume the next tap.
            moving=cs==0x809946a8;
            v[SCREEN]=9;
            v[CURSOR]=word(ch+0x6c8);
            object=ch;
        }
    }
    if(v[FADE] && v[SCREEN]>2) {
        atomic_store(&command,0);
        atomic_store(stats+7,0);
    }
    u32 info=scene==5 && sda ? word(sda-0x54b8) : 0;
    u32 course=info ? word(info+0x120c) : 0;
    // E1 01-41 is the castle lobby. Mode 4 plays a recorded input stream.
    bool castle=scene==5 && mode==0 && (course>>16)==40;
    unsigned room=(course>>16)&255;
    bool house=scene==5 && mode==0 && (course>>24)<9 && room>=25 && room<=28;
    if(house) {
        v[SCREEN]=16;
        v[AREA]=(course>>16)+0x101;
        v[POSITION]=(course>>8)&255;
        u32 type=word(0x80354e60);
        if(type<4) {
            v[SAVED]=portraitIndex(type);
            v[LIVES]=word(0x80354e90+type*4);
        }
    }
    if(castle) v[SCREEN]=14;
    if(scene==5 && mode==4) v[SCREEN]=15;
    atomic_store(stats+13,scene==5 && !castle && mode!=4);
    if(scene==3) {
        sampleWorld(v,sda,tick);
        worldInput(v);
    } else {
        if(mapBase) { mapBase=0; worldInput(v); }
        navigate(v,scene,object,moving);
    }
    gridPad(v,object,moving);
    static int last=-1;
    if(last!=v[SCREEN]) {
        last=v[SCREEN];
        __android_log_print(ANDROID_LOG_INFO,"CourseScreen","screen=%d scene=%u mode=%u",last,scene,mode);
    }
    if (!bridge && scene == 5 && mode==0 && !castle && !house && sda) {
        u32 timer = word(0x8042a070);
        unsigned world = course>>24, stage = (course>>16)&255;
        u32 bg = word(0x80429dd0);
        if (info && timer && bg && world<9 && stage<42) {
            v[COURSE] = (world+1)*100 + stage+1;
            v[PAUSED] = word(sda-0x56a0)>>24;
            u32 type = word(0x80354e60);
            if (type < 4) {
                v[CHARACTER]=portraitIndex(type);
                v[LIVES] = word(0x80354e90+type*4);
                v[COINS] = word(0x80354ea0+type*4);
            }
            v[SCORE] = word(sda-0x59c0);
            v[TIME] = (word(timer+4)+4095)>>12;
            // dGameDisplay_c::setCollect, dSaveMng::getSaveGame(-1).
            u32 saves = word(sda-0x5640);
            unsigned slot = saves ? (word(saves+0x24)>>8)&255 : 255;
            if (slot<3)
                v[SAVED] = word(saves+0x6c0+slot*0x980+0x6c+world*0xa8+stage*4)&7;
            for (int i=0; i<3; ++i)
                if (word(0x803741b0+4*i)<4) v[FOUND] |= 1<<i;
            // Saved Star Coins still score in E1. Only a first collection
            // participates in the temporary HUD and cross-screen flight.
            v[FOUND]&=~v[SAVED];
            u32 p=player();
            // Freeze the P1 pickup point in upper-screen pixels, even
            // while the camera pans or zooms during the transfer.
            static int pickupX,pickupY;
            if(v[FOUND] & ~atomic_load(&values[FOUND])) {
                u32 cam=word(0x80429e00);
                float w=scalar(cam+0x40),h=scalar(cam+0x44);
                float x=p && w>1 ? (scalar(p+0xac)-scalar(cam+0x38))/w : .5f;
                float y=p && h>1 ? (scalar(cam+0x3c)-scalar(p+0xb0)-14.f)/h : .5f;
                pickupX=(x>=0 && x<=1)?(int)(1200*x):600;
                pickupY=(y>=0 && y<=1)?(int)(720*y):360;
            }
            v[PICK_X]=pickupX; v[PICK_Y]=pickupY;
            float left=scalar(bg+0x90030), right=scalar(bg+0x90034);
            v[POSITION]=-1;
            if (p && right>left+1) {
                v[AREA]=1+((course>>8)&255);
                v[X]=(int)scalar(p+0xac);
                v[Y]=-(int)scalar(p+0xb0);
                float t=(scalar(p+0xac)-left)/(right-left);
                if (t>=-0.1f && t<=1.1f) v[POSITION]=t<0?0:t>1?1000:(int)(t*1000);
            }
        }
    }
    reserveFrame(v,scene,mode,cpu,sda);
    atomic_store(stats+16,v[COURSE]!=0 && atomic_load(&setupVisible));
    bool dirty=v[SCREEN]==4 || (v[SCREEN]>=6 && v[SCREEN]<MAP_PAGE);
    for(int i=0;!dirty && i<COUNT;i++) dirty=v[i]!=atomic_load(&values[i]);
    if(!dirty) return;
    atomic_fetch_add(&sequence,1);
    for (int i=0;i<COUNT;i++) atomic_store(&values[i],v[i]);
    atomic_fetch_add(&sequence,1);
    uint64_t one=1;
    if(displayEvent>=0) (void)write(displayEvent,&one,sizeof(one));
}

JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_CourseScreen_connect(JNIEnv *env,jclass c,jboolean on) {
    if (on && !read32) {
        void *handle=dlopen("libmain.so",RTLD_NOW|RTLD_NOLOAD);
        if (!handle) return JNI_FALSE;
        Reader r=(Reader)dlsym(handle,"_ZN6Memory9TryRead32EjRj");
        Dl_info info;
        if (!r || !dladdr((void*)r,&info) || (uintptr_t)r-(uintptr_t)info.dli_fbase!=0x1ac1d28)
            return JNI_FALSE;
        // The pinned build reserves this aligned slot after the camera state.
        uintptr_t base=(uintptr_t)info.dli_fbase;
        if (*(const u32*)(base+0x1b6089c)==0xb85f83a8) return JNI_FALSE;
        displayEvent=eventfd(0,EFD_NONBLOCK|EFD_CLOEXEC);
        if(displayEvent<0) return JNI_FALSE;
        writeWord=(bool(*)(u32,u32))dlsym(handle,"_ZN6Memory10TryWrite32Ejj");
        blocked=(bool(*)(void))dlsym(handle,"_ZN13InputBindings12InputBlockedEv");
        read32=r;
        worldBindings(handle);
        startSystemSe=(void(*)(u32 *))dlsym(handle,"func_80195380");
        constructItem=(void(*)(u32 *))dlsym(handle,"func_80064610");
        atomic_store((_Atomic uintptr_t*)(base+0x7ec3728),(uintptr_t)reservePickup);
        setRatio=(bool(*)(void *,float))dlsym(handle,"SDL_SetAudioStreamFrequencyRatio");
        if(setRatio) atomic_store((_Atomic uintptr_t*)(base+0x7ec3710),(uintptr_t)paceQueue);
        overlay=(const unsigned char*)(base+0x78c04f8);
        stats=(_Atomic u32*)(base+0x7ec36f0);
        atomic_store((_Atomic uintptr_t*)(base+0x7ec3700),(uintptr_t)gameUsage);
        atomic_store((_Atomic uintptr_t*)(base+0x7ec36e8),(uintptr_t)tuneStream);
        atomic_store((_Atomic uintptr_t*)(base+0x7ec36e0),(uintptr_t)sample);
    }
    atomic_store(&command,0);
    atomic_store(&useRequest,0);
    atomic_fetch_add(&epoch,1);
    if(stats) { atomic_store(stats+7,0); atomic_store(stats+11,0); }
    atomic_store(&enabled,on);
    return JNI_TRUE;
}
JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_CourseScreen_copy(JNIEnv *env,jclass c,jintArray out) {
    jint v[COUNT];
    unsigned before=atomic_load(&sequence);
    if ((before&1) || (*env)->GetArrayLength(env,out)!=COUNT) return JNI_FALSE;
    for (int i=0;i<COUNT;i++) v[i]=atomic_load(&values[i]);
    if (before!=atomic_load(&sequence)) return JNI_FALSE;
    (*env)->SetIntArrayRegion(env,out,0,COUNT,v);
    return JNI_TRUE;
}
JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_BootScreen_finished(JNIEnv *env,jclass cls) {
    if(!stats) return JNI_FALSE;
    // ProcEnd still has controller art in flight. Wait for the next scene.
    u32 state=atomic_load(stats+6);
    u32 scene=atomic_load(stats);
    return state==2 || (state==1 && (scene==5 || scene==10 || scene==3 || scene==8));
}
