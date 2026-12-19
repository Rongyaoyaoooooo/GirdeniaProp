package com.wither.nsmbw;

import android.app.Activity;
import android.app.Presentation;
import android.content.Context;
import android.graphics.*;
import android.hardware.display.DisplayManager;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.*;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.Map;
import java.util.HashMap;
import java.util.Arrays;
import java.util.Locale;

final class CourseScreen implements Runnable {
    private static native boolean connect(boolean on);
    private static native boolean copy(int[] out);
    private static native int events();
    private static native void useReserve();
    private static native void setupVisible(boolean shown);
    private static native boolean choose(int screen,int item);
    private android.os.ParcelFileDescriptor source;
    private final byte[] count=new byte[8];
    private final DisplayManager.DisplayListener displays=new DisplayManager.DisplayListener() {
        public void onDisplayAdded(int id) { run(); }
        public void onDisplayRemoved(int id) {
            if(window!=null && window.getDisplay().getDisplayId()==id) hide();
        }
        public void onDisplayChanged(int id) { run(); }
    };
    private void listen() {
        host.getSystemService(DisplayManager.class).registerDisplayListener(displays,ui);
        int fd=events();
        if(fd<0) throw new IllegalStateException("No frame descriptor");
        source=android.os.ParcelFileDescriptor.adoptFd(fd);
        android.os.MessageQueue queue=Looper.myQueue();
        queue.addOnFileDescriptorEventListener(source.getFileDescriptor(),1,(file,flags)->{
            if(current!=this || (flags&1)==0) return 0;
            try {
                android.system.Os.read(file,count,0,count.length);
            } catch(android.system.ErrnoException | java.io.InterruptedIOException ex) {
                Log.w("CourseScreen","Frame wakeup",ex);
            }
            run();
            return 1;
        });
    }
    private static CourseScreen current;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Activity host;
    private static volatile Art art;
    private static boolean loading;
    private static volatile FileView files;
    static volatile WorldView world;
    private static volatile TitleView landscape;
    private static long revealTime;
    static void reveal() { revealTime=android.os.SystemClock.uptimeMillis()+240; }
    private static int startHeld;
    static boolean lowerControl(float x,float y) {
        if(current==null || current.panel==null) return false;
        int[] v=current.data;
        if(v[12]==1 || v[12]==2) { current.panel.press(); return true; }
        if(v[17]!=0) return true;
        if(v[0]!=0) return false;
        if(v[12]==4 || (v[12]>=6 && v[12]<=12)) return true;
        if(v[12]!=13 || v[7]!=0 || v[8]!=0 || v[9]!=0 || world==null) return false;
        // E1 TapAt's four shortcut bands on the DDS 5:3 display. Leave
        // map nodes, overlay menus and world selection to the native handler.
        float left=x*760, right=(1-x)*760, height=(.5f-y)*456;
        return (right>=25 && right<=150 && height>=160 && height<=202)
            || (right>=25 && right<=250 && height>=122 && height<=164)
            || (height>=-200 && height<=-152 &&
                ((left>=25 && left<=210) || (right>=25 && right<=160)));
    }
    static boolean startKey(KeyEvent event) {
        int key=event.getKeyCode();
        if(key==KeyEvent.KEYCODE_BUTTON_SELECT && current!=null && current.data[0]!=0) {
            if(current.data[22]!=0 && event.getAction()==KeyEvent.ACTION_DOWN && event.getRepeatCount()==0) useReserve();
            return true;
        }
        if(key==KeyEvent.KEYCODE_F10) return true;
        if(key!=KeyEvent.KEYCODE_BUTTON_START && key!=KeyEvent.KEYCODE_ENTER &&
           key!=KeyEvent.KEYCODE_BUTTON_A && key!=KeyEvent.KEYCODE_BUTTON_B &&
           key!=KeyEvent.KEYCODE_NUMPAD_ENTER) return false;
        if(event.getAction()==KeyEvent.ACTION_UP) {
            if(startHeld!=key) return false;
            startHeld=0;
            return true;
        }
        if(startHeld==key && event.getRepeatCount()>0) return true;
        if(current==null || current.panel==null || !current.panel.ready()) return false;
        startHeld=key;
        if(event.getRepeatCount()==0) current.panel.press();
        return true;
    }
    private Presentation window;
    private Panel panel;
    private final int[] data = new int[23];
    private int course;
    private CourseRoute route;
    private void track() {
        int id=data[0];
        if (course!=id) {
            course=id;
            route=null;
            File file=new File(AppFiles.gameDir(host,false),
                    String.format(Locale.ROOT,"files/Stage/%02d-%02d.arc",id/100,id%100));
            new Thread(() -> {
                try {
                    CourseRoute loaded=new CourseRoute(file);
                    ui.post(() -> { if (current==this && course==id) { route=loaded; run(); } });
                } catch (IOException | RuntimeException ex) {
                    Log.w("CourseScreen","Using zone position",ex);
                }
            },"CoursePath").start();
        }
        if (route!=null && data[9]>0)
            data[8]=route.position(data[9],data[10],data[11],data[8]);
    }
    private CourseScreen(Activity activity) { host = activity; }

