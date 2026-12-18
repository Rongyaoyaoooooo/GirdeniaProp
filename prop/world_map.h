// Pinned E1 daWmMap_c and dWmConnect_c. Read only on the simulation thread.
// Publish the graph separately from the moving marker (no JNI on this thread).
enum { MAP_PAGE=13, POINTS=192, STRIDE=10, GRAPH=POINTS*STRIDE };
static atomic_uint graph[GRAPH],graphVersion;
static bool (*worldOpen)(void),(*worldReady)(void),(*pauseOpen)(void);
static void (*walkTo)(int),(*cancelWalk)(void);
static u32 (*walkButtons)(bool *);
static bool (*onPoint)(int);
static void worldBindings(void *handle) {
    worldOpen=dlsym(handle,"_ZN9GameMenus15WorldSelectOpenEv");
    worldReady=dlsym(handle,"_ZN9GameMenus18WorldSelectWaitingEv");
    pauseOpen=dlsym(handle,"_ZN9GameMenus13PauseMenuOpenEv");
    walkTo=dlsym(handle,"_ZN11WorldMapNav6WalkToEi");
    walkButtons=dlsym(handle,"_ZN11WorldMapNav7ButtonsERb");
    cancelWalk=dlsym(handle,"_ZN11WorldMapNav6CancelEv");
    onPoint=dlsym(handle,"_ZN11WorldMapNav8PlayerOnEi");
}
JNIEXPORT jboolean JNICALL Java_com_wither_nsmbw_WorldView_readGraph(JNIEnv *env,jclass cls,jint version,jintArray data) {
    jint copy[GRAPH];
    if((*env)->GetArrayLength(env,data)!=GRAPH || (version&1) || version!=atomic_load(&graphVersion)) return JNI_FALSE;
    for(int i=0;i<GRAPH;i++) copy[i]=atomic_load(&graph[i]);
    if(version!=atomic_load(&graphVersion)) return JNI_FALSE;
    (*env)->SetIntArrayRegion(env,data,0,GRAPH,copy);
    return JNI_TRUE;
}
static int mapStage(u32 name) {
    int kind=(name>>8)&255, n=(name&255)-'0';
    if(n<0 || n>9) return -1;
    switch(kind) {
        case '0': return n-1;
        case 'T': return 21+n;
        case 'C': return 23+n;
        case 'G': return 20+n;
        case 'A': return 37+n;
        default: return -1;
    }
}
static u32 mapBase,mapSave;
static int mapWorld,mapTotal;
static void refreshMap(u32 base,u32 save) {
    u32 data[GRAPH]={0};
    int world=0;
    for(int i=0;i<POINTS;i++) {
        u32 p=base+i*84,n=word(p+4),*q=data+i*STRIDE;
        if(!n) continue;
        q[0]=n;
        q[1]=(int)scalar(p+12); q[2]=(int)scalar(p+20);
        for(int j=0;j<6;j++) {
            u32 link=word(p+24+4*j)-base;
            if(link<POINTS*84 && link%84==0) q[3+j]=1+link/84;
        }
        if(n>>24!='W') continue;
        int w=((n>>16)&255)-'0';
        if(w<1 || w>9) continue;
        if(!world) world=w;
        int level=mapStage(n);
        if(save && level>=0) q[9]=word(save+0x6c+(w-1)*0xa8+level*4);
    }
    if(!world) { mapBase=0; return; }
    mapTotal=0;
    if(save) for(int i=0;i<9*42;i++) mapTotal+=__builtin_popcount(word(save+0x6c+i*4)&7);
    mapWorld=world; mapBase=base; mapSave=save;
    for(int i=0;i<GRAPH;i++) if(data[i]!=atomic_load(&graph[i])) {
        atomic_fetch_add(&graphVersion,1);
        for(int j=0;j<GRAPH;j++) atomic_store(&graph[j],data[j]);
        atomic_fetch_add(&graphVersion,1);
        break;
    }
}
// Map touch IDs: 0..8 world, 9 menu, 10 pan, 11 stock, 12 back, 13 world selector, 16+point.
// Keep one shortcut until E1 accepts the action. WPAD detects rising
// edges, so repeating a held mask cannot recover an ignored press.
static unsigned mapShortcut(const int *v,unsigned cmd,bool blockedNow) {
    static unsigned action,owner,life,delay,attempts,generation,graph,lastRaw;
    unsigned serial=atomic_load(&epoch);
    unsigned page=v[19]?v[19]:v[7]?v[7]:v[9]?13:0;
    unsigned raw=v[21], edge=raw && !lastRaw ? raw : 0;
    lastRaw=raw;
    unsigned item=(cmd>>8)==MAP_PAGE ? (cmd&255)-1 : 0;
    bool touch=item>=9 && item<=13;
    if(serial!=generation || graph!=(unsigned)v[6] || owner!=page || cmd) life=0;
    generation=serial;
    graph=v[6];
    if(v[SCREEN]!=MAP_PAGE || v[FADE] || blockedNow || v[8]==1) {
        life=0;
        return 0;
    }
    if(touch || (!cmd && edge && !life)) {
        action=touch?item:edge;
        if((action==12)!=(page!=0) || (!touch && page)) return 0;
        owner=page;
        // View Map can still be closing for 38 ticks after the row
        // returns. Allow one full close plus a fresh WPAD edge.
        life=48;
        delay=touch?0:7;
        attempts=touch?0:1;
    }
    if(!life) return 0;
    --life;
    if(delay) { --delay; return 0; }
    if(raw || v[8] || v[19] || atomic_load(stats+10)) return 0;
    if(!page) {
        u32 seq=word(0x8042a1ac);
        if(guestPane(seq) && word(seq+0x1a8)!=0xffffffffu) return 0;
    } else if(page==13 && worldReady && !worldReady()) return 0;
    if(attempts>=3) { life=0;return 0; }
    ++attempts;
    delay=7;
    // Never repeat Back inside a nested dialog.
    if(page) life=0;
    return action==9?0x10:action==13?0x1000:(action==10 || page==10)?0x800:0x200;
}
static void worldInput(int *v) {
    static int goal=-1,timeout,hold,gap;
    static unsigned button;
    static bool walking;
    unsigned cmd=atomic_exchange(&command,0);
    bool blockedNow=blocked && blocked();
    unsigned out=mapShortcut(v,cmd,blockedNow);
    if(v[FADE] || v[SCREEN]!=MAP_PAGE || v[8] || blockedNow) {
        if(walking && cancelWalk) cancelWalk();
        walking=false; goal=-1; hold=gap=0;
        atomic_store(stats+7,0);
        return;
    }
    if(v[7] || v[9]) {
        if(walking && cancelWalk) cancelWalk();
        walking=false;
        if(v[7]) goal=-1;
    }
    if(atomic_load(stats+10)) {
        if(walking && cancelWalk) cancelWalk();
        walking=false;goal=-1;hold=gap=0;
    } else if(out || (cmd>>8)==MAP_PAGE) {
        int item=(cmd&255)-1;
        if(walking && cancelWalk) cancelWalk();
        walking=false; goal=-1;hold=gap=0;
        if(!out && !v[7] && item>=0 && item<9 && (v[2]&(1<<item))) {
            if(v[9] && item==v[4] && worldReady && worldReady()) out=0x100;
            else {
                if(!v[9]) out=0x1000;
                if(item<8) {goal=item;timeout=360;}
            }
        } else if(!out && !v[7] && !v[9] && item>=16 && item<16+POINTS && walkTo && walkButtons && onPoint &&
                  atomic_load(&graph[(item-16)*STRIDE])>>24=='W') {
            if(onPoint(item-16)) out=0x100;
            else { walkTo(item-16);walking=true; }
        }
    }
    if(goal>=0 && --timeout<=0) goal=-1;
    if(!out && goal>=0 && v[9] && worldReady && worldReady() && !hold && !gap) {
        int cur=v[4];
        if(cur==goal || cur<0 || cur>7) goal=-1;
        else out=(goal-cur+8)%8<=4?4:8;
    }
    if(out) {button=out;hold=3;gap=10;}
    if(hold) {hold--;out=button;}
    else if(gap) gap--;
    else if(walking) out=walkButtons(&walking);
    atomic_store(stats+7,out);
}
static void sampleWorld(int *v,u32 sda,unsigned tick) {
    u32 m=word(0x8042a18c),p=word(0x8042a1a0);
    if(!guestPane(m) || !guestPane(p)) return;
    u32 sub=word(m+0x338c);
    if(sub>3) return;
    u32 base=m+0x5c7f8+sub*0x3f08;
    u32 saves=word(sda-0x5640),slot=saves?(word(saves+0x24)>>8)&255:255;
    u32 save=slot<3?saves+0x6c0+slot*0x980:0;
    if(mapBase!=base || mapSave!=save || !(tick%60)) refreshMap(base,save);
    if(base!=mapBase) return;
    u32 w=menuObject(0x2b1);
    if(!w) return;
    v[SCREEN]=MAP_PAGE;
    v[1]=mapWorld;
    v[2]=1<<(mapWorld-1);
    for(int i=0;i<9;i++) if((word(w+0x2a8+(i&~3))>>(24-8*(i&3)))&255) v[2]|=1<<i;
    v[3]=mapTotal;
    v[9]=worldOpen && worldOpen();
    v[4]=v[9]?(int)word(w+0x27c):mapWorld-1;
    v[5]=portraitIndex(word(0x80354e60));
    v[6]=atomic_load(&graphVersion);
    // Do not let route taps become a confirming press inside stock, pause
    // or an unrelated modal window. Only expose back in known idle states.
    u32 manager=menuObject(0x2c1),state=manager?word(manager+0x84):0;
    u32 seq=word(0x8042a1ac);
    if(guestPane(seq) && writeWord && !v[FADE]) {
        u32 cut=word(seq+0x1a8), step=word(seq+0x158);
        if(cut==47 || cut==49 || cut==50) {
            // E1 menu sequences. Omit the two-frame hold and overlap
            // the guide's exit with the window opening. Keep the native
            // command dispatch and cleanup, including the close wait.
            u32 flags=word(seq+0x164)>>16;
            if(word(seq+0x15c)==step) {
                if(step==1 && flags==0x101 && writeWord(seq+0x158,2))
                    writeWord(seq+0x15c,2);
                if(step==5 && flags==1) writeWord(seq+0x158,6);
            }
            if(step<6 || (step==6 && flags==0x101)) v[19]=cut==47?9:cut==49?11:13;
        } else if(cut==30 && manager && step<=3) {
            // Pan arrows animate in before the view can be closed.
            if(step<3 || word(manager+0x2f4)==0x803518f8 || word(manager+0x330)==0x803519f8 ||
               word(manager+0x36c)==0x80351af8 || word(manager+0x3a8)==0x80351bf8 ||
               (word(seq+0x164)>>16)==0x101) v[19]=10;
        }
    }
    v[8]=overlayField(0)!=0;
    if(state==0x809a24a0) {
        v[7]=9;
        if(!pauseOpen || !pauseOpen()) v[8]=1;
    }
    else if(state==0x809a2520) {
        u32 stock=menuObject(0x2b7);
        // Follow the map manager as soon as stock starts opening. Keep
        // the same strip during item selection and gate input separately.
        u32 phase=stock ? word(stock+0x220) : 0;
        if(phase!=0x80995948) v[7]=11; // closing already shows the map row
        if(!v[8] && phase!=0x809958c8)
            v[8]=phase==0x80995948 ? 3 : phase==0x80995848 ? 2 : 1;
    } else if(state==0x809a2460) {
        if(word(manager+0x2f4)==0x80351938 || word(manager+0x330)==0x80351a38 ||
           word(manager+0x36c)==0x80351b38 || word(manager+0x3a8)==0x80351c38) v[7]=10;
    } else if(state!=0x809a28e0) v[8]=1;
    // Mirror the physical WPAD shortcuts for immediate lower-panel feedback.
    // Input stays with E1. The map reuses the stage delivery/position fields.
    if((!v[8] || v[8]==3) && !v[FADE]) {
        unsigned raw=atomic_load(stats+17);
        if(v[7] || v[9]) v[21]=(raw&(v[7]==10?0x800:0x200)) ? 12 : 0;
        else v[21]=raw&0x10 ? 9 : raw&0x1000 ? 13 : raw&0x800 ? 10 : raw&0x200 ? 11 : 0;
    }
    v[10]=(int)scalar(p+0xac); v[11]=(int)scalar(p+0xb4);
}
