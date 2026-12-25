package com.wither.nsmbw;

import android.graphics.*;
import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

// Lower-screen controls only. The game owns navigation and save operations.
final class FileView {
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final Bitmap[] names=new Bitmap[39];
    private static boolean heading(int i) { return i==10 || i==11 || i==12 || i==16 || i==21; }
    private final Bitmap[] numbers=new Bitmap[4];
    final Bitmap[] faces;
    private final RectF bounds=new RectF();
    private static final int[] X={166,480,794,246,714,168,792,480};
    private static final int[] Y={229,229,229,443,443,621,621,621};
    private static final int[] W={282,282,282,426,426,262,262,230};
    private static final int[] H={184,184,184,136,136,86,86,86};
    private static Bitmap bitmap(int w,int h) { return Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888); }

    private static Map<Character,Bitmap> menuGlyphs(File file) {
        Map<Character,Bitmap> glyphs=new HashMap<>();
        if(!file.isFile()) return glyphs;
        try {
            java.nio.ByteBuffer b=WiiLayout.load(file);
            if(b.getInt()!=0x44445331 || b.remaining()%(96*96+2)!=0 || b.remaining()>(96*96+2)*112) return glyphs;
            int[] data=new int[96*96];
            while(b.hasRemaining()) {
                char ch=b.getChar();
                for(int i=0;i<data.length;i++) data[i]=(b.get()<<24)|0xffffff;
                glyphs.put(ch,Bitmap.createBitmap(data,96,96,Bitmap.Config.ARGB_8888));
            }
        } catch(IOException | RuntimeException ex) {
            android.util.Log.w("CourseScreen","Using message font",ex);
        }
        return glyphs;
    }

    static Bitmap[] loadFaces(Map<String,java.nio.ByteBuffer> hud) {
        String[] keys={"im_marioIcon_01","im_luijiIcon_01","im_kinopioIcon_Yellow_01","im_kinopioIcon_Blue_01"};
        Bitmap[] out=new Bitmap[4];
        for(int i=0;i<4;i++) {
            WiiLayout.Image img=WiiLayout.tpl(hud.get(keys[i]+".tpl"));
            out[i]=Bitmap.createBitmap(img.pixels,img.w,img.h,Bitmap.Config.ARGB_8888);
        }
        return out;
    }
    FileView(File root) throws IOException {
        File dir=new File(root,"files/US/EngUS/Font");
        WiiLayout.Font cn=new WiiLayout.Font(new File(dir,"mj2d00_MessageFont_32_I4.brfnt"));
        WiiLayout.Font latin=new WiiLayout.Font(new File(dir,"mj2d01_marioFont_64_IA4.brfnt"));
        Map<Integer,WiiLayout.Image> pages=new HashMap<>(),digits=new HashMap<>();
        Map<Character,Bitmap> large=menuGlyphs(new File(root.getParentFile(),"ui.ddsfont"));
        Map<String,java.nio.ByteBuffer> hud=WiiLayout.archive(new File(root,"files/Layout/gameScene/gameScene.arc"));
        faces=loadFaces(hud);
        for(int i=0;i<4;i++) {
            numbers[i]=new CourseScreen.Letter(latin,(char)('1'+i),digits).variants[2];
        }
        String[] labels={"存档","存档","存档","自由模式","金币对战","删除","复制","返回","","","文件选择","人数选择","角色选择","马力欧","重新开始","开始游戏","准备完成","人","路易吉","黄奇诺比奥","蓝奇诺比奥","等待加入","加入","菜单","查看地图","物品","世界选择","触摸屏幕或按","开始","返回","确定","藏宝影片","奇诺比奥之家","大炮挑战","翻牌配对","无敌星","向上进门","倾斜瞄准","靠近宝箱"};
        for(int i=0;i<labels.length;i++) {
            int h=i>=27?72:(i==19 || i==20)?40:i<3?64:i<5?54:heading(i)?62:i==8?42:48;
            Bitmap fill=bitmap(i>=27?labels[i].length()*65+20:i<3?218:i<5?240:heading(i)?265:labels[i].length()>2?218:120,88);
            Canvas f=new Canvas(fill);
            float left=i<3?20:fill.getWidth()/2f-labels[i].length()*h*.45f;
            boolean hd=!labels[i].isEmpty();
            for(char ch:labels[i].toCharArray()) hd&=large.containsKey(ch);
            for(char ch:labels[i].toCharArray()) {
                Bitmap glyph;
                try { glyph=hd?large.get(ch):new CourseScreen.Letter(cn,ch,pages).variants[0]; }
                catch(IllegalArgumentException absent) {
                    glyph=bitmap(96,96);
                    Paint fallback=new Paint(Paint.ANTI_ALIAS_FLAG);
                    fallback.setTextSize(86); fallback.setColor(Color.WHITE);
                    new Canvas(glyph).drawText(String.valueOf(ch),5,80,fallback);
                }
                f.drawBitmap(glyph,null,new RectF(left,44-h/2f,left+h*.92f,44+h/2f),p);
                left+=h*.9f;
            }
            names[i]=bitmap(fill.getWidth(),96);
            Canvas c=new Canvas(names[i]);
            // The CN IA4 sheet stores the white glyph in intensity.
            // Alpha includes its baked black outline, so do not dilate alpha.
            int w=fill.getWidth(), high=fill.getHeight();
            int[] pixels=new int[w*high], thick=new int[w*high];
            fill.getPixels(pixels,0,w,0,0,w,high);
            for(int y=1;y<high-1;y++) for(int x=1;x<w-1;x++) {
                int at=y*w+x,a=0;
                if(hd) a=pixels[at]>>>24;
                else for(int d=-1;d<=1;d++) for(int j=-1;j<=1;j++)
                    a=Math.max(a,pixels[at+d*w+j]&255);
                float t=Math.max(0,Math.min(1,(y-44f+h*.32f)/(h*.64f)));
                int color=i>=27 || i<5 || (i>=10 && i<=22) ? 0xff0000 | ((int)(249-107*t)<<8) | (int)(82*(1-t)) : 0xffffff;
                thick[at]=((hd?a:Math.min(255,a*5/4))<<24)|color;
            }
            fill.setPixels(thick,0,w,0,0,w,high);
            Bitmap mask=fill.extractAlpha();
            p.setColor(0xff100d0a);
            for(int t=0;t<20;t++) {
                double a=t*Math.PI/10;
                float r=i>=27?6:i<3 || heading(i)?5:4;
                c.drawBitmap(mask,(float)Math.cos(a)*r,5+(float)Math.sin(a)*r,p);
            }
            p.setColor(Color.WHITE);
            c.drawBitmap(fill,0,4,p);
            if(i<3) {
                Bitmap n=new CourseScreen.Letter(latin,(char)('1'+i),digits).variants[2];
                float digitWidth=n.getWidth()*1.33f;
                c.drawBitmap(n,null,new RectF(173-digitWidth/2,5,173+digitWidth/2,91),p);
            }
        }
    }

    // E1 indices, center and half extents. The same rectangles drive GL, Canvas and touch.
    private static final int[][] COUNT={{0,480,213,319,83},{1,193,437,122,79},{2,480,437,122,79},{3,767,437,122,79},{7,480,621,115,43}};
    private static final int[][] CAST={{0,260,219,185,87},{1,700,219,185,87},{2,260,447,185,87},{3,700,447,185,87},{7,480,621,115,43}};
    private static final int[][] READY={{1,245,359,196,92},{0,706,359,196,92}};
    private static final int[][] JOIN={{0,480,350,207,85},{7,480,621,115,43}};
    private static final int[][] WAIT={{7,480,621,115,43}};
    private static final int[][] MULTI={{1,193,349,122,79},{2,480,349,122,79},{3,767,349,122,79},{7,480,621,115,43}};
    private static int[][] options(int scene) {
        return scene==7?COUNT:scene==8?CAST:scene==9?READY:scene==11?WAIT:scene==12?JOIN:MULTI;
    }
    private void portrait(Canvas c,int index,float x,float y,float size) {
        Bitmap face=faces[index];
        float scale=size/(2*Math.max(face.getWidth(),face.getHeight()));
        float w=face.getWidth()*scale,h=face.getHeight()*scale;
        bounds.set(x-w,y-h,x+w,y+h);
        c.drawBitmap(face,null,bounds,p);
    }
    void setup(Canvas c,int scene,int cursor,long now,TitleView art) {
        c.drawBitmap(names[scene==8?12:scene==9?16:scene>=11?21:11],24,12,p);
        if(scene==11) for(int i=0;i<4;i++)
            portrait(c,i,225+i*170,361,138);
        for(int[] b:options(scene)) {
            int i=b[0],x=b[1],y=b[2],w=b[3],h=b[4];
            bounds.set(x-w,y-h,x+w,y+h);
            if(i==7) {
                p.setColor(0xb515385a);
                c.drawRoundRect(bounds,40,40,p);
                p.setColor(Color.WHITE);
                c.drawBitmap(names[7],x-60,y-48,p);
            } else {
                bounds.inset(-12,-12); bounds.bottom+=6;
                c.drawBitmap(plates[w<150?0:1],null,bounds,p);
                if(scene==8) {
                    portrait(c,i,x-94,y,96);
                    c.drawBitmap(names[i==0?13:i+17],x-54,y-48,p);
                } else if(scene==12) {
                    c.drawBitmap(names[22],x-60,y-48,p);
                } else if(scene==9) {
                    c.drawBitmap(names[i==1?14:15],x-109,y-48,p);
                } else {
                    Bitmap n=numbers[i];
                    float dw=n.getWidth()*90f/n.getHeight();
                    c.drawBitmap(n,null,new RectF(x-30-dw/2,y-45,x-30+dw/2,y+45),p);
                    c.drawBitmap(names[17],x-28,y-48,p);
                }
            }
            if(i==cursor) for(int q=0;q<4;q++) {
                float gap=5+4*(float)Math.sin(now*.005);
                c.save();
                c.scale((q&1)==0?1:-1,q<2?1:-1,x,y);
                c.drawBitmap(art.corner,x-w-gap,y-h-gap,p);
                c.restore();
            }
        }
    }
    private static final int[][] CASTLE_KEYS={
        {1,480,241,86,65},{2,480,396,86,65},{3,276,318,86,65},{4,684,318,86,65},
        {7,264,590,192,76},{0,696,590,192,76}};
    static int castleHit(float x,float y) {
        for(int[] k:CASTLE_KEYS)
            if(Math.abs(x-k[1])<=k[3] && Math.abs(y-k[2])<=k[4]) return k[0];
        return -1;
    }
    static void castleBounds(int id,RectF rect) {
        for(int[] k:CASTLE_KEYS) if(id==k[0])
            rect.set(k[1]-k[3],k[2]-k[4],k[1]+k[3],k[2]+k[4]);
    }
    private Bitmap castle;
    synchronized Bitmap castlePanel() {
        if(castle!=null) return castle;
        Bitmap panel=bitmap(960,720);
        Canvas c=new Canvas(panel);
        c.drawBitmap(names[31],480-names[31].getWidth()/2,64,p);
        Path arrow=new Path();
        arrow.moveTo(0,-24); arrow.lineTo(36,18); arrow.lineTo(-36,18); arrow.close();
        Paint key=new Paint(Paint.ANTI_ALIAS_FLAG);
        key.setStrokeJoin(Paint.Join.ROUND);
        key.setStrokeWidth(10);
        key.setStyle(Paint.Style.FILL_AND_STROKE);
        for(int[] k:CASTLE_KEYS) {
            castleBounds(k[0],bounds);
            boolean direction=k[0]>=1 && k[0]<=4;
            c.drawBitmap(plates[direction?0:1],null,bounds,p);
            if(direction) {
                c.save();
                c.translate(k[1],k[2]-6);
                c.rotate(k[0]==1?0:k[0]==2?180:k[0]==3?-90:90);
                key.setColor(0xff204969);
                c.drawPath(arrow,key);
                key.setColor(0xff49b6ff);
                key.setStyle(Paint.Style.FILL);
                c.drawPath(arrow,key);
                key.setStyle(Paint.Style.FILL_AND_STROKE);
                c.restore();
            } else {
                Bitmap label=names[k[0]==7?29:30];
                c.drawBitmap(label,k[1]-label.getWidth()/2,k[2]-48,p);
            }
        }
        castle=panel;
        return panel;
    }
    Bitmap name(int i) { return names[i]; }
    void bounds(int[] frame,int i) {
        if(frame[12]>=7) {
            frame[18]=0;
            for(int[] b:options(frame[12])) if(i==b[0]) System.arraycopy(b,1,frame,16,4);
            return;
        }
        if(i<0 || i>=X.length) i=0;
        frame[16]=X[i]; frame[17]=Y[i]; frame[18]=W[i]/2; frame[19]=H[i]/2;
    }
    void draw(Canvas c,int cursor,long now,TitleView art) {
        c.drawBitmap(names[10],24,12,p);
        for(int i=0;i<X.length;i++) {
            int x=X[i],y=Y[i],w=W[i]/2,h=H[i]/2;
            if(i<5) {
                // The selection brackets follow the native file cursor.
                bounds.set(x-w-12,y-h-12,x+w+12,y+h+18);
                c.drawBitmap(plates[i<3?0:1],null,bounds,p);
            } else {
                c.drawBitmap(footer[i-5],x-w-3,y-h-2,p);
            }
            c.drawBitmap(names[i],x-names[i].getWidth()/2+(i==5?20:i==6?-20:0),y-48,p);
            if(i==cursor) {
                float gap=5+4*(float)Math.sin(now*.005);
                for(int q=0;q<4;q++) {
                    c.save();
                    c.scale((q&1)==0?1:-1,q<2?1:-1,x,y);
                    c.drawBitmap(art.corner,x-w-gap,y-h-gap,p);
                    c.restore();
                }
            }
        }
    }
    // Pre-render only the bevel, face and key cap. The existing labels,
    // cursor brackets and input bounds use the same button centres.
    private final Bitmap[] footer={footerButton(5),footerButton(6),footerButton(7)};
    private static Bitmap footerButton(int i) {
        int w=W[i],h=H[i],r=h/2;
        Bitmap out=bitmap(w+6,h+12);
        Canvas c=new Canvas(out);
        Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG);
        c.translate(3,2);
        ink.setColor(0x5010275a);
        c.drawRoundRect(-2,6,w+2,h+9,r,r,ink);
        ink.setColor(0xff071b40);
        c.drawRoundRect(-2,-1,w+2,h+5,r+2,r+2,ink);
        ink.setShader(TitleView.gloss(0,h,0xffdef5ff,0xff78baff,0xff315998));
        c.drawRoundRect(0,0,w,h,r,r,ink);
        ink.setShader(TitleView.gloss(4,h-4,0xff305e9b,0xff183a71,0xff0b204a));
        c.drawRoundRect(4,4,w-4,h-4,r-4,r-4,ink);
        ink.setShader(null);
        if(i!=7) {
            int x=w/2+(i==5?-85:85);
            ink.setColor(0xff061833);
            c.drawCircle(x,r+1,27,ink);
            ink.setShader(TitleView.gloss(r-24,r+24,0xffffffff,0xfff5fbff,0xffc0dbff));
            c.drawCircle(x,r-1,24,ink);
            ink.setShader(null);
            ink.setColor(0xff162d51);
            c.drawRoundRect(x-14,r-5,x+14,r+3,3,3,ink);
            if(i==6) c.drawRoundRect(x-4,r-15,x+4,r+13,3,3,ink);
        }
        return out;
    }
    private final Bitmap[] plates={plate(282,184),plate(426,136)};
    private Bitmap plate(int w,int h) {
        Bitmap out=bitmap(w+24,h+30);
        Canvas c=new Canvas(out);
        c.translate(12,12);
        p.setShadowLayer(9,0,7,0x75001731);
        p.setColor(0xff202735);
        c.drawRoundRect(0,0,w,h,16,16,p);
        p.clearShadowLayer();
        p.setColor(Color.WHITE);
        p.setShader(TitleView.gloss(0,h,0xffffffff,0xff666875,0xff252532));
        c.drawRoundRect(0,0,w,h,16,16,p);
        p.setShader(TitleView.gloss(6,h-6,0xff343440,0xff656570,0xff181922));
        c.drawRoundRect(6,6,w-6,h-6,12,12,p);
        p.setShader(TitleView.gloss(16,h-16,0xffffffff,0xffaaaaaf));
        c.drawRoundRect(16,16,w-16,h-16,8,8,p);
        p.setShader(TitleView.gloss(24,h-24,0xffffffff,0xfff0f1f4));
        c.drawRoundRect(23,24,w-23,h-24,5,5,p);
        p.setShader(null);
        p.setColor(0xffa2a5ab);
        for(int x:new int[]{34,w-34}) for(int y:new int[]{35,h-35}) c.drawCircle(x,y,5,p);
        p.setColor(Color.WHITE);
        return out;
    }
    int hit(int scene,float x,float y) {
        if(scene>=7) {
            for(int[] b:options(scene)) if(Math.abs(x-b[1])<b[3] && Math.abs(y-b[2])<b[4]) return b[0];
            return -1;
        }
        if(scene!=4) return -1;
        for(int i=0;i<X.length;i++)
            if(Math.abs(x-X[i])<W[i]/2 && Math.abs(y-Y[i])<H[i]/2) return i;
        return -1;
    }
}