    static void start(Activity activity) {
        stop();
        try {
            System.loadLibrary("course");
            if (!connect(true)) {
                Log.w("CourseScreen","Stage reader unavailable");
                return;
            }
            if (!loading && art==null) {
                loading=true;
                File root=AppFiles.gameDir(activity,false);
                new Thread(() -> {
                    try { files=new FileView(root); }
                    catch (IOException | RuntimeException e) { Log.w("CourseScreen","File menu unavailable",e); }
                    try { landscape=new TitleView(root,files); }
                    catch (IOException | RuntimeException e) { Log.w("CourseScreen","Landscape unavailable",e); }
                    try { world=new WorldView(root,files); }
                    catch(IOException | RuntimeException e) { Log.w("CourseScreen","World unavailable",e); }
                    try { art=new Art(root); }
                    catch (IOException | RuntimeException e) { Log.w("CourseScreen","HUD unavailable",e); }
                    finally { new Handler(Looper.getMainLooper()).post(() -> { loading=false; if(current!=null) { current.run(); if(current.panel!=null) current.panel.submit(); } }); }
                },"CourseArt").start();
            }
            current = new CourseScreen(activity);
            current.listen();
            current.run();
        } catch (LinkageError e) {
            Log.w("CourseScreen","Single display fallback",e);
        }
    }
    static void stop() {
        if (current == null) return;
        current.host.getSystemService(DisplayManager.class).unregisterDisplayListener(current.displays);
        if(current.source!=null) {
            Looper.myQueue().removeOnFileDescriptorEventListener(current.source.getFileDescriptor());
            try { current.source.close(); } catch(IOException ignored) {}
        }
        current.ui.removeCallbacks(current);
        startHeld=0;
        current.hide();
        connect(false);
        current = null;
    }
    private void hide() {
        if(panel!=null) {
            if(panel.fx!=null) panel.fx.release();
            panel.release();
        }
        if (window != null) window.dismiss();
        window = null;
        panel = null;
    }
    private void show() {
        DisplayManager dm = host.getSystemService(DisplayManager.class);
        for (Display d : dm.getDisplays()) {
            if (!d.isValid() || d.getDisplayId()==host.getWindowManager().getDefaultDisplay().getDisplayId()) continue;
            Point size = new Point();
            d.getRealSize(size);
            if (Math.max(size.x,size.y)!=960 || Math.min(size.x,size.y)!=720) continue;
            try {
                window = new Presentation(host,d);
                Window w = window.getWindow();
                w.addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE |
                    WindowManager.LayoutParams.FLAG_FULLSCREEN |
                    WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN |
                    View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
                panel = new Panel(window.getContext());
                window.setContentView(panel);
                window.show();
                panel.fx=new HudEffects(host,window,panel::submit);
                Log.i("CourseScreen","Display "+d.getDisplayId()+" stage "+data[0]);
            } catch (WindowManager.InvalidDisplayException | WindowManager.BadTokenException e) {
                hide();
            }
            return;
        }
    }
    public void run() {
        if (current!=this || host.isFinishing()) return;
        if (window!=null && !window.isShowing()) hide();
        if (window==null) show();
        if(panel==null) return;
        if(!copy(data)) {
            // Concurrent publication: retry this frame, even if the next
            // scene is static and emits no more notifications.
            ui.post(this);
            return;
        }
        {
            if(data[0]!=0) track();
            if(data[12]==4 || data[12]>=6 || !Arrays.equals(data,panel.v) || panel.lastArt!=art || panel.lastScene!=landscape) {
                panel.accept(data);
                panel.effects();
                panel.lastArt=art;
                panel.lastScene=landscape;
                panel.submit();
            }
        }

    }

