"""Apply Newer's palette to the staged copy of the shared dual-screen UI."""
from pathlib import Path
import shutil

def apply(j, sub):
    shutil.copyfile(Path(__file__).with_name('NewerTheme.java'),j/'NewerTheme.java')
    f=j/'FileView.java'
    s=f.read_text()
    def span(start,end,replacement,after=''):
        nonlocal s
        a=s.index(start,s.index(after))
        b=s.index(end,a)
        s=s[:a]+replacement+s[b:]
    s=s.replace('i>=27 || i<5 || (i>=10 && i<=22)', 'i>=27 || i<3 || (i>=13 && i<=20 && i!=16) || i==22 || i==23 || i==25')
    s=s.replace('    FileView(File root)', '''    final Bitmap[] active=new Bitmap[3],idle=new Bitmap[3];
    FileView(File root)''')
    s=s.replace('        }\n    }\n\n    // E1 indices','''            if(i<3){
                active[i]=NewerTheme.card(names[i],true);
                idle[i]=NewerTheme.card(names[i],false);
            }
        }
    }

    // E1 indices''')
    span('        c.drawBitmap(names[10]', '        for(int i=0;i<X.length;', '''        NewerTheme.header(c,names[10]);
        NewerTheme.bottom(c);
''','    void draw(Canvas')
    span('            if(i<5) {','            } else {','''            if(i<3) {
                c.drawBitmap(i==cursor?active[i]:idle[i],x-152,y-160,p);
                continue;
''','    void draw(Canvas')
    span('        p.setShadowLayer(', '        return out;', '''        NewerTheme.panel(c,0,0,w,h,false,false);
''','    private Bitmap plate(')
    span('    void setup(', '    private static final int[][] CASTLE_KEYS', '''    private final Paint pale=NewerTheme.silver();
    private void option(Canvas c,int scene,int[] b,boolean selected) {
        int i=b[0],x=b[1],y=b[2],w=b[3],h=b[4];
        Paint label=selected?p:pale;
        if(i==7) {
            if(selected)NewerTheme.panel(c,x-w,y-h,2*w,2*h,true,true);
            else c.drawBitmap(footer[2],x-w-3,y-h-2,p);
            c.drawBitmap(names[7],x-60,y-48,p);
            return;
        }
        NewerTheme.choice(c,x-w,y-h,2*w,2*h,selected);
        if(scene==8) {
            portrait(c,i,x-97,y,96);
            c.drawBitmap(names[i==0?13:i+17],x-54,y-48,label);
        } else if(scene==12) {
            c.drawBitmap(names[22],x-60,y-48,label);
        } else if(scene==9) {
            c.drawBitmap(names[i==1?14:15],x-109,y-48,label);
        } else {
            Bitmap n=numbers[i];
            float dw=n.getWidth()*90f/n.getHeight();
            c.drawBitmap(n,null,new RectF(x-30-dw/2,y-45,x-30+dw/2,y+45),label);
            c.drawBitmap(names[17],x-28,y-48,label);
        }
    }
    // Generate only the selected button's footprint. Both renderers use
    // the same options table for geometry, including outgoing transitions.
    void uploadChoices(int scene) {
        for(int[] b:options(scene)) {
            Bitmap image=bitmap(2*b[3]+24,2*b[4]+24);
            Canvas c=new Canvas(image);
            c.translate(image.getWidth()/2-b[1],image.getHeight()/2-b[2]);
            option(c,scene,b,true);
            DdsRenderer.choice(scene,b[0],image,b[1],b[2]);
            image.recycle();
        }
    }
    void setup(Canvas c,int scene,int cursor,long now,TitleView art) {
        NewerTheme.header(c,names[scene==8?12:scene==9?16:scene>=11?21:11]);
        NewerTheme.bottom(c);
        if(scene==11) for(int i=0;i<4;i++)
            portrait(c,i,225+i*170,361,138);
        for(int[] b:options(scene)) option(c,scene,b,b[0]==cursor);
    }
''')
    assert 'active[i]=NewerTheme' in s
    f.write_text(s)

    f=j/'TitleView.java'
    s=f.read_text().replace('0xff7dcbfa,0xffb7ebff,0xff54c4ed','0xff081b50,0xff1c489c,0xff326bce').replace('0x28ffffff','0x16000d50')
    span('        ink.setShader(gloss(0,720,0xffe6f5ff','        ink.setColor(Color.WHITE);','''        NewerTheme.background(c);
        ink.setAlpha(22);
''','    void backdrop(')
    s=s.replace('ink.setAlpha(22);\n        ink.setColor(Color.WHITE);','ink.setColor(Color.WHITE);\n        ink.setAlpha(22);')
    s=s.replace('    }\n    static int delta(', '        ink.setAlpha(255);\n    }\n    static int delta(')
    f.write_text(s)

    fx=j/'HudEffects.java'
    sub(fx,'slotX=775*1.25f,slotY=417*1.25f','slotX=777*1.25f,slotY=420*1.25f')
    sub(fx,'w=157.5f','w=142.5f')
    sub(fx,'w=76+81.5f*s','w=76+66.5f*s')
    sub(fx,'4*hop*(1-hop)*22','4*hop*(1-hop)*15')
    f=j/'CourseScreen.java'
    # Slot 13 carries the startup fade only outside gameplay. The effects
    # layer may own the sprite but should not suppress the occupied frame.
    sub(f,'state[16]=visibleReserve();','state[13]=v[13]; state[16]=visibleReserve();')
    s=f.read_text()
    s=s.replace('DdsRenderer.texture(4,menu);','''DdsRenderer.texture(4,menu);
        for(int i=0;i<3;i++)DdsRenderer.texture(107+i,files.active[i]);
        DdsRenderer.texture(110,Panel.filledSlot());''')
    span('        static void plate(Canvas','            return bitmap;', '''        static Bitmap filledSlot() {
            Bitmap slot=NewerTheme.reserve();
            Canvas c=new Canvas(slot);
            c.translate(-625,-335);
            select(c,new Paint(Paint.ANTI_ALIAS_FLAG));
            return slot;
        }
        static void select(Canvas c,Paint p) {
            NewerTheme.select(c,p);
            p.setFilterBitmap(true);
            drawLabel(c,"SELECT",778,503,34,0,new RectF(),p);
        }
        private Bitmap highlightedSlot;
        static Bitmap surface() {
            Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
            Bitmap bitmap=Bitmap.createBitmap(960,720,Bitmap.Config.ARGB_8888);
            Canvas c=new Canvas(bitmap);
            NewerTheme.hud(c,p);
            select(c,p);
''','// Cache the static surfaces.')
    s=s.replace('if(visibleReserve()>=1 && v[13]<=6) image(c,art.reserve[v[13]-1],775,417,126);','''if(v[13]>=1 && v[13]<=6) {
                if(highlightedSlot==null) highlightedSlot=filledSlot();
                c.drawBitmap(highlightedSlot,625,335,p);
                if(visibleReserve()>=1) image(c,art.reserve[v[13]-1],777,420,114);
            }''')
    f.write_text(s)

    sub(j/'DdsRenderer.java','    static void texture(int id,Bitmap b)', '''    static void choice(int page,int item,Bitmap b,int x,int y) {
        // Reuse the two glyph metrics for the button centre. Avoid duplicating
        // the Java layout table in the native renderer.
        upload(111+(page-7)*8+item,b,x,y);
    }
    static void texture(int id,Bitmap b)''')
    sub(f,'DdsRenderer.texture(15+scene-7,menu);','''DdsRenderer.texture(15+scene-7,menu);
            files.uploadChoices(scene);''')
    sub(f,'fx.press(highlightBox,19);','fx.press(highlightBox,19,world.pressArt(next[21]));')
    sub(f,'fx.press(highlightBox,radius);','fx.press(highlightBox,radius,v[12]==13 && world!=null?world.pressArt(target):null);')
    sub(fx,'void press(RectF bounds,float round) {','''private Bitmap pressedArt;
    void press(RectF bounds,float round,Bitmap art) {
        pressedArt=art;''')
    sub(fx,'        ink.setColor(0xffffdd66); ink.setAlpha((int)(75*k));','''        if(pressedArt!=null) {
            ink.setAlpha((int)(255*Math.min(1,k*2)));
            c.drawBitmap(pressedArt,button.left-12,button.top-12,ink);
            ink.setAlpha(255);c.restore();
            if(released!=0)lower.postInvalidateOnAnimation();
            return;
        }
        ink.setColor(0xffffdd66); ink.setAlpha((int)(75*k));''')
