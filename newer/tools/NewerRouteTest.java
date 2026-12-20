package com.wither.nsmbw;
import java.io.*;
class NewerRouteTest {
 public static void main(String[] argv) {
 int total=0,ok=0,err=0;
 for(File f:new File(argv[0]).listFiles()){
  try {total++;CourseRoute r=new CourseRoute(f);if(r.total>0)ok++;if(f.getName().startsWith("01-0"))System.out.println(f.getName()+" "+r.total);}
  catch(Exception e){err++;if(err<3)System.out.println(f+" "+e);}
 }
 System.out.println(ok+"/"+total+" mapped, "+err+" errors");
 }
}