    // Build immutable GPU resources on the lower display thread, once per context.
    static boolean uploadTextures() {
        if(art==null || landscape==null || files==null) return false;
        DdsRenderer.texture(0,landscape.sky);
        DdsRenderer.texture(7,files.castlePanel());
        DdsRenderer.texture(1,landscape.field);
        DdsRenderer.texture(2,landscape.replay);
        DdsRenderer.texture(3,landscape.prompt);
        Bitmap menu=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
        files.draw(new Canvas(menu),-1,0,landscape);
        DdsRenderer.texture(4,menu);
        for(int scene=7;scene<=12;scene++) {
            menu.eraseColor(Color.TRANSPARENT);
            files.setup(new Canvas(menu),scene,-1,0,landscape);
            DdsRenderer.texture(15+scene-7,menu);
        }
        if(world!=null) {
            Bitmap strip=Bitmap.createBitmap(960,132,Bitmap.Config.ARGB_8888);
            Canvas c=new Canvas(strip);
            c.translate(0,-588);
            for(int page=13;page<=17;page++) {
                strip.eraseColor(Color.TRANSPARENT);
                world.controls(c,page);
                DdsRenderer.texture(32+page-13,strip);
            }
        }
        for(int i=0;i<4;i++) DdsRenderer.texture(22+i,art.heads[i]);
        DdsRenderer.texture(5,landscape.corner);
        DdsRenderer.texture(6,Panel.surface());
        for(int i=0;i<6;i++) DdsRenderer.texture(26+i,art.reserve[i]);
        Bitmap[] icons={art.coin,art.star,art.empty,art.clock,art.flag};
        for(int i=0;i<icons.length;i++) DdsRenderer.texture(8+i,icons[i]);
        for(int i=0;i<2;i++) {
            Bitmap bar=Bitmap.createBitmap(64,18,Bitmap.Config.ARGB_8888);
            Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setColor(i==0?0xff91db2c:0xffdbff78);
            new Canvas(bar).drawRoundRect(0,0,64,18,2,9,paint);
            DdsRenderer.texture(13+i,bar);
        }
        String chars="0123456789×-+WORLDPAUSE";
        for(int i=0;i<chars.length();i++) DdsRenderer.glyph(i,art.letters.get(chars.charAt(i)));
        return true;
    }
    private static void houseIcon(Canvas c,Bitmap b,int x,int y,int h,Paint p) {
        float w=(float)h*b.getWidth()/b.getHeight();
        c.drawBitmap(b,null,new RectF(x-w/2,y-h/2,x+w/2,y+h/2),p);
    }
    static void drawHouse(Canvas c,int[] v) {
        int kind=art.houseKind(v[9]);
        int tint=kind==0?0xff299e53:kind==1?0xffdb4344:0xffe69815;
        Paint p=new Paint(Paint.FILTER_BITMAP_FLAG|Paint.ANTI_ALIAS_FLAG);
        c.drawBitmap(landscape.sky,0,0,p);
        Panel.frame(c,184,60,592,114,57,0xbb102e50);
        houseIcon(c,files.name(32),480,117,92,p);
        Panel.frame(c,146,222,668,300,42,0x55305580);
        Panel.frame(c,146,212,668,300,42,0xffffffff);
        Panel.frame(c,154,220,652,284,35,tint);
        houseIcon(c,files.name(33+kind),480,287,88,p);
        if(kind==0) {
            houseIcon(c,art.device,363,410,130,p);
            Panel.drawLabel(c,"1UP",573,410,103,1,new RectF(),p);
        } else if(kind==1) {
            for(int i=0;i<3;i++) {
                int x=320+160*i;
                Panel.frame(c,x-62,345,124,130,20,0xfffeefcc);
                houseIcon(c,art.reserve[i],x,410,96,p);
            }
        } else houseIcon(c,art.powerStar,480,410,125,p);
        boolean hint=kind!=1 || v[8]==0;
        Panel.frame(c,hint?207:353,564,hint?546:254,102,51,0xcf102e50);
        int x=hint?273:419;
        houseIcon(c,art.heads[v[6]&3],x,615,76,p);
        Panel.drawLabel(c,"×"+v[2],x+105,615,62,0,new RectF(),p);
        if(hint) {
            Panel.frame(c,453,583,3,64,1,0x77ffffff);
            houseIcon(c,files.name(kind==2?38:v[8]==0?36:37),599,615,78,p);
        }
    }

