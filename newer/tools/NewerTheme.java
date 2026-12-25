package com.wither.nsmbw;

import android.graphics.*;

// Newer-specific surfaces. Created at menu load or texture upload, never in the GL frame loop.
final class NewerTheme {
    private static void box(Canvas c,Paint p,int x,int y,int w,int h,int r,int... colors) {
        if(colors.length==1) p.setColor(colors[0]);
        else {
            p.setColor(Color.WHITE);
            p.setShader(TitleView.gloss(y,y+h,colors));
        }
        c.drawRoundRect(x,y,x+w,y+h,r,r,p);
        p.setShader(null);
    }
    static void background(Canvas c) {
        Paint p=new Paint(1);
        box(c,p,0,0,960,720,0,0xff081b50,0xff1c489c,0xff326bce);
        p.setColor(0x2e020e4f);p.setStrokeWidth(9);
        for(int x=-720;x<960;x+=28)c.drawLine(x,720,x+720,0,p);
    }
    private static void rail(Canvas c,Paint p,int y,int h) {
        box(c,p,0,y-4,960,h+8,0,0xff051333);
        box(c,p,0,y,960,h,0,0xff184aa2,0xff112c68,0xff091d50);
        box(c,p,0,y,960,3,0,0xff558feb);
    }
    private static void shine(Canvas c,Paint p,int x,int y,int r) {
        Path path=new Path();path.moveTo(x,y-r);
        for(int i=1;i<8;i++){
            float a=(float)((i-2)*Math.PI/4),s=(i%2==1?.33f:1)*r;
            path.lineTo(x+s*(float)Math.cos(a),y+s*(float)Math.sin(a));
        }
        path.close();p.setColor(0xfffff5b6);c.drawPath(path,p);
    }
    static void panel(Canvas c,int x,int y,int w,int h,boolean gold,boolean red) {
        Paint p=new Paint(1);
        int r=26;
        box(c,p,x,y+9,w,h,r,0x8000061e);
        box(c,p,x,y,w,h,r,0xff050c23);
        if(gold)box(c,p,x+4,y+4,w-8,h-8,r-3,0xfffff799,0xffffcb13,0xfffb8500,0xffffc124);
        else box(c,p,x+4,y+4,w-8,h-8,r-3,0xffb5e6ff,0xff669aec,0xff31509a);
        int a=gold?11:8;
        box(c,p,x+a,y+a,w-2*a,h-2*a,r-a+2,red?0xff721024:0xff061634);
        a+=3;
        if(red)box(c,p,x+a,y+a,w-2*a,h-2*a-1,r-a+3,0xffff5d48,0xffde1525,0xff9e0b23);
        else box(c,p,x+a,y+a,w-2*a,h-2*a-1,r-a+3,0xff275da7,0xff163971,0xff10254d);
        Path clip=new Path();
        clip.addRoundRect(x+a,y+a,x+w-a,y+h-a-1,r-a+3,r-a+3,Path.Direction.CW);
        c.save();c.clipPath(clip);
        p.setColor(0x13000019);
        for(int py=y+6;py<y+h;py+=7)c.drawRect(x,py,x+w,py+3,p);
        c.restore();
    }
    static Paint silver() {
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        p.setColorFilter(new ColorMatrixColorFilter(new float[]{
            1,0,0,0,0, 1,0,0,0,0, 1,0,0,0,0, 0,0,0,1,0}));
        return p;
    }
    static void choice(Canvas c,int x,int y,int w,int h,boolean active) {
        panel(c,x,y,w,h,active,active);
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        for(int dx:new int[]{27,w-27}) for(int dy:new int[]{26,h-26}) {
            int sx=x+dx,sy=y+dy;
            p.setColor(active?0xff971620:0xff0b2351);c.drawCircle(sx,sy,6,p);
            p.setColor(active?0xffffc060:0xff6998db);c.drawCircle(sx,sy,4,p);
            p.setColor(Color.WHITE);c.drawCircle(sx-1,sy-1,1.5f,p);
        }
        if(active){
            shine(c,p,x+13,y+14,18);
            shine(c,p,x+w-13,y+h-14,16);
        }
    }
    static Bitmap card(Bitmap name,boolean active) {
        Bitmap b=Bitmap.createBitmap(304,272,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(b);
        c.translate(152,160);
        Paint p=new Paint(1);
        choice(c,-142,-94,284,188,active);
        if(active){
            Path arrow=new Path();arrow.moveTo(-22,-144);arrow.lineTo(22,-144);arrow.lineTo(0,-115);arrow.close();
            p.setStyle(Paint.Style.FILL_AND_STROKE);p.setStrokeJoin(Paint.Join.ROUND);
            p.setStrokeWidth(9);p.setColor(0xff18132b);c.drawPath(arrow,p);
            p.setStyle(Paint.Style.FILL);p.setShader(TitleView.gloss(-144,-115,0xffffff75,0xffffa10b));
            c.drawPath(arrow,p);p.setShader(null);
        }else{
            p=silver();
        }
        c.drawBitmap(name,-name.getWidth()/2,-48,p);
        return b;
    }
    static void header(Canvas c,Bitmap title) {
        Paint p=new Paint(1);
        rail(c,p,0,110);
        for(int d:new int[]{-1,1}) {
            int x=480+156*d;
            shine(c,p,x,56,13);shine(c,p,x+24*d,56,7);
            box(c,p,d<0?53:684,54,223,4,2,0x7d7eb9ff);
        }
        c.drawBitmap(title,480-title.getWidth()/2,7,null);
    }
    static void bottom(Canvas c) {rail(c,new Paint(1),545,180);}
    static Bitmap reserve() {
        Bitmap b=Bitmap.createBitmap(311,205,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(b);Paint p=new Paint(1);
        panel(c,0,0,311,196,true,false);
        box(c,p,27,20,253,144,20,0xff061635,0xff14407d);
        shine(c,p,65,61,12);shine(c,p,231,101,15);shine(c,p,219,49,7);
        return b;
    }
    static void hud(Canvas c,Paint p) {
        background(c);rail(c,p,0,126);
        panel(c,24,151,912,158,false,false);
        box(c,p,75,245,809,45,22,0xff4e78b0);box(c,p,75,242,809,45,22,0xff051531);
        p.setColor(0xff86a9de);
        for(int i=0;i<17;i++)c.drawCircle(92+i*48,265,5,p);
        box(c,p,871,199,8,69,4,0xff8ea7c9);
        panel(c,24,335,585,196,false,false);
        for(int x=160;x<=520;x+=180){
            p.setColor(0xff4377b7);c.drawCircle(x,434,75,p);
            p.setColor(0xff071b40);c.drawCircle(x,431,75,p);
            p.setColor(0xff102853);c.drawCircle(x,431,69,p);
        }
        panel(c,625,335,311,196,false,false);
        box(c,p,652,355,253,144,20,0xff061635,0xff14407d);
        rail(c,p,565,156);
        for(int x:new int[]{272,502})box(c,p,x,603,3,74,2,0xff4777b6);
    }
    static void select(Canvas c,Paint p) {
        box(c,p,688,483,180,38,19,0xff061331);
    }
}
