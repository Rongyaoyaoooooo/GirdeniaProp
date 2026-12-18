package com.wither.nsmbw;

import android.graphics.*;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.*;

// The GL thread paints the static map only on changes. The marker uses
// the very same coordinate transform but moves independently each frame.
final class WorldView {
    private static native boolean readGraph(int version,int[] out);
    private final FileView files;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final Bitmap[] scenery=new Bitmap[9],symbols=new Bitmap[28],heads;
    private final Bitmap star;
    private final Map<Character,CourseScreen.Letter> letters=new HashMap<>();
    private final int[] data=new int[1920];
    private final float[] x=new float[192],y=new float[192];
    private int version=-1,revision=1;
    private float minX,minZ,sx,sz;
    private final int[] previous=new int[10];
    private static final int[] centers={94,190,286,383,480,577,674,770,866};
    static float row(int i) { return i%2==0?479:335; }

    WorldView(File root,FileView f) throws IOException {
        files=f;
        heads=f.faces;
        File layouts=new File(root,"files/Layout");
        Map<String,ByteBuffer> pre=WiiLayout.archive(new File(layouts,"preGame/preGame.arc"));
        int[] suffix={0,1,2,1,0,0,0,1,0};
        for(int i=0;i<9;i++) scenery[i]=texture(pre,"im_worldBase_"+(i+1)+"_0"+suffix[i]+".tpl");
        star=texture(WiiLayout.archive(new File(layouts,"gameScene/gameScene.arc")),"im_collectionCoin_01.tpl");
        File fonts=new File(root,"files/US/EngUS/Font");
        WiiLayout.Font pic=new WiiLayout.Font(new File(fonts,"mj2d00_PictureFont_32_RGBA8.brfnt"));
        WiiLayout.Image sheet=pic.page(0);
        for(int i=5;i<28;i++) {
            int at=1+(i%pic.cols)*(pic.cw+1)+(1+i/pic.cols*(pic.ch+1))*sheet.w;
            symbols[i]=Bitmap.createBitmap(sheet.pixels,at,sheet.w,pic.cw,pic.ch,Bitmap.Config.ARGB_8888);
        }
        WiiLayout.Font latin=new WiiLayout.Font(new File(fonts,"mj2d01_marioFont_64_IA4.brfnt"));
        Map<Integer,WiiLayout.Image> cache=new HashMap<>();
        for(char ch:"0123456789W×".toCharArray()) letters.put(ch,new CourseScreen.Letter(latin,ch,cache));
    }
    static Bitmap texture(Map<String,ByteBuffer> a,String name) {
        WiiLayout.Image t=WiiLayout.tpl(a.get(name));
        return Bitmap.createBitmap(t.pixels,t.w,t.h,Bitmap.Config.ARGB_8888);
    }
    private boolean stop(int i) { return data[i*10]>>>24=='W'; }
    private float atX(float value) { return 68+(value-minX)*sx; }
    private float atY(float value) { return 52+(value-minZ)*sz; }
    private boolean layout(int[] v) {
        if(version!=v[6]) {
            if(!readGraph(v[6],data)) return false;
            version=v[6];
            minX=minZ=Float.MAX_VALUE;
            float right=-Float.MAX_VALUE,bottom=-Float.MAX_VALUE;
            for(int n=0;n<data.length;n+=10) if(data[n]!=0) {
                minX=Math.min(minX,data[n+1]);right=Math.max(right,data[n+1]);
                minZ=Math.min(minZ,data[n+2]);bottom=Math.max(bottom,data[n+2]);
            }
            sx=824/Math.max(1,right-minX);sz=151/Math.max(1,bottom-minZ);
            if(bottom==minZ) minZ-=.5f;
            if(right==minX) minX-=.5f;
            for(int i=0;i<192;i++) {
                x[i]=atX(data[10*i+1]);y[i]=atY(data[10*i+2]);
            }
        }
        for(int i=1;i<=9;i++) if(previous[i]!=v[i]) {
            previous[i]=v[i];revision++;
        }
        return true;
    }
    synchronized int prepare(int[] v,Bitmap b,int old) {
        v[18]=0;
        if(!layout(v)) return old;
        if(old!=revision) {
            paint(new Canvas(b),v);
            DdsRenderer.texture(21,b);
        }
        v[16]=Math.round(atX(v[10]));v[17]=Math.round(atY(v[11]));
        if(v[16]>=30 && v[16]<=930 && v[17]>=30 && v[17]<=220) v[18]=1;
        return revision;
    }
    synchronized void backup(Canvas c,int[] v) {
        if(!layout(v)) return;
        paint(c,v);
        icon(c,heads[v[5]],atX(v[10]),atY(v[11])-20,51);
    }
    synchronized void pressBounds(int item,RectF r) {
        if(item==12) r.set(11,604,240,704);
        else if(item>=16 && item<208) {
            int i=item-16;
            r.set(x[i]-31,y[i]-31,x[i]+31,y[i]+31);
        } else if(item>=0 && item<9) {
            float cx=centers[item],cy=row(item);
            r.set(cx-65,cy-65,cx+65,cy+65);
        } else for(int i=0;i<actions.length;i++)
            if(actions[i]==item) r.set(edges[i]+5,604,edges[i+1]-5,704);
    }
    synchronized int hit(int[] v,float px,float py) {
        if(v[8]==1 || v[19]!=0 || version!=v[6]) return -1;
        // Only the displayed strip can accept a buffered tap while
        // the stock animation is opening (2) or closing (3).
        if(v[8]!=0 && py<592) return -1;
        if(v[7]!=0) return py>=592 && px<245?12:-1;
        if(py>=592) {
            if(v[9]!=0) return px<245?12:-1;
            for(int i=0;i<actions.length;i++)
                if(px>=edges[i] && px<edges[i+1]) return actions[i];
            return -1;
        }
        for(int i=0;i<9;i++) if((v[2]&(1<<i))!=0 && Math.hypot(px-centers[i],py-row(i))<74) return i;
        if(v[9]!=0 || py>246) return -1;
        int id=-1;
        double radius=36;
        for(int i=0;i<192;i++) if(stop(i)) {
            double d=Math.hypot(px-x[i],py-y[i]);
            if(d<radius) {radius=d;id=16+i;}
        }
        return id;
    }
    private void fill(int color) { p.setShader(null);p.setColor(color); }
    private void panel(Canvas c,int l,int t,int r,int b,int radius,int...colors) {
        fill(colors[0]);
        if(colors.length>1) p.setShader(TitleView.gloss(t,b,colors));
        c.drawRoundRect(l,t,r,b,radius,radius,p);
        fill(Color.WHITE);
    }
    private void line(Canvas c,float ax,float ay,float bx,float by,int width,int color) {
        fill(color);p.setStrokeWidth(width);p.setStrokeCap(Paint.Cap.ROUND);
        c.drawLine(ax,ay,bx,by,p);
    }
    private void icon(Canvas c,Bitmap b,float cx,float cy,float w) {
        fill(Color.WHITE);
        float r=w/2,h=r*b.getHeight()/b.getWidth();
        c.drawBitmap(b,null,new RectF(cx-r,cy-h,cx+r,cy+h),p);
    }
    private void label(Canvas c,String s,float cx,float cy,float h,int style) {
        float width=0;
        for(char ch:s.toCharArray()) width+=letters.get(ch).step*h/64;
        float left=cx-width/2;
        for(char ch:s.toCharArray()) {
            CourseScreen.Letter l=letters.get(ch);
            Bitmap b=l.variants[style];
            float w=h*b.getWidth()/b.getHeight();
            icon(c,b,left+l.offset*h/64+w/2,cy,w);
            left+=l.step*h/64;
        }
    }
    private void route(Canvas c) {
        panel(c,20,12,940,242,46,0xffbfc0c7,0xffffffff);
        panel(c,26,18,934,236,40,0xff999aa5,0xffe0dfe3);
        panel(c,30,23,930,232,36,0xffffffff,0xffeeedf1,0xffdedde3);
        for(int pass=0;pass<2;pass++) for(int i=0;i<192;i++) {
            for(int k=3;k<9;k++) {
                int j=data[i*10+k]-1;
                if(j>=0 && j<192 && data[j*10]!=0)
                    line(c,x[i],y[i]+(pass==0?2:0),x[j],y[j]+(pass==0?2:0),pass==0?9:5,pass==0?0xfffefeff:0xff75575b);
            }
        }
        for(int i=0;i<192;i++) if(stop(i)) {
            int n=data[10*i],kind=(n>>8)&255,flags=data[10*i+9];
            float a=x[i],b=y[i];
            int symbol=kind=='C'?14:kind=='T'?15:kind=='G'?16:kind=='W'?17:kind=='A'?18:
                kind=='K'?19:kind=='S'?20:kind=='X'?23:-1;
            if(symbol>=0) icon(c,symbols[symbol],a,b,kind=='S'?32:41);
            else {
                fill(0xff65464a);c.drawCircle(a,b,15,p);
                fill((flags&0x30)!=0?0xff4697ef:Color.WHITE);c.drawCircle(a,b,10,p);
                fill(0x90ffffff);c.drawCircle(a-3,b-4,4,p);
            }
            if((flags&7)!=0) for(int j=0;j<3;j++) {
                fill(0xff846123);c.drawCircle(a-11+11*j,b+23,5,p);
                fill((flags&(1<<j))!=0?0xffffd238:0xfffaf8ed);c.drawCircle(a-11+11*j,b+23,3.6f,p);
            }
        }
    }
    private void medal(Canvas c,int i,boolean available,boolean selected) {
        int cx=centers[i],cy=(int)row(i);
        c.save();c.translate(cx,cy);
        if(selected) {
            fill(0xfffda014);c.drawCircle(0,1,79,p);
            fill(0xffffed79);c.drawCircle(0,0,75,p);
        }
        fill(0x33000024);c.drawCircle(0,6,70,p);
        fill(Color.WHITE);c.drawCircle(0,0,70,p);
        p.setShader(TitleView.gloss(-66,66,0xffb8b7c2,0xffe4e3e9,0xffffffff));
        c.drawCircle(0,0,66,p);
        fill(available?0xff434d7d:0xfff7f7fa);c.drawCircle(0,0,61,p);
        if(available) {
            Path clip=new Path();clip.addCircle(0,0,59,Path.Direction.CW);
            c.save();c.clipPath(clip);
            Bitmap bg=scenery[i];
            int mid=bg.getWidth()/2,w=bg.getHeight()*3/4;
            c.drawBitmap(bg,new Rect(mid-w,0,mid+w,bg.getHeight()),new RectF(-60,-61,60,19),p);
            panel(c,-61,13,61,62,0,0xff686d98,0xff323967);
            c.restore();
        }
        if(!available) c.saveLayerAlpha(-62,-62,62,62,52);
        label(c,"W"+(i+1),0,available?32:0,available?43:45,0);
        if(!available)c.restore();
        c.restore();
    }
    // Use the same edges for the four controls and their touch regions.
    private static final int[] edges={0,164,397,630,794};
    private static final int[] actions={9,13,10,11};
    private static final int[] captions={23,26,24,25};
    private void control(Canvas c,int left,int right,int caption,int action) {
        panel(c,left+5,604,right-5,704,19,0xff454252,0xff242334);
        int cx=left+34;
        if(action==9 || action==13) icon(c,symbols[action==9?5:6],cx,654,49);
        else {
            // Match the PictureFont key caps with the handheld face labels.
            fill(0xff161a27); c.drawCircle(cx,655,23,p);
            p.setShader(TitleView.gloss(634,674,0xffffffff,0xfff7fafc,0xffa4b5c8));
            c.drawCircle(cx,654,20,p);
            fill(0xff202a38);
            p.setTypeface(Typeface.DEFAULT_BOLD);
            p.setTextSize(29); p.setTextAlign(Paint.Align.CENTER);
            c.drawText(action==10?"Y":"X",cx,654-(p.ascent()+p.descent())/2,p);
        }
        Bitmap text=files.name(caption);
        icon(c,text,(left+right+45)/2f,654,text.getWidth()*.79f);
    }
    static int controlsPage(int[] v) {
        if(v[19]!=0) return v[19]==13 ? 14 : v[19]+6;
        return v[7]!=0 ? 15+v[7]-9 : v[9]!=0 ? 14 : 13;
    }
    synchronized void controls(Canvas c,int page) {
        if(page==13) {
            for(int i=0;i<actions.length;i++)
                control(c,edges[i],edges[i+1],captions[i],actions[i]);
        } else {
            control(c,6,245,7,page==16?10:11);
            icon(c,files.name(page==14?26:page+8),467,654,(page==15 || page==17)?115:215);
        }
    }
    private void paint(Canvas c,int[] v) {
        c.drawColor(0xfffaf9fc);
        for(int i=-720;i<960;i+=25) line(c,i,720,i+720,0,9,0xffefedf2);
        route(c);
        for(int i=1;i<9;i++) {
            boolean open=(v[2]&(3<<(i-1)))==(3<<(i-1));
            line(c,centers[i-1],row(i-1),centers[i],row(i),29,open?0xfff1b333:0xffdbd9df);
            line(c,centers[i-1],row(i-1),centers[i],row(i),19,open?0xffffdb5a:0xffe6e5ea);
        }
        for(int i=0;i<9;i++) medal(c,i,(v[2]&(1<<i))!=0,v[4]==i);
        int active=v[1]-1;
        icon(c,heads[v[5]],centers[active]-49,row(active)-42,53);
        panel(c,0,588,960,720,0,0xffa6a6b2,0xffffffff);
        panel(c,799,604,954,704,19,0xff57473a,0xff251b18);
        icon(c,star,831,654,48);
        label(c,"×"+v[3],902,654,v[3]>=100?31:39,2);
    }
}