    private static final class Panel extends SurfaceView implements SurfaceHolder.Callback {
        final int[] v=new int[23];
        final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        final RectF dst=new RectF();
        Art lastArt;
        TitleView lastScene;
        Bitmap surface;
        HudEffects fx;
        Bitmap oneUp;
        void effects() {
            if(fx==null || art==null) return;
            if(oneUp==null) {
                oneUp=Bitmap.createBitmap(198,88,Bitmap.Config.ARGB_8888);
                drawLabel(new Canvas(oneUp),"1UP",99,44,85,1,dst,p);
            }
            fx.sample(v,art.star,oneUp,art.reserve);
        }
        int visibleReserve() { return fx!=null && fx.drawsItem() ? 0 : v[13]; }
        int visibleCoins() { return v[7]&~(fx==null?0:fx.hidden()); }
        int touchScene, down, target=-1, tapped=-1;
        final RectF highlightBox=new RectF();
        int menuPage,previousPage,previousCursor;
        long changedAt;
        float startAlpha,exitAlpha;
        float progress(long now) {
            float duration=previousPage>=13 && menuPage>=13 ? 160f : 260f;
            float t=Math.min(1f,(now-changedAt)/duration);
            return t*t*(3-2*t);
        }
        void accept(int[] next) {
            int screen=next[12];
            int page=next[0]!=0 ? 0 : screen==13 ? WorldView.controlsPage(next) :
                screen==6 ? 4 : screen==2 ? 1 : screen==1 || screen==4 || screen>=7 && screen<=12 ? screen : 0;
            if(page!=menuPage) {
                long now=android.os.SystemClock.uptimeMillis();
                // Resume from the submitted frame if the user reverses a transition.
                float old=state[22]*.001f, active=state[24]*.001f;
                startAlpha=page==previousPage ? old : 0;
                if(menuPage!=0 && (page==previousPage || active>=old)) {
                    previousPage=menuPage;
                    previousCursor=lastPage==v[12] && now-lastFileTap<140 ? tapped : v[13];
                    exitAlpha=active;
                } else exitAlpha=page==previousPage ? 0 : old;
                menuPage=page;
                changedAt=now;
            }
            boolean changed=v[12]!=next[12] || v[0]!=next[0] || next[17]!=0 ||
                (v[12]==13 && (v[6]!=next[6] || v[7]!=next[7] || v[8]!=next[8] || v[9]!=next[9])) ||
                (v[0]!=0 && (v[22]!=next[22] || v[1]!=next[1] || v[13]!=next[13] || v[9]!=next[9]));
            if(changed) {
                cancelPress(false);
                lastPage=-1;
            }
            if(screen==13 && next[21]!=0 && v[21]==0 && v[12]==13 &&
               next[19]==0 && target<0 && fx!=null && world!=null) {
                world.pressBounds(next[21],highlightBox);
                fx.press(highlightBox,19);
                fx.releasePress(true);
            }
            System.arraycopy(next,0,v,0,v.length);
        }
        void cancelPress(boolean confirm) {
            target=-1;
            down=0;
            if(fx!=null) fx.releasePress(confirm);
        }
        void highlight() {
            if(fx==null || target<0) return;
            float radius=30;
            if(v[0]!=0) highlightBox.set(625,335,936,531);
            else if(v[12]==14) {
                FileView.castleBounds(target,highlightBox);
            }
            else if(v[12]==13 && world!=null) {
                world.pressBounds(target,highlightBox);
                radius=target<9 || target>=16?80:19;
            } else if(files!=null) {
                int[] bounds=new int[20];
                bounds[12]=v[12];
                files.bounds(bounds,target);
                highlightBox.set(bounds[16]-bounds[18],bounds[17]-bounds[19],
                    bounds[16]+bounds[18],bounds[17]+bounds[19]);
            } else return;
            fx.press(highlightBox,radius);
        }
        long lastFileTap;
        int lastPage=-1;
        int cursor;
        int hit(MotionEvent e) {
            if(v[17]!=0 || v[12]==3 && v[0]==0) return -1;
            if(v[0]!=0) {
                float x=e.getX()*960/getWidth(), y=e.getY()*720/getHeight();
                return v[22]!=0 && x>=625 && x<=936 && y>=330 && y<=540 ? 40 : -1;
            }
            if(v[12]==14) {
                float x=e.getX()*960/getWidth(), y=e.getY()*720/getHeight();
                return FileView.castleHit(x,y);
            }
            if(v[12]==15 || v[12]==16) return -1;
            if(menuPage!=0 && state[24]==0) return -1;
            if(v[12]==13) return world==null?-1:world.hit(v,e.getX()*960/getWidth(),e.getY()*720/getHeight());
            return files!=null ? files.hit(v[12],e.getX()*960/getWidth(),e.getY()*720/getHeight()) : -1;
        }
        long pressed,firstScene;
        DdsRenderer renderer;
        final int[] state=new int[30], oldBounds=new int[20];
        final Runnable redraw=this::submit;
        boolean available, fallback;
        Panel(Context ctx) {
            super(ctx);
            getHolder().setFormat(PixelFormat.RGBA_8888);
            getHolder().addCallback(this);
        }
        public void surfaceCreated(SurfaceHolder holder) {
            available=true;
            fallback=false;
            renderer=new DdsRenderer(holder.getSurface(),failed->post(()->{
                if(available && renderer==failed) {
                    fallback=true; submit();
                }
            }));
            submit();
        }
        public void surfaceChanged(SurfaceHolder holder,int fmt,int w,int h) { submit(); }
        public void surfaceDestroyed(SurfaceHolder holder) { release(); }
        void release() {
            available=false;
            setupVisible(false);
            removeCallbacks(redraw);
            if(renderer!=null) renderer.release();
            renderer=null;
        }
        void submit() {
            if(!available) return;
            setupVisible(files!=null && landscape!=null && art!=null);
            removeCallbacks(redraw);
            long now=android.os.SystemClock.uptimeMillis();
            float t=progress(now);
            state[21]=previousPage;
            // The map changes both labels in one tick. Clear the old text
            // before bringing up the next strip in the same space.
            boolean strip=previousPage>=13 && menuPage>=13 && exitAlpha>0;
            float out=strip?Math.max(0,1-2*t):1-t;
            float in=strip?Math.max(0,2*t-1):t;
            state[22]=Math.round(1000*exitAlpha*out);
            state[23]=menuPage;
            state[24]=Math.round(1000*(startAlpha+(1-startAlpha)*in));
            if(t<1 || menuPage==1) postOnAnimation(redraw);
            if(fallback || (!loading && (art==null || files==null || landscape==null))) {
                if(!fallback) {
                    renderer.release(); renderer=null; fallback=true;
                }
                if(!getHolder().getSurface().isValid()) return;
                Canvas c=getHolder().lockHardwareCanvas();
                if(c!=null) try { backup(c); if(v[17]!=0) shade(c); } finally { getHolder().unlockCanvasAndPost(c); }
                return;
            }
            System.arraycopy(v,0,state,0,17);
            if(menuPage==1) state[10]=TitleView.phase(now);
            state[20]=v[17];
            state[29]=v[18];
            state[18]=state[19]=0;
            if(v[12]!=0 && firstScene==0) firstScene=revealTime!=0?revealTime:now+280;
            if(v[12]==6) state[12]=4;
            if(state[12]>=4) cursor=v[13];
            long fade=now-firstScene;
            state[13]=(int)Math.max(0,255-Math.max(0,fade)*255/180);
            state[14]=5+(int)Math.round(4*Math.sin(now*.005));
            if(menuPage==1 || (previousPage==1 && state[22]>0 && menuPage==0))
                state[14]=(int)Math.round(1000*Math.sin(now*.005));
            if(v[0]!=0) { state[7]=visibleCoins(); state[16]=visibleReserve(); state[17]=v[14]; }
            state[15]=down!=0 || now-pressed<160 || (menuPage==1 && v[13]!=0) ? 1:0;
            if(state[12]>=4 && state[12]<=12 && files!=null) {
                int h=target>=0 && touchScene==v[12]?target:(lastPage==v[12] && now-lastFileTap<140?tapped:-1);
                files.bounds(state,h>=0?h:cursor);
            }
            if(state[22]>0 && previousPage>=4 && previousPage<=12 && files!=null) {
                oldBounds[12]=previousPage;
                files.bounds(oldBounds,previousCursor);
                System.arraycopy(oldBounds,16,state,25,4);
            }
            renderer.submit(state);
        }
        boolean ready() {
            return v[0]==0 && (v[12]==1 || v[12]==2);
        }
        void press() {
            long now=android.os.SystemClock.uptimeMillis();
            if(now-pressed<90 || !choose(v[12],7)) return;
            pressed=now;
            submit();
        }
        @Override public boolean onTouchEvent(MotionEvent e) {
            switch(e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    down=ready()?v[12]:0;
                    touchScene=v[12];
                    target=hit(e);
                    if(target>=0) {
                        highlight();
                        // Map shortcuts are momentary buttons. Keep choice,
                        // route, and reserve actions cancellable until up.
                        if(v[12]==13 && target>=9 && target<=13) {
                            cancelPress(choose(13,target));
                        }
                        submit();
                    }
                    else if(down!=0) press();
                    break;
                case MotionEvent.ACTION_POINTER_DOWN:
                    cancelPress(false);
                    submit();
                    break;
                case MotionEvent.ACTION_MOVE:
                    if(target>=0 && hit(e)!=target) {
                        cancelPress(false);
                        submit();
                    }
                    break;
                case MotionEvent.ACTION_UP:
                    long now=android.os.SystemClock.uptimeMillis();
                    boolean valid=target>=0 && touchScene==v[12] && hit(e)==target;
                    if(valid && v[0]!=0) {
                        useReserve();
                        cancelPress(true);
                    } else if(valid && now-lastFileTap>150 && choose(touchScene,target)) {
                        lastFileTap=now;
                        lastPage=touchScene;
                        tapped=target;
                        cancelPress(true);
                    } else cancelPress(false);
                    submit();
                    break;
                case MotionEvent.ACTION_CANCEL: cancelPress(false); submit(); break;
            }
            return true;
        }

