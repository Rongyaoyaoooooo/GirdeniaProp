package org.libsdl.app;

import android.content.Context;
import android.media.AudioAttributes;
import android.os.Build;
import android.os.SystemClock;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.InputDevice;

// The built-in pad and the chassis vibrator are two different Android devices.
public final class DdsRumble {
    private static final AudioAttributes GAME = new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_GAME).build();
    private static Vibrator motor;
    private static long until;
    private static boolean active;
    private static int logged;

    private DdsRumble() {}

    static boolean internal(InputDevice d) {
        return d != null && Build.MODEL.contains("RG DDS")
                && d.getVendorId() == 0x484b && d.getProductId() == 0x1101
                && "retrogame_joypad".equals(d.getName());
    }

    public static synchronized void resume(Context context) {
        if (!Build.MODEL.contains("RG DDS")) return;
        Vibrator v = (Vibrator)context.getSystemService(Context.VIBRATOR_SERVICE);
        motor = v != null && v.hasVibrator() ? v : null;
    }

    public static synchronized void pause() {
        if (motor != null && active) motor.cancel();
        motor = null;
        active = false;
        until = 0;
    }

    static synchronized void play(float low, float high, int length) {
        if (motor == null) return;
        long now = SystemClock.uptimeMillis();
        if (length <= 0 || (low <= 0 && high <= 0)) {
            if (active && now < until) motor.cancel();
            active = false;
            return;
        }
        // Preserve WPAD's own on/off sequence. SDL may refresh a held command.
        int ms = Math.min(length, 2000);
        if (active && until > now + 50) return;
        int amplitude = motor.hasAmplitudeControl()
                ? Math.max(1, Math.min(255, Math.round(255 * Math.max(low, high))))
                : VibrationEffect.DEFAULT_AMPLITUDE;
        motor.vibrate(VibrationEffect.createOneShot(ms, amplitude), GAME);
        active = true;
        until = now + ms;
        if (logged++ < 4) android.util.Log.i("DdsRumble", "WPAD motor on, limit " + ms + " ms");
    }
}
