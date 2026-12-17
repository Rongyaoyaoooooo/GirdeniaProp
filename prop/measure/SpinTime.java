import android.os.SystemClock;
import android.view.*;
import java.lang.reflect.Method;
public class SpinTime {
 public static void main(String[] args)throws Exception{
  Class<?> c=Class.forName("android.hardware.input.InputManagerGlobal");
  Object im=c.getMethod("getInstance").invoke(null);
  Method inject=c.getMethod("injectInputEvent", InputEvent.class,int.class);
  int n=Integer.parseInt(args[0]);
  int key=Integer.parseInt(args[1]);
  for(int i=0;i<n;i++){
   key=(i%3==1 ? 31 : 52); long down=SystemClock.uptimeMillis();
   for(int a=0;a<2;a++){
    KeyEvent k=new KeyEvent(down,SystemClock.uptimeMillis(),a,key,0,0,-1,0,0,InputDevice.SOURCE_KEYBOARD);
    long t=SystemClock.elapsedRealtimeNanos(),u=System.nanoTime();
    Object ok=inject.invoke(im,k,0);
    long end=SystemClock.elapsedRealtimeNanos();
    System.out.println(i+" "+a+" "+t+" "+u+" "+end+" "+ok);
    Thread.sleep(a==0?Integer.parseInt(args[2]):(i%3==1 ? 835 : 790)+i*31%83);
   }
  }
 }
}