        void image(Canvas c, Bitmap b,float x,float y,float width) {
            float h=width*b.getHeight()/b.getWidth();
            dst.set(x-width/2,y-h/2,x+width/2,y+h/2);
            c.drawBitmap(b,null,dst,p);
        }

        void label(Canvas c,String s,float x,float y,float size,int style) {
            drawLabel(c,s,x,y,size,style,dst,p);
        }
        static void drawLabel(Canvas c,String s,float x,float y,float size,int style,RectF dst,Paint p) {
            float scale=size/art.font.ch;
            float total=0;
            for(int i=0;i<s.length();i++) total+=art.letters.get(s.charAt(i)).step;
            float left=x-total*scale/2;
            for(int i=0;i<s.length();i++) {
                Letter letter=art.letters.get(s.charAt(i));
                Bitmap glyph=letter.variants[style];
                float at=left+letter.offset*scale;
                dst.set(at,y-size/2,at+glyph.getWidth()*scale,y+size/2);
                c.drawBitmap(glyph,null,dst,p);
                left+=letter.step*scale;
            }
        }

        static void frame(Canvas c,float x,float y,float width,float height,float radius,int color) {
            Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
            p.setColor(color);
            c.drawRoundRect(x,y,x+width,y+height,radius,radius,p);
            p.setColor(Color.WHITE);
        }

