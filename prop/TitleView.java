package com.wither.nsmbw;

import android.graphics.*;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.Map;

// Composed from the installed game's stock-item textures and HUD typeface.
final class TitleView {
    final Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    final Bitmap sky=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
    // One extra 60px period keeps the moving stripes covered at both edges.
    final Bitmap field=Bitmap.createBitmap(1020,720,Bitmap.Config.ARGB_8888);
    final Bitmap prompt,replay;
    final Bitmap corner=Bitmap.createBitmap(60,60,Bitmap.Config.ARGB_8888);
    final RectF rect=new RectF();

    static Bitmap read(Map<String,ByteBuffer> files,String key) {
        WiiLayout.Image t=WiiLayout.tpl(files.get("im_"+key+"_02"+".tpl"));
        return Bitmap.createBitmap(t.pixels,t.w,t.h,Bitmap.Config.ARGB_8888);
    }
    void layer(Canvas c,Bitmap b,float x,float y,float w,float h) {
        rect.set(x,y,x+w,y+h);
        c.drawBitmap(b,null,rect,ink);
    }
    TitleView(File root,FileView filesUI) throws IOException {
        Map<String,ByteBuffer> files=WiiLayout.archive(new File(root,"files/Layout/stockItem/stockItem.arc"));
        Bitmap prop=read(files,"propeller");
        backdrop(new Bitmap[]{read(files,"kinoko"),read(files,"fireFlower"),read(files,"star"),prop});
        plate();
        Canvas bg=new Canvas(field);
        ink.setShader(gloss(0,720,0xff7dcbfa,0xffb7ebff,0xff54c4ed));
        bg.drawPaint(ink);
        ink.setShader(null);
        ink.setColor(0x28ffffff);
        ink.setStrokeWidth(21);
        for(int x=-780;x<=1020;x+=60) bg.drawLine(x,720,x+720,0,ink);
        ink.setColor(Color.WHITE);
        prompt=caption(filesUI,false);
        replay=caption(filesUI,true);
    }
    Bitmap caption(FileView files,boolean demo) {
        Bitmap text=Bitmap.createBitmap(640,116,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(text);
        if(files==null) lettering(c,demo);
        else {
            c.drawBitmap(files.name(27),0,10,ink);
            c.drawBitmap(files.name(demo?29:28),490,10,ink);
            button(c);
        }
        return text;
    }
    static void lettering(Canvas c,boolean demo) {
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setTypeface(Typeface.DEFAULT_BOLD);
        p.setTextSize(62);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setStrokeWidth(10);
        for(int i=0;i<2;i++) {
            p.setStyle(i==0?Paint.Style.STROKE:Paint.Style.FILL);
            p.setColor(i==0?0xff142d51:0xffffda43);
            c.drawText("触摸屏幕或按",12,78,p);
            c.drawText(demo?"返回":"开始",500,78,p);
        }
        button(c);
    }
    static void button(Canvas c) {
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        c.save();
        c.translate(-11,0);
        p.setColor(0x60203555);
        c.drawCircle(461,64,45,p);
        p.setColor(0xff142d51);
        c.drawCircle(461,58,45,p);
        p.setColor(0xff8191a5);
        c.drawCircle(461,58,40,p);
        p.setShader(new LinearGradient(0,18,0,91,Color.WHITE,0xffd0dbea,Shader.TileMode.CLAMP));
        c.drawCircle(461,54,37,p);
        p.setShader(null);
        p.setColor(0xff26384d);
        c.drawRoundRect(439,47,483,61,3,3,p);
        c.drawRoundRect(454,32,468,76,3,3,p);
        c.restore();
    }
    static void fallback(Canvas c,int scene) {
        c.drawColor(0xff48affc);
        if(scene==1 || scene==2) { c.translate(160,302); lettering(c,scene==2); }
    }
    static LinearGradient gloss(int top,int bottom,int... colors) {
        return new LinearGradient(0,top,0,bottom,colors,null,Shader.TileMode.CLAMP);
    }
    void backdrop(Bitmap[] icons) {
        Canvas c=new Canvas(sky);
        ink.setShader(gloss(0,720,0xffe6f5ff,0xff9ddafa,0xff39bada));
        c.drawPaint(ink);
        ink.setShader(null);
        ink.setColor(0x0e145593);
        ink.setStrokeWidth(9);
        for(int i=-720;i<960;i+=22) c.drawLine(i,720,i+840,0,ink);
        // Trace the alpha boundary and interior shading of each item once.
        for(int k=0;k<icons.length;k++) {
            Bitmap b=icons[k];
            int w=b.getWidth(),h=b.getHeight();
            int[] pixels=new int[w*h];
            for(int y=1;y<h-1;y++) for(int x=1;x<w-1;x++) {
                int edge=Math.max(delta(b.getPixel(x-1,y),b.getPixel(x+1,y)),
                                  delta(b.getPixel(x,y-1),b.getPixel(x,y+1)));
                pixels[y*w+x]=(Math.min(44,edge/4)<<24)|0x00538c;
            }
            icons[k]=Bitmap.createBitmap(pixels,w,h,Bitmap.Config.ARGB_8888);
        }
        ink.setColor(Color.WHITE);
        for(int j=0;j<4;j++) for(int i=-1;i<5;i++) {
            int x=94+i*258+(j%2)*126,y=36+j*213;
            c.save();
            c.rotate(((i+j)&1)==0?-13:13,x,y);
            layer(c,icons[(i+3*j+4)%4],x-79,y-79,158,158);
            c.restore();
        }
    }
    static int delta(int a,int b) {
        return Math.max(Math.abs(Color.alpha(a)-Color.alpha(b)),
            Math.abs((Color.red(a)+Color.green(a)+Color.blue(a))-
                     (Color.red(b)+Color.green(b)+Color.blue(b)))/2);
    }
    void plate() {
        Canvas c=new Canvas(corner);
        Path shape=new Path();
        shape.moveTo(48,4); shape.lineTo(48,25); shape.lineTo(32,25);
        shape.quadTo(25,25,25,32); shape.lineTo(25,48); shape.lineTo(4,48);
        shape.lineTo(4,20); shape.quadTo(4,4,20,4); shape.close();
        ink.setStyle(Paint.Style.STROKE);
        ink.setStrokeWidth(4);
        ink.setColor(0xffc96b00);
        c.drawPath(shape,ink);
        ink.setStyle(Paint.Style.FILL);
        ink.setShader(new RadialGradient(18,18,31,0xffffff65,0xffffa000,Shader.TileMode.CLAMP));
        c.drawPath(shape,ink);
        ink.setShader(null);
    }
    static int phase(long now) { return (int)(now%3000); }
    void background(Canvas c,long now) {
        c.drawBitmap(field,-60+phase(now)*.02f,0,ink);
    }
    void prompt(Canvas c,long sincePress,long now,boolean demo) {
        c.save();
        float scale=sincePress<160?.92f:1f;
        c.translate(480,360+4*(float)Math.sin(now*.004));
        c.scale(scale,scale);
        layer(c,demo?replay:prompt,-320,-58,640,116);
        c.restore();
    }
}
