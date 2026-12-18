package com.wither.nsmbw;

import android.app.Activity;
import android.app.Presentation;
import android.graphics.*;
import android.os.SystemClock;
import android.view.*;

// Both layers use the same clock and a 1200-wide coordinate system.
// The two images meet at y=720, with 900 virtual units on the 4:3 panel.
final class HudEffects implements Runnable {
    private static final int FLIGHT=590, END=FLIGHT+340;
    private final Layer upper,lower;
    private final Runnable refresh;
    private final Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF box=new RectF();
    private final long[] start=new long[3];
    private final float[] x=new float[3],y=new float[3];
    private int course,found,lives,hidden;
    private long now,last,life;
    private boolean paused,running;
    private Bitmap star,oneUp,item;
    private int stored;
    private long arrived,spawnFlash;
    private final RadialGradient glow=new RadialGradient(0,0,1,
        new int[]{0xfffffff3,0xaffff288,0x00ffbc24},null,Shader.TileMode.CLAMP);
    private float fromX,fromY,delivery;
    boolean drawsItem() { return item!=null && !paused; }
    private final RectF button=new RectF();
    private float radius;
    private long released;
    void press(RectF bounds,float round) {
        button.set(bounds); radius=round; released=0;
        lower.invalidate();
    }
    void releasePress(boolean confirm) {
        if(button.isEmpty()) return;
        if(confirm) released=SystemClock.uptimeMillis();
        else button.setEmpty();
        lower.invalidate();
    }
    private void feedback(Canvas c) {
        if(button.isEmpty()) return;
        float k=released==0?1:1-(SystemClock.uptimeMillis()-released)/155f;
        if(k<=0) { button.setEmpty(); return; }
        c.save();
        c.scale(lower.getWidth()/960f,lower.getHeight()/720f);
        ink.setColor(0xffffdd66); ink.setAlpha((int)(75*k));
        c.drawRoundRect(button,radius,radius,ink);
        ink.setStyle(Paint.Style.STROKE); ink.setStrokeWidth(5);
        ink.setColor(0xffffad19); ink.setAlpha((int)(250*k));
        c.drawRoundRect(button,radius,radius,ink);
        ink.setStyle(Paint.Style.FILL);
        c.restore();
        if(released!=0) lower.postInvalidateOnAnimation();
    }
    private final class Layer extends View {
        final boolean top;
        Layer(android.content.Context context,boolean top) {
            super(context);
            this.top=top;
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }
        @Override protected void onDraw(Canvas c) {
            if(!top) feedback(c);
            if(paused) return;
            c.save();
            c.scale(getWidth()/1200f,getHeight()/(top?720f:900f));
            if(!top) c.translate(0,-720);
            for(int i=0;i<3;i++) if(start[i]!=0) drawFlight(c,i,(int)(now-start[i]),top);
            if(top && spawnFlash!=0) {
                float t=(now-spawnFlash)/310f;
                shine(c,fromX,fromY,110,1-t);
                burst(c,fromX,fromY,t,98,0xffffdc53);
            }
            if(item!=null && (!top || delivery>0 || now<arrived)) drawItem(c);
            if(!top && life!=0) drawLife(c,(now-life)/880f);
            c.restore();
        }
    }
    HudEffects(Activity host,Presentation display,Runnable refresh) {
        this.refresh=refresh;
        upper=new Layer(host,true);
        lower=new Layer(display.getContext(),false);
        host.addContentView(upper,new ViewGroup.LayoutParams(-1,-1));
        display.getWindow().addContentView(lower,new ViewGroup.LayoutParams(-1,-1));
        now=last=SystemClock.uptimeMillis();
    }
    void release() {
        upper.removeCallbacks(this);
        if(upper.getParent() instanceof ViewGroup) ((ViewGroup)upper.getParent()).removeView(upper);
        if(lower.getParent() instanceof ViewGroup) ((ViewGroup)lower.getParent()).removeView(lower);
    }
    private void advance() {
        long t=SystemClock.uptimeMillis();
        if(!paused) now+=t-last;
        last=t;
    }
    int hidden() { return hidden; }
    private boolean active() {
        return spawnFlash!=0 || item!=null || life!=0 || start[0]!=0 || start[1]!=0 || start[2]!=0;
    }
    void sample(int[] v,Bitmap coin,Bitmap up,Bitmap[] icons) {
        advance();
        star=coin; oneUp=up;
        boolean wasActive=active();
        paused=v[1]!=0;
        if(course!=v[0] || course==0 || v[17]!=0 || v[5]==0 || star==null) {
            hidden=0;
            item=null;
            spawnFlash=0;
            stored=course==v[0] && course!=0 ? v[13] : 0;
            arrived=now-840;
            delivery=0;
            start[0]=start[1]=start[2]=life=0;
        } else {
            int id=v[13];
            item=id>0 && id<=icons.length ? icons[id-1] : null;
            if(item!=null && (id!=stored || v[19]!=0)) {
                fromX=Math.max(50,Math.min(1150,v[20]));
                fromY=Math.max(50,Math.min(670,v[21]));
                arrived=now+(v[19]==0?415:0);
            }
            if(delivery>0 && id==0) spawnFlash=now;
            if((delivery>0 && v[19]==0) || (item==null && stored!=0)) {
                upper.invalidate();
                arrived=now;
            }
            delivery=v[19]*.001f;
            stored=id;
            int fresh=v[7]&~found;
            for(int i=0;i<3;i++) if((fresh&(1<<i))!=0) {
                start[i]=now;
                x[i]=Math.max(48,Math.min(1152,v[15]));
                y[i]=Math.max(54,Math.min(652,v[16]));
                hidden|=1<<i;
            }
            if(v[2]>lives && lives>0) life=now;
        }
        course=v[0]; found=v[7]; lives=v[2];
        if(paused || !active()) {
            if(running) upper.removeCallbacks(this);
            if(running || (wasActive && !active())) { upper.invalidate(); lower.invalidate(); }
            running=false;
        } else if(!running) run();
    }
    public void run() {
        advance();
        running=false;
        int before=hidden;
        boolean upperActive=spawnFlash!=0 || start[0]!=0 || start[1]!=0 || start[2]!=0 || delivery>0 || now<arrived+50;
        if(spawnFlash!=0 && now-spawnFlash>=310) spawnFlash=0;
        if(life!=0 && now-life>=880) life=0;
        for(int i=0;i<3;i++) if(start[i]!=0) {
            if(now-start[i]>=FLIGHT) hidden&=~(1<<i);
            if(now-start[i]>=END) start[i]=0;
        }
        if(before!=hidden) refresh.run();
        if(upperActive || !active()) upper.invalidate();
        lower.invalidate();
        if(!paused && active()) {
            running=true;
            upper.postOnAnimation(this);
        }
    }
    private void sprite(Canvas c,Bitmap b,float cx,float cy,float w,float h,int alpha) {
        box.set(cx-w/2,cy-h/2,cx+w/2,cy+h/2);
        ink.setAlpha(alpha);
        c.drawBitmap(b,null,box,ink);
    }
    private void burst(Canvas c,float cx,float cy,float t,float radius,int color) {
        if(t<0 || t>=1) return;
        float fade=1-t;
        ink.setStyle(Paint.Style.STROKE);
        ink.setColor(color);
        ink.setAlpha((int)(210*fade));
        ink.setStrokeWidth(10*fade);
        c.drawCircle(cx,cy,radius*(1-.78f*fade*fade),ink);
        ink.setStyle(Paint.Style.FILL);
        for(int j=0;j<10;j++) {
            double a=j*Math.PI/5+.23;
            float d=radius*(.32f+.92f*(1-fade*fade))*(j%2==0?1:.75f);
            float px=cx+d*(float)Math.cos(a),py=cy+d*(float)Math.sin(a);
            float r=fade*(j%2==0?22:13);
            ink.setColor(color); ink.setAlpha((int)(255*fade));
            c.drawOval(px-r,py-r*.23f,px+r,py+r*.23f,ink);
            c.drawOval(px-r*.23f,py-r,px+r*.23f,py+r,ink);
            ink.setColor(Color.WHITE); ink.setAlpha((int)(255*fade));
            c.drawCircle(px,py,r*.23f,ink);
        }
    }
    private float fx(int i,float t) {
        float bend=x[i]<600?118:-118;
        return x[i]+(200+225*i-x[i])*t*t*(3-2*t)+bend*4*t*(1-t);
    }
    private float fy(int i,float t) {
        return y[i]+(1261.25f-y[i])*t*t*(2-t)-430*t*(1-t);
    }
    private void drawFlight(Canvas c,int i,int age,boolean top) {
        if(age<0 || (top && age>FLIGHT+110)) return;
        float t=Math.min(1,age/(float)FLIGHT);
        if(top) burst(c,x[i],y[i],age/250f,76,0xffffc62c);
        ink.setStrokeCap(Paint.Cap.ROUND);
        for(int j=14;j>0;j--) {
            float b=(age-(j-1)*9f)/FLIGHT,a=Math.max(0,b-9f/FLIGHT);
            if(b<=0 || a>=1) continue;
            b=Math.min(1,b);
            float k=(15-j)/14f;
            float ax=fx(i,a),ay=fy(i,a),bx=fx(i,b),by=fy(i,b);
            ink.setColor(0xffffab00); ink.setAlpha((int)(195*k)); ink.setStrokeWidth(40*k);
            c.drawLine(ax,ay,bx,by,ink);
            ink.setColor(0xfffff9a8); ink.setAlpha((int)(250*k)); ink.setStrokeWidth(17*k);
            c.drawLine(ax,ay,bx,by,ink);
            if(j%3==0) c.drawCircle(ax+(j%2==0?1:-1)*(45-25*k),ay,6*k,ink);
        }
        float cx=fx(i,t),cy=fy(i,t);
        if(age<FLIGHT) {
            float h=86+74*t*t*t;
            float w=h*(.23f+.77f*Math.abs((float)Math.cos(t*Math.PI*3)));
            sprite(c,star,cx,cy,w,h,255);
        } else if(!top) {
            float u=(age-FLIGHT)/340f;
            float size=160+36*(float)Math.sin(Math.PI*Math.min(1,u*2));
            if(u<.5f) sprite(c,star,cx,cy,size,size,255);
            burst(c,cx,cy,u,119,0xffffb900);
        }
    }
    private void shine(Canvas c,float x,float y,float r,float amount) {
        if(amount<=0) return;
        c.save();
        c.translate(x,y);
        c.scale(r,r);
        ink.setShader(glow);
        ink.setAlpha((int)(220*amount));
        c.drawCircle(0,0,1,ink);
        ink.setShader(null);
        c.restore();
    }
    private void drawItem(Canvas c) {
        final float slotX=775*1.25f,slotY=417*1.25f+720;
        float cx=slotX,cy=slotY,w=157.5f,squash=0;
        if(delivery>0 || now<arrived) {
            float t=delivery>0 ? 1-delivery : 1-(arrived-now)/415f;
            float s=t*t*(3-2*t);
            cx=fromX+(slotX-fromX)*s+(fromX<600?90:-90)*4*t*(1-t);
            cy=fromY+(slotY-fromY)*s-320*t*(1-t);
            w=76+81.5f*s;
            shine(c,cx,cy,w*.94f,.85f);
            if(delivery>0) burst(c,slotX,slotY,delivery*1.4f,106,0xffffda56);
            else burst(c,fromX,fromY,t*1.85f,78,0xffffe268);
            for(int i=1;i<=5;i++) {
                float k=t+(delivery>0?1:-1)*.039f*i;
                if(k<0 || k>1) break;
                float q=k*k*(3-2*k);
                ink.setColor(0xffffed96);
                ink.setAlpha(200-30*i);
                float px=fromX+(slotX-fromX)*q+(fromX<600?90:-90)*4*k*(1-k);
                float py=fromY+(slotY-fromY)*q-320*k*(1-k);
                c.drawCircle(px,py,16-2*i,ink);
                px+=(i%2==0?1:-1)*(20+4*i);
                float r=18-2*i;
                c.drawOval(px-r,py-2,px+r,py+2,ink);
                c.drawOval(px-2,py-r,px+2,py+r,ink);
            }
        } else {
            long age=now-arrived;
            float t=(age%840)/840f;
            float hop=Math.min(1,t/.76f);
            cy+=5-4*hop*(1-hop)*22;
            squash=Math.max(0,1-Math.min(Math.abs(t-.76f),Math.min(t,1-t))/.105f);
            if(age<290) {
                shine(c,cx,cy,137,1-age/290f);
                burst(c,cx,cy,age/290f,102,0xffffe577);
            }
        }
        float height=w*item.getHeight()/item.getWidth();
        sprite(c,item,cx,cy+height*.045f*squash,w*(1+.07f*squash),height*(1-.09f*squash),255);
    }
    private void drawLife(Canvas c,float t) {
        burst(c,95,1517.5f,t*1.65f,98,0xff77ea35);
        if(oneUp==null) return;
        float scale=1+.22f*(float)Math.sin(Math.PI*Math.min(1,t*4));
        sprite(c,oneUp,158,1450-76*(1-(1-t)*(1-t)),198*scale,88*scale,
            (int)(255*Math.min(1,4*(1-t))));
    }
}