        private void buttons(Canvas c,int page,int alpha,int selection,long now) {
            if(page==0 || alpha==0) return;
            c.saveLayerAlpha(null,alpha*255/1000);
            c.translate(0,(1-alpha*.001f)*(page>=13?32:56));
            if(page>=13) { if(world!=null) world.controls(c,page); }
            else if(page==1) landscape.prompt(c,menuPage==1 && v[13]!=0 ? 0 : now-pressed,now,v[12]==2);
            else if(page==4) files.draw(c,selection,now,landscape);
            else files.setup(c,page,selection,now,landscape);
            c.restore();
        }
        private void shade(Canvas c) {
            int radius=v[17]>>>9;
            c.save();
            if((v[17]&0x1000000)!=0) {
                float edge=(radius&2047)*.0012f-.1f;
                Path drip=new Path();
                drip.moveTo(0,0);
                for(int i=0;i<=480;i++) drip.lineTo(i*getWidth()/480f,
                    (edge+.1f*(float)Math.sin(i*Math.PI/24))*getHeight());
                drip.lineTo(getWidth(),0);
                c.clipPath(drip);
            } else if(radius>0) {
                Path hole=new Path();
                int center=v[18]-1;
                float x=center<0?.5f:(center&65535)/960f;
                float y=center<0?.5f:(center>>>16)/720f;
                hole.addCircle(x*getWidth(),y*getHeight(),radius*getHeight()/720f,Path.Direction.CW);
                c.clipOutPath(hole);
            }
            c.drawColor((v[17]&255)<<24);
            c.restore();
        }
        private void backup(Canvas c) {
            long now=android.os.SystemClock.uptimeMillis();
            if(v[12]==0 && v[0]==0) { c.drawColor(0xffe60010); return; }
            if(firstScene==0) firstScene=revealTime!=0?revealTime:now+280;
            if(v[0]==0 || art==null) {
                c.save();
                c.scale(getWidth()/960f,getHeight()/720f);
                if(v[12]>=4) cursor=v[13];
                if(v[12]==13 && world!=null) world.backup(c,v);
                else if(landscape!=null && menuPage==1) landscape.background(c,now);
                else if(landscape!=null) c.drawBitmap(landscape.sky,0,0,p);
                else TitleView.fallback(c,v[12]);
                if(landscape!=null && files!=null) {
                    if(v[12]==16 && art!=null) drawHouse(c,v);
                    if(v[12]==14) c.drawBitmap(files.castlePanel(),0,0,p);
                    if(v[12]==15) c.drawBitmap(files.name(31),480-files.name(31).getWidth()/2,312,p);
                    int highlight=target>=0 && touchScene==v[12]?target:(lastPage==v[12] && now-lastFileTap<140?tapped:cursor);
                    buttons(c,previousPage,state[22],previousCursor,now);
                    buttons(c,menuPage,state[24],highlight,now);
                }
                c.restore();
                long fade=now-firstScene;
                if(fade<180) c.drawColor((int)(255-Math.max(0,fade)*255/180)<<24 | 0xe60010);
                if(fade<180) postOnAnimation(redraw);
                return;
            }
            if(surface==null) surface=surface();
            c.save();
            c.scale(getWidth()/960f,getHeight()/720f);
            c.drawBitmap(surface,0,0,p);

            // Keep the title, clock and pause indicator on one fixed baseline.
            label(c,"WORLD",147,66,59,0);
            label(c,v[0]/100+"-"+v[0]%100,359,65,73,1);
            image(c,art.clock,726,67,62);
            label(c,String.valueOf(v[5]),841,67,63,0);
            if(v[1]!=0) label(c,"PAUSE",563,66,46,2);

            // Region position. The marker has room at both limits.
            image(c,art.flag,844,208,73);
            if(v[8]>=0) {
                float x=92+768*v[8]/1000f;
                frame(c,81,256,x-70,18,9,0xff91db2c);
                frame(c,85,258,x-78,5,2,0xffdbff78);
                image(c,art.heads[v[14]],x,241,90);
            }
            for(int i=0;i<3;i++) {
                int x=340+(i-1)*180, mask=1<<i;
                image(c,((v[6]|visibleCoins())&mask)!=0?art.star:art.empty,x,433,128);
                if((visibleCoins()&mask)!=0) label(c,"+",x+48,475,44,1);
            }

            if(visibleReserve()>=1 && v[13]<=6) image(c,art.reserve[v[13]-1],775,417,126);
            image(c,art.heads[v[14]],76,638,73);
            label(c,"×",137,640,45,0);
            label(c,String.valueOf(v[2]),201,638,66,0);
            image(c,art.coin,338,638,68);
            label(c,String.format(Locale.ROOT,"%02d",v[3]),427,638,66,2);
            label(c,String.format(Locale.ROOT,"%09d",v[4]),728,638,61,0);
            c.restore();
        }

