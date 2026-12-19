package com.wither.nsmbw;

import android.graphics.Bitmap;
import android.os.Handler;
import android.os.HandlerThread;
import android.view.Surface;
import java.util.concurrent.CountDownLatch;

// One context per live secondary Surface. The queue holds only the newest
// state, so a slow presentation cannot block the game or build up latency.
final class DdsRenderer implements Runnable {
    private static native boolean open(Surface surface);
    private static native void upload(int index,Bitmap image,int step,int offset);
    private static native boolean present(int[] frame);
    private static native void close();
    private final HandlerThread thread=new HandlerThread("PropLowerGL");
    private final Handler worker;
    private final int[] pending=new int[30], drawing=new int[30];
    private boolean queued,stopped;
    private boolean connected;
    private boolean assetsReady;
    private Bitmap map,house;
    private int houseKey=-1;
    private int revision;
    private final java.util.function.Consumer<DdsRenderer> failed;
    DdsRenderer(Surface surface,java.util.function.Consumer<DdsRenderer> failed) {
        this.failed=failed;
        thread.start();
        worker=new Handler(thread.getLooper());
        worker.post(()->{
            connected=open(surface);
            if(!connected) failed.accept(this);
        });
    }
    static void texture(int id,Bitmap b) { upload(id,b,0,0); }
    static void glyph(int index,CourseScreen.Letter l) {
        for(int i=0;i<3;i++) upload(37+index*3+i,l.variants[i],l.step,l.offset);
    }
    synchronized void submit(int[] state) {
        if(stopped) return;
        System.arraycopy(state,0,pending,0,state.length);
        if(!queued) { queued=true; worker.post(this); }
    }
    public void run() {
        synchronized(this) {
            if(stopped || !connected) return;
            queued=false;
            System.arraycopy(pending,0,drawing,0,pending.length);
        }
        if(!assetsReady) assetsReady=CourseScreen.uploadTextures();
        if(drawing[12]!=0 && !assetsReady) return;
        if(drawing[12]==13 && CourseScreen.world!=null) {
            if(map==null) map=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
            revision=CourseScreen.world.prepare(drawing,map,revision);
        }
        if(drawing[12]==16) {
            int key=((drawing[9]*256+drawing[8])*4+drawing[6])*256+drawing[2];
            if(houseKey!=key) {
                if(house==null) house=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
                CourseScreen.drawHouse(new android.graphics.Canvas(house),drawing);
                texture(37+3*23,house);
                houseKey=key;
            }
        }
        if(!present(drawing)) {
            close();
            connected=false;
            failed.accept(this);
        }
    }
    void release() {
        synchronized(this) { stopped=true; }
        CountDownLatch done=new CountDownLatch(1);
        worker.post(()->{
            if(connected) close();
            thread.quit();
            done.countDown();
        });
        // SurfaceHolder requires release before surfaceDestroyed returns.
        boolean interrupted=false;
        for(;;) {
            try { done.await(); break; }
            catch(InterruptedException e) { interrupted=true; }
        }
        if(interrupted) Thread.currentThread().interrupt();
    }
}
