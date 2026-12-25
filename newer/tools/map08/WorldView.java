package com.wither.nsmbw;
import android.graphics.*;
import java.io.*;
import java.util.*;
import org.json.*;

final class WorldView {
    private final FileView files;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final WiiLayout.Font font;
    private final Map<Integer,WiiLayout.Image> pages=new HashMap<>();
    private final Map<Character,Bitmap> letters=new HashMap<>();
    private final JSONArray names,graphs;
    WorldView(File root,FileView f) throws IOException {
        files=f;makeButtons();
        font=new WiiLayout.Font(new File(root,"files/US/EngUS/Font/mj2d01_marioFont_64_IA4.brfnt"));
        try {
            JSONArray json=new JSONArray(new String(java.nio.file.Files.readAllBytes(new File(root.getParentFile(),"lower/maps.json").toPath()),"UTF-8"));
            names=json.getJSONArray(0);graphs=json.getJSONArray(1);
        }catch(JSONException bad){throw new IOException(bad);}
    }
    private void label(Canvas c,String text,float x,float y,float size){
        size=Math.min(size,510f/Math.max(1,text.length()));
        x-=text.length()*size*.47f;
        for(char ch:text.toCharArray()){
            Bitmap glyph=letters.get(ch);
            if(glyph==null)try{
                glyph=new CourseScreen.Letter(font,ch,pages).variants[0];
                letters.put(ch,glyph);
            }catch(RuntimeException missing){}
            if(glyph!=null)c.drawBitmap(glyph,null,new RectF(x,y-size/2,x+size*.96f,y+size/2),p);
            x+=size*.94f;
        }
    }
    private void plate(Canvas c,float x,float y,float w,float h,int color){
        p.setColor(0x38224965);c.drawRoundRect(x,y+7,x+w,y+h+7,30,30,p);
        p.setColor(0xff8cbeff);c.drawRoundRect(x,y,x+w,y+h,30,30,p);
        p.setColor(color);c.drawRoundRect(x+5,y+5,x+w-5,y+h-5,26,26,p);
    }
    private void paint(Canvas c,int[] v) {
        int id=v[6],world=id>>8;
        if(world<1||world>=names.length()){world=1;id=256;}
        String[] row=names.optString(world).split("[|]");
        NewerTheme.background(c);
        NewerTheme.panel(c,24,24,912,104,false,false);
        label(c,row[0],202,77,62);
        int no=id&255;
        if(no>0&&no<row.length)label(c,row[no],636,77,55);
        plate(c,24,153,912,421,0xff163773);
        JSONArray graph=active;
        if(graph==null){label(c,row[0],480,360,70);return;}
        JSONArray edges=graph.optJSONArray(2),stops=graph.optJSONArray(3);
        p.setStrokeCap(Paint.Cap.ROUND);
        for(int pass=0;pass<2;pass++){
            p.setColor(pass==0?0xff071d47:0xffffd865);p.setStrokeWidth(pass==0?20:12);
            for(int i=0;i<edges.length();i++){
                JSONArray line=edges.optJSONArray(i);
                c.drawLine(line.optInt(0),line.optInt(1),line.optInt(2),line.optInt(3),p);
            }
        }

        for(int i=0;i<stops.length();i++){
            JSONArray n=stops.optJSONArray(i);
            int x=n.optInt(0),y=n.optInt(1),num=n.optInt(4);
            boolean here=n.optInt(2)==id;
            if(here){
                p.setColor(0xff080f2f);c.drawCircle(x,y,33,p);
                p.setShader(TitleView.gloss(y-29,y+29,0xfffff799,0xffffcb13,0xffff9300));
                c.drawCircle(x,y,30,p);
                p.setShader(TitleView.gloss(y-23,y+23,0xffff5d48,0xffde1525,0xff9e0b23));
                c.drawCircle(x,y,23,p);p.setShader(null);
                if(num<20)label(c,""+num,x,y,32);
                continue;
            }
            p.setColor(0xff234969);c.drawCircle(x,y,26,p);
            p.setColor(Color.WHITE);c.drawCircle(x,y,23,p);
            p.setColor(num>=20?0xffffab2b:0xff359dd5);c.drawCircle(x,y,19,p);
            if(num<20)label(c,""+num,x,y,32);
        }
    }
    // Route geometry is static. Only the GL marker moves each frame.
    private JSONArray active;
    private int shown,revision;
    private void locate(int[] v){
        int hint=v[6], x=v[10],y=v[11];
        double best=Double.MAX_VALUE;
        JSONArray selected=null;
        int id=0;
        for(int i=0;i<graphs.length();i++){
            JSONArray g=graphs.optJSONArray(i),stops=g.optJSONArray(3);
            for(int k=0;k<stops.length();k++){
                JSONArray n=stops.optJSONArray(k);
                int candidate=n.optInt(2);
                double dist=Math.hypot(x-n.optInt(5),y-n.optInt(6));
                double score=dist;
                if((candidate>>8)==(hint>>8) && dist<180)score-=45;
                if(g==active)score-=70;
                if(dist<8)score-=200; if(hint==candidate && dist<12)score-=500;
                if(score<best){best=score;selected=g;id=candidate;}
            }
        }
        if(selected==null)return;
        if(active!=selected || shown!=id){active=selected;shown=id;revision++;}
        v[6]=shown;
        JSONArray bounds=active.optJSONArray(4);
        float nx=(x-bounds.optInt(0))/(float)Math.max(1,bounds.optInt(2)-bounds.optInt(0));
        float ny=(y-bounds.optInt(1))/(float)Math.max(1,bounds.optInt(3)-bounds.optInt(1));
        v[16]=Math.max(58,Math.min(902,Math.round(74+812*nx)));
        v[17]=Math.max(203,Math.min(550,Math.round(203+315*ny)));
        v[18]=1;
    }
    synchronized int prepare(int[] v,Bitmap b,int old){
        locate(v);
        if(old!=revision){paint(new Canvas(b),v);DdsRenderer.texture(21,b);}
        return revision;
    }
    synchronized void backup(Canvas c,int[] v){
        int[] cp=v.clone();locate(cp);paint(c,cp);
        if(cp[18]!=0)c.drawBitmap(files.faces[cp[5]&3],null,new RectF(cp[16]-30,cp[17]-80,cp[16]+30,cp[17]-20),p);
    }
    static int controlsPage(int[] v){return 13;}
    int hit(int[] v,float x,float y){return y<602||y>702||x<30||x>930?-1:x<480?9:11;}
    void pressBounds(int item,RectF box){int x=item==9?30:498;box.set(x,603,x+432,701);}
    private final Bitmap[] pressed=new Bitmap[2];
    private void control(Canvas c,int i,int x,int y,boolean active) {
        NewerTheme.choice(c,x,y,432,98,active);
        Bitmap title=files.name(i==0?23:25);
        c.drawBitmap(title,x+258-title.getWidth()/2,y+1,active?p:normal);
        p.setColor(0xff071833);c.drawCircle(x+131,y+50,30,p);
        p.setShader(TitleView.gloss(y+23,y+75,0xffffffff,0xffc7deff));
        c.drawCircle(x+131,y+48,26,p);p.setShader(null);
        p.setColor(0xff213448);p.setStrokeWidth(8);p.setStrokeCap(Paint.Cap.ROUND);
        c.drawLine(x+118,y+48,x+144,y+48,p);
        if(i==0)c.drawLine(x+131,y+35,x+131,y+61,p);
    }
    private final Paint normal=NewerTheme.silver();
    Bitmap pressArt(int item){return item==9?pressed[0]:item==11?pressed[1]:null;}
    private void makeButtons(){
        for(int i=0;i<2;i++){
            pressed[i]=Bitmap.createBitmap(456,122,Bitmap.Config.ARGB_8888);
            control(new Canvas(pressed[i]),i,12,12,true);
        }
    }
    void controls(Canvas c,int page){
        for(int i=0;i<2;i++)control(c,i,i==0?30:498,603,false);
    }
}