        // Cache the static surfaces. Only the frame and separators use
        // Canvas geometry. All symbols and lettering come from the game.
        static void plate(Canvas c,Paint p,int x,int y,int w,int h) {
            frame(c,x,y+6,w,h,33,0x55124878);
            frame(c,x,y,w,h,33,0xffffffff);
            p.setShader(TitleView.gloss(y,y+h,0xfff9fdff,0xffe1f0fe,0xffb6d4ef));
            c.drawRoundRect(x+6,y+6,x+w-6,y+h-6,28,28,p);
            p.setShader(null);
        }
        static Bitmap surface() {
            Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
            Bitmap bitmap=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
            Canvas c=new Canvas(bitmap);
            if(landscape!=null) c.drawBitmap(landscape.sky,0,0,p);
            else c.drawColor(0xff79c7ee);
            // Separate readouts from the interactive reserve slot.
            frame(c,24,25,434,96,48,0xcc123962);
            frame(c,666,25,270,96,48,0xcc123962);

            plate(c,p,24,151,912,158);
            frame(c,66,239,828,51,25,0xffc6d6e5);
            frame(c,71,244,818,41,21,0xff112b4b);
            frame(c,74,251,812,31,15,0xff325780);
            p.setColor(0xffcde7ff);
            for(int i=0;i<=16;i++) c.drawCircle(92+i*48,265,5,p);
            frame(c,869,184,8,83,4,0xff233953);
            plate(c,p,24,335,585,196);
            for(int x=160;x<=520;x+=180) {
                frame(c,x-76,358,152,152,76,0xffffffff);
                frame(c,x-76,355,152,152,76,0xff91afc9);
                frame(c,x-71,361,142,141,71,0xffccdfef);
            }
            plate(c,p,625,335,311,196);
            frame(c,650,351,251,161,28,0xffffcc47);
            frame(c,655,356,241,151,24,0xffffe693);
            frame(c,684,483,182,41,20,0xff193655);
            p.setFilterBitmap(true);
            drawLabel(c,"SELECT",775,504,34,0,new RectF(),p);
            frame(c,24,580,912,116,50,0xd9123962);
            for(int x:new int[]{272,500}) frame(c,x,604,3,68,1,0x70c5eeff);
            return bitmap;
        }
    }

