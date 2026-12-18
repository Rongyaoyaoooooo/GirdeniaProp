package com.wither.nsmbw;

import java.io.*;
import java.nio.ByteBuffer;
import java.util.*;

// Project the E1 entrance graph onto one track. Each main segment has
// a length in stage units. Detours interpolate between the two pipe mouths.
final class CourseRoute {
    static final class Zone {
        int area,id,x,y,w,h,goal=-1;
        List<Door> doors=new ArrayList<>();
        int a,b;
        double low,high;
        boolean mapped,vertical;
        void assign(int start,int end,double from,double to) {
            a=start; b=end; low=from; high=to; mapped=true;
        }
        double at(int pos) {
            if (a==b) return low;
            double t=Math.max(0,Math.min(1,(double)(pos-a)/(b-a)));
            return low+t*(high-low);
        }
    }
    static final class Door {
        Zone zone;
        int id,to,x,y,type;
        int axis() { return zone.vertical ? y : x; }
        boolean exit;
        Door target;
    }
    final List<Zone> zones=new ArrayList<>();
    final Map<Integer,Door> entrances=new LinkedHashMap<>();
    double total;
    static int u8(ByteBuffer b,int p) { return b.get(p)&255; }
    static int u16(ByteBuffer b,int p) { return b.getShort(p)&65535; }
    static ByteBuffer block(ByteBuffer b,int i) {
        return WiiLayout.slice(b,b.getInt(i*8),b.getInt(i*8+4));
    }
    void parse(int area,ByteBuffer data) {
        Map<Integer,Zone> local=new HashMap<>();
        ByteBuffer b=block(data,9);
        for(int p=0;p+24<=b.limit();p+=24) {
            Zone z=new Zone();
            z.area=area; z.id=u8(b,p+12);
            z.x=u16(b,p); z.y=u16(b,p+2); z.w=u16(b,p+4); z.h=u16(b,p+6);
            zones.add(z); local.put(z.id,z);
        }
        b=block(data,6);
        for(int p=0;p+20<=b.limit();p+=20) {
            Door d=new Door();
            d.zone=local.get(u8(b,p+13));
            if(d.zone==null) continue;
            d.x=u16(b,p); d.y=u16(b,p+2); d.type=u8(b,p+11); d.id=area*256+u8(b,p+8);
            int dest=u8(b,p+9);
            d.to=(dest==0?area:dest)*256+u8(b,p+10);
            d.exit=d.type!=0 && (u16(b,p+16)&128)==0;
            d.zone.doors.add(d); entrances.put(d.id,d);
        }
        b=block(data,7);
        for(int p=0;p+16<=b.limit();p+=16) {
            if(u16(b,p)!=113) continue;
            Zone z=local.get(u8(b,p+12));
            if(z!=null) z.goal=u16(b,p+2);
        }
    }

    CourseRoute(File file) throws IOException {
        Map<String,ByteBuffer> entries=WiiLayout.archive(file);
        for(int area=1;area<=4;area++) {
            ByteBuffer b=entries.get("course"+area+".bin");
            if(b!=null) parse(area,b);
        }
        for(Door d:entrances.values()) d.target=entrances.get(d.to);
        Door start=entrances.get(256);
        if(start==null) return;
        Map<Zone,Door> parent=new HashMap<>();
        ArrayDeque<Zone> queue=new ArrayDeque<>();
        queue.add(start.zone); parent.put(start.zone,null);
        Zone goal=null;
        while(!queue.isEmpty()) {
            Zone z=queue.remove();
            if(z.goal>=0) { goal=z; break; }
            for(Door d:z.doors) if(d.exit && d.target!=null && !parent.containsKey(d.target.zone)) {
                parent.put(d.target.zone,d); queue.add(d.target.zone);
            }
        }
        Door boss=null;
        if(goal==null && file.getName().matches("[0-9]{2}-2[234]\\.arc")) {
            // Only infer a boss door when its destination is unambiguous.
            for(Door d:entrances.values()) {
                if(!d.exit || d.type!=2 || d.target==null || !parent.containsKey(d.zone)) continue;
                if(d.target.type==23) { boss=d; break; }
                if(boss!=null) return;
                boss=d;
            }
            if(boss!=null) goal=boss.zone;
        }
        if(goal==null) return;
        LinkedList<Door> path=new LinkedList<>();
        for(Zone z=goal;z!=start.zone;) {
            Door d=parent.get(z); path.addFirst(d); z=d.zone;
        }
        Door at=start;
        for(Door d:path) {
            segment(at,d); at=d.target;
        }
        if(boss==null) segment(at,goal.goal);
        else {
            segment(at,boss);
            if(!boss.target.zone.mapped) boss.target.zone.assign(0,0,total,total);
        }
        for(int pass=0;pass<zones.size();pass++) {
            boolean changed=false;
            for(Door in:entrances.values()) {
                if(!in.exit || !in.zone.mapped || in.target==null || in.target.zone.mapped) continue;
                Zone side=in.target.zone;
                double from=in.zone.at(in.axis());
                for(Door out:side.doors) {
                    if(!out.exit || out.target==null || !out.target.zone.mapped) continue;
                    side.assign(in.target.x,out.x,from,out.target.zone.at(out.target.axis()));
                    changed=true; break;
                }
                if(!side.mapped && side.goal>=0) {
                    side.assign(in.target.x,side.goal,from,total); changed=true;
                }
            }
            if(!changed) break;
        }
    }
    void segment(Door d,Door out) {
        d.zone.vertical=Math.abs(out.y-d.y)>Math.abs(out.x-d.x);
        segment(d,out.axis());
    }
    void segment(Door d,int end) {
        double next=total+Math.max(1,Math.abs(end-d.axis()));
        d.zone.assign(d.axis(),end,total,next);
        total=next;
    }
    int position(int area,int x,int y,int fallback) {
        if(total<=0) return fallback;
        Zone best=null;
        long min=Long.MAX_VALUE;
        for(Zone z:zones) if(z.area==area) {
            long dx=Math.max(0,Math.max(z.x-x,x-z.x-z.w));
            long dy=Math.max(0,Math.max(z.y-y,y-z.y-z.h));
            long dist=dx*dx+dy*dy;
            if(dist<min) { best=z; min=dist; }
        }
        if(best==null || !best.mapped) return fallback;
        return (int)Math.round(1000*best.at(best.vertical ? y : x)/total);
    }
}
