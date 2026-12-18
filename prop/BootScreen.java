package com.wither.nsmbw;

import android.app.Activity;
import android.graphics.Bitmap;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.SystemClock;
import android.util.Log;
import android.view.ViewGroup;
import android.widget.ImageView;
import java.io.File;
import java.io.IOException;

// Cold boot only. Keep the imported CN splash up through shader preparation
// and E1's controller checks. Never put it back when resuming a game.
final class BootScreen extends ImageView implements Runnable {
    private static native boolean finished();
    private final Activity host;
    private final long since=SystemClock.uptimeMillis();
    private MediaPlayer sound;
    private boolean closing, prepared, committed, scheduled, played;
    private final Runnable startCoin = () -> {
        scheduled=false;
        if (sound==null || played || closing || !isShown() || !hasWindowFocus()) return;
        try {
            played=true;
            sound.start();
            Log.i("PropBoot","Coin started");
        } catch (IllegalStateException e) { releaseSound(); }
    };
    private void scheduleCoin() {
        if(prepared && committed && !scheduled && !played && !closing && isShown() && hasWindowFocus()) {
            scheduled=true;
            postDelayed(startCoin,200);
        }
    }
    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if(focus) scheduleCoin();
        else { removeCallbacks(startCoin); scheduled=false; }
    }
    private void firstFrame() {
        committed=true;
        Log.i("PropBoot","Logo frame committed");
        scheduleCoin();
    }
    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
            @Override public boolean onPreDraw() {
                getViewTreeObserver().removeOnPreDrawListener(this);
                if(android.os.Build.VERSION.SDK_INT>=29 && isHardwareAccelerated())
                    getViewTreeObserver().registerFrameCommitCallback(BootScreen.this::firstFrame);
                else postOnAnimation(BootScreen.this::firstFrame);
                return true;
            }
        });
    }

    static void show(Activity host) {
        try {
            if(AppFiles.newerActive(host)) return;
            File dir=new File(AppFiles.gameDir(host,false),"files/Layout/logoScreen");
            File file=new File(dir,"logoScreen.arc");
            if(!file.isFile()) return;
            System.loadLibrary("course");
            WiiLayout.Image img=WiiLayout.tpl(WiiLayout.archive(file).get("Nintendo_Logo.tpl"));
            BootScreen v=new BootScreen(host,img);
            host.addContentView(v,new ViewGroup.LayoutParams(-1,-1));
            v.post(v);
            File coin=new File(dir,"coin.wav");
            if(coin.isFile()) v.play(coin);
        } catch (Exception | LinkageError e) {
            Log.w("PropBoot","Unable to show imported logo",e);
        }
    }
    private BootScreen(Activity host,WiiLayout.Image image) {
        super(host);
        this.host=host;
        setBackgroundColor(image.pixels[0]);
        setScaleType(ScaleType.CENTER_CROP);
        setImageBitmap(Bitmap.createBitmap(image.pixels,image.w,image.h,Bitmap.Config.ARGB_8888));
        setClickable(true);
    }
    private void play(File wav) {
        try {
            if("true".equalsIgnoreCase(AppFiles.readKey(new File(AppFiles.dataDir(host),"Config.toml"),"audio","muted"))) return;
            float volume=AppFiles.audioVolume(host,"volume")*AppFiles.audioVolume(host,"sound_effects_volume");
            if(volume<=0) return;
            sound=new MediaPlayer();
            sound.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
            sound.setVolume(volume,volume);
            sound.setDataSource(wav.getAbsolutePath());
            sound.setOnPreparedListener(p -> {
                if(p==sound && !host.isFinishing()) {
                    prepared=true;
                    scheduleCoin();
                }
            });
            sound.setOnCompletionListener(p -> releaseSound());
            sound.setOnErrorListener((p,what,extra) -> {releaseSound(); return true;});
            sound.prepareAsync();
        } catch(IOException | RuntimeException e) { releaseSound(); Log.w("PropBoot","Coin unavailable",e); }
    }
    private void releaseSound() {
        if(sound!=null) { sound.release(); sound=null; }
    }
    @Override protected void onDetachedFromWindow() {
        removeCallbacks(this);
        removeCallbacks(startCoin);
        releaseSound();
        super.onDetachedFromWindow();
    }
    @Override public void run() {
        long elapsed=SystemClock.uptimeMillis()-since;
        if(elapsed<1300 || (!finished() && elapsed<90000)) {
            postDelayed(this,40); return;
        }
        closing=true;
        CourseScreen.reveal();
        Log.i("PropBoot","Reveal after "+elapsed+" ms");
        animate().alpha(0).setStartDelay(240).setDuration(180).withEndAction(() -> {
            if(getParent() instanceof ViewGroup) ((ViewGroup)getParent()).removeView(this);
        }).start();
    }
}
