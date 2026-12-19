package com.wither.nsmbw;

import java.io.*;
import java.nio.*;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.util.*;

// Read the player's U8 layout archives and RFNT sheets. All offsets are
// relative to their own container, all GX texels are in tiled order.
final class WiiLayout {
    static ByteBuffer load(File path) throws IOException {
        if (!path.isFile() || path.length()>8*1024*1024) throw new IOException(path.getName());
        return ByteBuffer.wrap(Files.readAllBytes(path.toPath()));
    }
    static ByteBuffer slice(ByteBuffer b,int offset,int length) {
        return b.duplicate().position(offset).limit(Math.addExact(offset,length)).slice();
    }
    static Map<String,ByteBuffer> archive(File path) throws IOException {
        ByteBuffer b=load(path);
        if (b.getInt(0)!=0x55aa382d) throw new IOException("Not U8");
        int table=b.getInt(4), count=b.getInt(table+8);
        if (count<1 || count>4096) throw new IOException("Bad U8 table");
        Map<String,ByteBuffer> out=new HashMap<>();
        for (int i=1;i<count;i++) {
            int at=table+12*i, name=b.getInt(at);
            if ((name>>>24)!=0) continue;
            int start=table+count*12+name, end=start;
            while (b.get(end)!=0) end++;
            String key=new String(b.array(),start,end-start,StandardCharsets.US_ASCII);
            if (key.endsWith("_tex.bin.LZ") || key.endsWith(".tpl") || key.matches("course[1-4][.]bin")) out.put(key,slice(b,b.getInt(at+4),b.getInt(at+8)));
        }
        return out;
    }
    static int u16(ByteBuffer b,int at) { return b.getShort(at)&65535; }
    static final class Image {
        final int w,h;
        final int[] pixels;
        Image(ByteBuffer b,int ptr,int w,int h,int format) {
            if (w<=0 || h<=0 || w>2048 || h>2048) throw new IllegalArgumentException("GX dimensions");
            this.w=w; this.h=h;
            pixels=new int[w*h];
            int block=format==2 || format==0?8:4, rows=format==0?8:4;
            for (int y=0;y<h;y+=rows) for (int x=0;x<w;x+=block) {
                for (int j=0;j<rows;j++) for (int i=0;i<block;i++) {
                    if (x+i>=w || y+j>=h) continue;
                    int n=j*block+i, color;
                    if (format==0) { // I4 mask in the message font
                        int a=(b.get(ptr+n/2) >> ((n&1)==0?4:0)) & 15;
                        color=(a*17<<24)|0xffffff;
                    } else if (format==2) { // IA4
                        int q=b.get(ptr+n)&255;
                        color=((q>>4)*17<<24) | (q&15)*0x111111;
                    } else if (format==3) { // IA8, alpha then intensity
                        int q=u16(b,ptr+2*n);
                        color=((q>>8)<<24) | (q&255)*0x010101;
                    } else if (format==4) { // RGB565
                        int q=u16(b,ptr+2*n);
                        color=0xff000000 | ((q>>11)*255/31<<16) | (((q>>5)&63)*255/63<<8) | (q&31)*255/31;
                    } else if (format==5) { // RGB5A3
                        int q=u16(b,ptr+2*n);
                        if (q>=32768) {
                            int r=q>>10&31,g=q>>5&31,blue=q&31;
                            color=0xff000000 | (r*255/31<<16) | (g*255/31<<8) | blue*255/31;
                        } else color=((q>>12)*255/7<<24) | ((q>>8&15)*17<<16) |
                                    ((q>>4&15)*17<<8) | (q&15)*17;
                    } else if (format==6) { // RGBA8, AR plane then GB
                        color=(u16(b,ptr+2*n)<<16)|u16(b,ptr+32+2*n);
                    } else throw new IllegalArgumentException("GX "+format);
                    pixels[(y+j)*w+x+i]=color;
                }
                ptr+=format==6?64:32;
            }
        }
    }
    // LZ11 compressed 1024x256 RGB5A3 tile atlas.
    static Image terrain(File arc) throws IOException {
        ByteBuffer b=archive(arc).get("Pa1_nohara_tex.bin.LZ");
        if(b==null || b.getInt()!=0x11000008) throw new IOException("Grassland atlas");
        byte[] out=new byte[524288];
        for(int n=0;n<out.length;) {
            int flags=b.get()&255;
            for(int mask=128;mask!=0 && n<out.length;mask>>=1) {
                if((flags&mask)==0) { out[n++]=b.get(); continue; }
                int a=b.get()&255,len=a>>4;
                if(len<2) {
                    int q=a&15;
                    if(len==1) q=q*256+(b.get()&255);
                    a=b.get()&255;
                    len=q*16+(a>>4)+(len==0?17:273);
                } else len++;
                int d=(a&15)*256+(b.get()&255)+1;
                if(d>n || len>out.length-n) throw new IOException("Invalid LZ11");
                for(int i=0;i<len;i++,n++) out[n]=out[n-d];
            }
        }
        return new Image(ByteBuffer.wrap(out),0,1024,256,5);
    }
    static Image tpl(ByteBuffer b) {
        if (b==null || b.getInt(0)!=0x0020af30) throw new IllegalArgumentException("Missing TPL");
        int h=b.getInt(b.getInt(8));
        return new Image(b,b.getInt(h+8),u16(b,h+2),u16(b,h),b.getInt(h+4));
    }
    static final class Font {
        final ByteBuffer b;
        final int cw,ch,cols,rows,sheet,bytes,sw,sh,format,widths;
        Font(File file) throws IOException {
            b=load(file);
            if (b.getInt(0)!=0x52464e54) throw new IOException("Not RFNT");
            int a=b.getInt(32);
            cw=b.get(a)&255; ch=b.get(a+1)&255;
            bytes=b.getInt(a+4); format=u16(b,a+10);
            cols=u16(b,a+12); rows=u16(b,a+14);
            sw=u16(b,a+16); sh=u16(b,a+18); sheet=b.getInt(a+20);
            widths=b.getInt(36);
        }
        int index(char c) {
            int p=b.getInt(40);
            for (int guard=0;p!=0 && guard<128;guard++,p=b.getInt(p+8)) {
                int lo=u16(b,p);
                if (c<lo || c>u16(b,p+2)) continue;
                int kind=u16(b,p+4);
                if (kind==0) return u16(b,p+12)+c-lo;
                if (kind==1) return u16(b,p+12+2*(c-lo));
                if (kind==2) for (int i=0;i<u16(b,p+12);i++)
                    if (u16(b,p+14+4*i)==c) return u16(b,p+16+4*i);
            }
            throw new IllegalArgumentException("Missing glyph "+c);
        }
        int metric(int id) {
            int p=widths;
            for(int guard=0;p!=0 && guard<128;guard++,p=b.getInt(p+4))
                if (id>=u16(b,p) && id<=u16(b,p+2)) return p+8+3*(id-u16(b,p));
            return 25;
        }
        Image page(int i) { return new Image(b,sheet+bytes*i,sw,sh,format); }
    }
}
