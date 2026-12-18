package com.wither.nsmbw;

import java.io.File;

// javac -d <out> WiiLayout.java CourseRoute.java RouteTest.java
// java -cp <out> com.wither.nsmbw.RouteTest <E1/files/Stage>
public final class RouteTest {
    public static void main(String[] args) throws Exception {
        File dir=new File(args[0]);
        CourseRoute r=new CourseRoute(new File(dir,"01-02.arc"));
        int[][] points={
            {1,528,352,0},{1,944,432,416},{2,480,384,416},
            {2,2656,336,2592},{2,2592,1264,2592},{2,2976,1264,2752},{2,2816,352,2752},
            {2,4704,560,4640},{2,4592,1104,4640},{2,4976,1104,4864},{2,4928,560,4864},
            {2,5648,416,5584},{1,3104,512,5584},{1,3760,528,6240}
        };
        for(int[] p:points) {
            int value=r.position(p[0],p[1],p[2],-1);
            if(value!=Math.round(1000.0*p[3]/6240))
                throw new AssertionError(java.util.Arrays.toString(p)+" got "+value);
        }
        if(r.position(4,0,0,73)!=73) throw new AssertionError("unmapped area");
        int total=0,mapped=0;
        for(File file:dir.listFiles()) if(file.getName().matches("[0-9]{2}-[0-9]{2}[.]arc")) {
            total++;
            if(new CourseRoute(file).total>0) mapped++;
        }
        System.out.println("1-2 transitions passed. Routes found in "+mapped+" of "+total+" archives.");
    }
}