    static final class Letter {
        final int offset,step;
        final Bitmap[] variants=new Bitmap[3];
        Letter(WiiLayout.Font font, char ch,Map<Integer,WiiLayout.Image> pages) {
            int id=font.index(ch), metric=font.metric(id);
            offset=font.b.get(metric);
            int w=font.b.get(metric+1)&255;
            step=font.b.get(metric+2)&255;
            int page=id/(font.cols*font.rows);
            WiiLayout.Image sheet=pages.computeIfAbsent(page,font::page);
            int x=1+id%font.cols*(font.cw+1);
            int y=1+id/font.cols%font.rows*(font.ch+1);
            int[] pixels=new int[w*font.ch];
            for(int row=0;row<font.ch;row++)
                System.arraycopy(sheet.pixels,(y+row)*sheet.w+x,pixels,row*w,w);
            variants[0]=Bitmap.createBitmap(pixels,w,font.ch,Bitmap.Config.ARGB_8888);
            // BRLYT vertex colours of T_worldNum_00 and T_coin_00.
            for(int style=1;style<=2;style++) {
                for(int row=0;row<font.ch;row++) {
                    float t=row/(float)(font.ch-1);
                    int r=style==1?(int)(255-235*t):(int)(246+9*t);
                    int g=style==1?(int)(255-35*t):(int)(255-132*t);
                    for(int i=0;i<w;i++) {
                        int q=sheet.pixels[(y+row)*sheet.w+x+i], intensity=q&255;
                        pixels[row*w+i]=(q&0xff000000)|(r*intensity/255<<16)|(g*intensity/255<<8);
                    }
                }
                variants[style]=Bitmap.createBitmap(pixels,w,font.ch,Bitmap.Config.ARGB_8888);
            }
        }
    }

    private static final class Art {
        final Bitmap[] reserve=new Bitmap[6];
        final Bitmap[] heads;
        final Bitmap coin,star,empty,clock,flag;
        final WiiLayout.Font font;
        final Map<Character,Letter> letters=new HashMap<>();
        static Bitmap texture(Map<String,ByteBuffer> files,String key) {
            WiiLayout.Image img=WiiLayout.tpl(files.get(key+".tpl"));
            return Bitmap.createBitmap(img.pixels,img.w,img.h,Bitmap.Config.ARGB_8888);
        }
        final File stages;
        final Bitmap powerStar,device;
        private int lastRoom,kind;
        synchronized int houseKind(int room) {
            if(lastRoom==room) return kind;
            lastRoom=room;
            int world=room>>8, stage=room&255;
            kind=stage==26?0:stage==28 || (stage==29 && (world==4 || world==7))?2:1;
            // The same map node number can lead to different games. Inspect
            // course2 sprite records once per room, outside the emulation loop.
            try {
                String name=String.format(java.util.Locale.ROOT,"%02d-%02d.arc",world,stage);
                ByteBuffer b=WiiLayout.archive(new File(stages,name)).get("course2.bin");
                if(b==null) return kind=2;
                int at=b.getInt(56),size=b.getInt(60);
                if(at>=0 && size>=4 && at<=b.limit()-size)
                    for(int i=0;i<=size-16;i+=16) {
                        int sprite=b.getShort(at+i)&65535;
                        if(sprite==202) return kind=0;
                        if(sprite==430) return kind=1;
                    }
            } catch(IOException | RuntimeException ignored) {}
            return kind;
        }
        Art(File root) throws IOException {
            stages=new File(root,"files/Stage");
            File layout=new File(root,"files/Layout");
            Map<String,ByteBuffer> hud=WiiLayout.archive(new File(layout,"gameScene/gameScene.arc"));
            Map<String,ByteBuffer> items=WiiLayout.archive(new File(layout,"stockItem/stockItem.arc"));
            powerStar=texture(items,"im_star_02");
            device=texture(WiiLayout.archive(new File(layout,"miniGameCannon/miniGameCannon.arc")),"Im_remoconNormal_02");
            String[] names={"kinoko","fireFlower","propeller","penguin","mameKinoko","iceFlower"};
            for(int i=0;i<names.length;i++) reserve[i]=TitleView.read(items,names[i]);
            heads=files!=null?files.faces:FileView.loadFaces(hud);
            coin=texture(hud,"im_coin_01");
            star=texture(hud,"im_collectionCoin_01");
            empty=texture(hud,"im_collectionOff_00");
            clock=texture(hud,"im_timer_00");
            flag=texture(WiiLayout.archive(new File(layout,"corseSelectUIGuide/corseSelectUIGuide.arc")),"im_middleFlagSkull_05");
            font=new WiiLayout.Font(new File(root,"files/US/EngUS/Font/mj2d01_marioFont_64_IA4.brfnt"));
            Map<Integer,WiiLayout.Image> pages=new HashMap<>();
            for(char ch:"0123456789×-+WORLDPAUSECT".toCharArray())
                letters.put(ch,new Letter(font,ch,pages));
        }
    }
}
