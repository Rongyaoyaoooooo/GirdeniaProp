// Lower display renderer. EGL and all GL objects belong to the DDS render
// thread, never the simulation or Aurora's Vulkan presentation thread.
#include <jni.h>
#include <android/native_window_jni.h>
#include <android/bitmap.h>
#include <android/log.h>
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#define LOG(...) __android_log_print(ANDROID_LOG_INFO,"PropGL",__VA_ARGS__)
#define JNI(name) Java_com_wither_nsmbw_DdsRenderer_##name
enum { SKY, FIELD, REPLAY, START, FILES, CORNER, HUD, CASTLE, COIN=8, STAR, EMPTY, CLOCK, FLAG, BAR, SHINE, PLAYERS, CAST, READY, MULTI, WAITING, JOIN, MAP, PLUMBER, GREEN, YELLOW, BLUE, RESERVE, CONTROLS=RESERVE+6, GLYPH=CONTROLS+5 };
static const char chars[]="0123456789X-+WORLDPAUSE";
typedef struct { GLuint id; int w,h,step,offset; } Texture;
static _Thread_local struct {
    ANativeWindow *window;
    EGLDisplay d;
    EGLSurface surface;
    EGLContext ctx;
    GLuint program,buffer;
    GLint color,center;
    float opacity;
#ifdef NEWER_THEME
    Texture tex[111+6*8]; // 111 onward: up to eight active buttons per setup page
#else
    Texture tex[GLYPH+3*(sizeof(chars)-1)+1];
#endif
    int frames,last;
} r;
static GLuint shader(GLenum type,const char *source) {
    GLuint id=glCreateShader(type);
    glShaderSource(id,1,&source,NULL);
    glCompileShader(id);
    GLint ok=0;
    glGetShaderiv(id,GL_COMPILE_STATUS,&ok);
    if(!ok) {
        char log[512]={0};
        glGetShaderInfoLog(id,sizeof(log),NULL,log);
        LOG("Shader error %s",log);
        glDeleteShader(id);
        return 0;
    }
    return id;
}
JNIEXPORT void JNICALL JNI(close)(JNIEnv *env,jclass cls) {
    if(r.d!=EGL_NO_DISPLAY) {
        eglMakeCurrent(r.d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
        if(r.surface) eglDestroySurface(r.d,r.surface);
        if(r.ctx) eglDestroyContext(r.d,r.ctx);
        // Android shares EGL_DEFAULT_DISPLAY with HWUI. Only release this thread.
        eglReleaseThread();
    }
    if(r.window) ANativeWindow_release(r.window);
    LOG("released after %d presents",r.frames);
    memset(&r,0,sizeof(r));
}
JNIEXPORT jboolean JNICALL JNI(open)(JNIEnv *env,jclass cls,jobject surface) {
    const EGLint configAttribs[]={EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    const EGLint ctxAttribs[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    EGLConfig config; EGLint n=0;
    r.window=ANativeWindow_fromSurface(env,surface);
    r.d=eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if(!r.window || !r.d || !eglInitialize(r.d,NULL,NULL) ||
       !eglChooseConfig(r.d,configAttribs,&config,1,&n) || !n) goto fail;
    r.ctx=eglCreateContext(r.d,config,EGL_NO_CONTEXT,ctxAttribs);
    r.surface=eglCreateWindowSurface(r.d,config,r.window,NULL);
    if(!r.ctx || !r.surface || !eglMakeCurrent(r.d,r.surface,r.surface,r.ctx)) goto fail;
    eglSwapInterval(r.d,1);
    GLuint vs=shader(GL_VERTEX_SHADER,
        "#version 300 es\nlayout(location=0) in vec4 a; out vec2 uv;"
        "void main(){gl_Position=vec4(a.x/480.-1.,1.-a.y/360.,0.,1.);uv=a.zw;}");
    GLuint fs=shader(GL_FRAGMENT_SHADER,
        "#version 300 es\nprecision highp float; in vec2 uv; uniform sampler2D img;"
        "uniform vec4 tint; uniform vec2 center; out vec4 frag;"
        "void main(){if(tint.a<0.)frag=texture(img,uv)*tint.r;"
        "else if(tint.g< -1.5){float edge=tint.r+.10*sin(uv.x*62.832);"
        "frag=vec4(0.,0.,0.,tint.a*(1.-smoothstep(edge-.002,edge+.002,uv.y)));}"
        "else if(tint.g<0.){float d=length((uv-center)*vec2(960.,720.));"
        "frag=vec4(0.,0.,0.,tint.a*(tint.r<2.?1.:smoothstep(tint.r-1.,tint.r+1.,d)));}"
        "else frag=vec4(tint.rgb*tint.a,tint.a);}");
    if(!vs || !fs) goto fail;
    r.program=glCreateProgram();
    glAttachShader(r.program,vs); glAttachShader(r.program,fs);
    glLinkProgram(r.program);
    glDeleteShader(vs); glDeleteShader(fs);
    GLint linked=0; glGetProgramiv(r.program,GL_LINK_STATUS,&linked);
    if(!linked) goto fail;
    glUseProgram(r.program);
    r.opacity=1;
    r.center=glGetUniformLocation(r.program,"center");
    r.color=glGetUniformLocation(r.program,"tint");
    glUniform1i(glGetUniformLocation(r.program,"img"),0);
    glGenBuffers(1,&r.buffer);
    glBindBuffer(GL_ARRAY_BUFFER,r.buffer);
    glVertexAttribPointer(0,4,GL_FLOAT,GL_FALSE,0,NULL);
    glEnableVertexAttribArray(0);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE,GL_ONE_MINUS_SRC_ALPHA);
    r.last=-1;
    LOG("connected %dx%d %s %s",ANativeWindow_getWidth(r.window),ANativeWindow_getHeight(r.window),
        glGetString(GL_VERSION),glGetString(GL_RENDERER));
    return JNI_TRUE;
fail:
    LOG("attach failed EGL %x",eglGetError());
    JNI(close)(env,cls);
    return JNI_FALSE;
}
JNIEXPORT void JNICALL JNI(upload)(JNIEnv *env,jclass cls,jint slot,jobject bitmap,jint step,jint offset) {
    if(!bitmap || (unsigned)slot>=sizeof(r.tex)/sizeof(Texture)) return;
    Texture *t=r.tex+slot;
    AndroidBitmapInfo info;
    void *pixels;
    if(AndroidBitmap_getInfo(env,bitmap,&info)!=0 || info.format!=ANDROID_BITMAP_FORMAT_RGBA_8888 ||
       AndroidBitmap_lockPixels(env,bitmap,&pixels)!=0) { LOG("missing texture %d",slot); return; }
    if(!t->id) glGenTextures(1,&t->id);
    glBindTexture(GL_TEXTURE_2D,t->id);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,info.stride/4);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,info.width,info.height,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    AndroidBitmap_unlockPixels(env,bitmap);
    t->w=info.width; t->h=info.height; t->step=step; t->offset=offset;
}
static void quad(int slot,float x,float y,float w,float h,float u,float du,float dv) {
    if(slot>=0) {
        if(!r.tex[slot].id) return;
        glBindTexture(GL_TEXTURE_2D,r.tex[slot].id);
        glUniform4f(r.color,r.opacity,1,1,-1);
    }
    const GLfloat v[]={x,y,u,0, x+w,y,u+du,0, x,y+h,u,dv, x+w,y+h,u+du,dv};
    glBufferData(GL_ARRAY_BUFFER,sizeof(v),v,GL_STREAM_DRAW);
    glDrawArrays(GL_TRIANGLE_STRIP,0,4);
}
static void rect(int id,float x,float y,float w,float h) { quad(id,x,y,w,h,0,1,1); }
static void layer(int id) { rect(id,0,0,960,720); }
static void icon(int id,float x,float y,float w) {
    if(!r.tex[id].w) return;
    float h=w*r.tex[id].h/r.tex[id].w;
    rect(id,x-w/2,y-h/2,w,h);
}
static void label(const char *s,float x,float y,float size,int style) {
    float width=0;
    for(const char *p=s;*p;p++) {
        const char *at=strchr(chars,*p);
        if(!at) return;
        Texture *t=&r.tex[GLYPH+3*(at-chars)+style];
        if(!t->h) return;
        width+=t->step*size/t->h;
    }
    x-=width/2;
    for(;*s;s++) {
        int id=GLYPH+3*(strchr(chars,*s)-chars)+style;
        Texture *t=r.tex+id;
        float k=size/t->h;
        rect(id,x+t->offset*k,y-size/2,t->w*k,size);
        x+=t->step*k;
    }
}
static void hud(const jint *v) {
    char s[40];
    layer(HUD);
    label("WORLD",147,66,59,0);
    snprintf(s,sizeof(s),"%d-%d",v[0]/100,v[0]%100);
    label(s,359,65,73,1);
    icon(CLOCK,726,67,62);
    snprintf(s,sizeof(s),"%d",v[5]); label(s,841,67,63,0);
    if(v[1]) label("PAUSE",563,66,46,2);
    icon(FLAG,844,208,73);
    if(v[8]>=0) {
        float x=92+768*v[8]/1000.f;
        rect(BAR,81,256,x-70,18);
        rect(SHINE,85,258,x-78,5);
        icon(PLUMBER+(v[17]&3),x,241,90);
    }
    for(int i=0;i<3;i++) {
        int x=340+(i-1)*180,mask=1<<i;
        icon(((v[6]|v[7])&mask)?STAR:EMPTY,x,433,128);
        if(v[7]&mask) label("+",x+48,475,44,1);
    }
#ifdef NEWER_THEME
    if(v[13]>=1 && v[13]<=6) rect(110,625,335,311,205);
#endif
    if(v[16]>=1 && v[16]<=6) {
#ifdef NEWER_THEME
        icon(RESERVE+v[16]-1,777,420,114);
#else
        icon(RESERVE+v[16]-1,775,417,126);
#endif
    }
    icon(PLUMBER+(v[17]&3),76,638,73);
    label("X",137,640,45,0);
    snprintf(s,sizeof(s),"%d",v[2]); label(s,201,638,66,0);
    icon(COIN,338,638,68);
    snprintf(s,sizeof(s),"%02d",v[3]); label(s,427,638,66,2);
    snprintf(s,sizeof(s),"%09d",v[4]); label(s,728,638,61,0);
}
static void buttons(int page,int alpha,const jint *bounds,int gap,int pressed,int scene) {
    if(!page || !alpha) return;
    r.opacity=alpha*.001f;
    float y=(1-r.opacity)*(page>=13?32:56);
    if(page>=13) rect(CONTROLS+page-13,0,588+y,960,132);
    else if(page==1) {
        icon(scene==2?REPLAY:START,480,360+y+gap*.004f,pressed?589:640);
    }
    else {
        rect(page==4?FILES:PLAYERS+page-7,0,y,960,720);
#ifdef NEWER_THEME
        if(page==4 && bounds[1]==348 && bounds[2]>0) {
            int slot=(bounds[0]-166)/314;
            if((unsigned)slot<3) rect(107+slot,bounds[0]-152,bounds[1]-160+y,304,272);
        } else if(page>=7 && page<=12 && bounds[2]>0) {
            int first=111+(page-7)*8;
            for(int i=first;i<first+8;i++) {
                Texture *t=r.tex+i;
                if(!t->id || t->step!=bounds[0] || t->offset!=bounds[1]) continue;
                rect(i,bounds[0]-t->w/2,bounds[1]-t->h/2+y,t->w,t->h);
                break;
            }
        } else
#endif
        for(int i=0;bounds[2]>0 && i<4;i++) {
            int dx=i&1?-1:1,dy=i&2?-1:1;
            rect(CORNER,bounds[0]-dx*(bounds[2]+gap),bounds[1]+y-dy*(bounds[3]+gap),60*dx,60*dy);
        }
    }
    r.opacity=1;
}
JNIEXPORT jboolean JNICALL JNI(present)(JNIEnv *env,jclass cls,jintArray data) {
    jint v[30];
    if((*env)->GetArrayLength(env,data)!=30 || !r.ctx) return JNI_FALSE;
    (*env)->GetIntArrayRegion(env,data,0,30,v);
    glViewport(0,0,ANativeWindow_getWidth(r.window),ANativeWindow_getHeight(r.window));
    glClearColor(230/255.f,0,16/255.f,1);
    glClear(GL_COLOR_BUFFER_BIT);
    int scene=v[0]?5:v[12];
    if(scene==5) hud(v);
    else if(scene==1 || scene==2) {
        // Stripes lie on x+y=constant. A horizontal UV offset moves them
        // diagonally while the vertical gradient and prompt stay in place.
        quad(FIELD,0,0,960,720,(60.f-v[10]*.02f)/1020.f,960.f/1020.f,1);
    }
    else if(scene==13) {
        layer(MAP);
#ifdef NEWER_THEME
        if(v[18]) icon(PLUMBER+(v[5]&3),v[16],v[17]-49,51);
#else
        if(v[18]) icon(PLUMBER+(v[5]&3),v[16],v[17]-20,51);
#endif
    } else if(scene==16) layer(GLYPH+3*(sizeof(chars)-1));
    else if(scene!=0) layer(SKY);
    if(scene==14) layer(CASTLE);
    if(scene==15) quad(CASTLE,0,248,960,168,0,1,168.f/720);
    if(scene!=5 && scene!=0) {
        buttons(v[21],v[22],v+25,v[14],v[15],scene);
        buttons(v[23],v[24],v+16,v[14],v[15],scene);
    }
    if((v[20]&255)!=0) {
        if(v[20]&0x1000000)
            glUniform4f(r.color,((v[20]>>9)&2047)*.0012f-.1f,-2,0,(v[20]&255)/255.f);
        else {
            int center=v[29]-1;
            glUniform2f(r.center,center<0?.5f:(center&65535)/960.f,center<0?.5f:(center>>16)/720.f);
            glUniform4f(r.color,(float)(v[20]>>9),-1,0,(v[20]&255)/255.f);
        }
        layer(-1);
    }
    if(scene==1 && v[13]>0) {
        glUniform4f(r.color,230/255.f,0,16/255.f,v[13]/255.f);
        layer(-1);
    }
    if(!eglSwapBuffers(r.d,r.surface)) { LOG("present failed %x",eglGetError()); return JNI_FALSE; }
    r.frames++;
    if(scene!=r.last) {
        LOG("present %d scene=%d course=%d GL=%x",r.frames,scene,v[0],glGetError());
        r.last=scene;
    }
    return JNI_TRUE;
}
