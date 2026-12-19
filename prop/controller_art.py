"""RG DDS illustrations for the E1 menus. Keep U8 member sizes and all BRLAN data."""
import hashlib
from pathlib import Path
import re
import struct

from PIL import Image

ART = Path(__file__).with_name('rgdds')
HASH = {
    'fukidashiInfo': 'be4902e391bb84867a7d21e79423e008730dd38b12efe19e76432a85336f2f67',
    'miniGameCannon': '6890e30573d68e5e27c25127fb725c3da5febe410c78455cc75cb176ea2da23b',
    'characterChange': 'af338623b3d5ea868f385d2cd8da12fe81f003cf8a017ce0221ba41bdbf0e347',
    'controllerInformation': '5662dc9426a71b481dd7aa8a8419820f0d3f5fba94d0ed50a798c614d1125220',
    'extensionControllerYokomochi': 'efa9c69e5448f38b813475aab59f538ca3aa90a038e431260e1d55d1878a58ab',
    'easyPairing': '45a5cb0db14dae7c457ba1accec6d65e7ef8ecff43d3e311104a50d599a099c3',
}
PATHS = {f'files/Layout/{k}/{k}.arc': k for k in HASH}
FONT = 'mj2d00_PictureFont_32_RGBA8.brfnt'


def console(w, h):
    im = Image.open(ART/'console.png').convert('RGBA')
    return im.crop(im.getbbox()).resize((w, h), Image.Resampling.LANCZOS)


def pixel(r, g, b, a, fmt):
    if not a:
        return 0
    if fmt == 3:  # IA8
        return a << 8 | (r + 2*g + b)//4
    if fmt != 5:
        raise ValueError('Expected RGB5A3 or IA8')
    if a >= 240:
        return 0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3
    return ((a*7+127)//255) << 12 | (r >> 4) << 8 | (g >> 4) << 4 | b >> 4


def offset(x, y, width, block):
    return (((y//block)*((width+block-1)//block)+x//block)*block+y%block)*block+x%block


def texture(tpl, im):
    # Repack wide / vertical images as near-square textures in the same
    # allocation. The fixed import sizes are part of the save directory key.
    fmt, start = struct.unpack_from('>II', tpl, 24)
    w, h = im.size
    block = 8 if fmt == 0 else 4
    out = bytearray(tpl[:start]) + bytearray(len(tpl)-start)
    struct.pack_into('>HH', out, 20, h, w)
    for y in range(h):
        for x in range(w):
            i = offset(x,y,w,block)
            rgba = im.getpixel((x,y))
            if fmt == 0:  # I4 pairing highlight
                out[start+i//2] |= (rgba[3] >> 4) << (4 if i%2==0 else 0)
            else:
                struct.pack_into('>H',out,start+2*i,pixel(*rgba,fmt))
    return out


def picture_font(data):
    if hashlib.sha256(data).hexdigest() != 'b351d84d9a9e717eb40d170cabb6c4948995ff62f400ffcb7f99f689662744de':
        raise ValueError('Unexpected picture font')
    out = bytearray(data)
    # Index 12 is the whole Wii Remote, not one of the button glyphs.
    base = struct.unpack_from('>I',data,data.index(b'TGLP')+28)[0]
    im = console(30,32)
    for y in range(32):
        for x in range(32):
            i = offset(5*33+x,33+y,256,4)
            value = pixel(*im.getpixel((x-1,y)),5) if 1<=x<=30 else 0
            struct.pack_into('>H',out,base+2*i,value)
    return out


def layout(key, data):
    out = bytearray(data)
    p = 16
    for _ in range(struct.unpack_from('>H',data,14)[0]):
        kind, size = struct.unpack_from('>4sI',data,p)
        if kind == b'pic1':
            name = data[p+12:p+28].split(b'\0')[0].decode('ascii')
            if key == 'miniGameCannon':
                if name in ('P_YokoAfter_00','P_YokoAfter_01','P_Yoko_action_00','P_yoko_01'):
                    struct.pack_into('>ff',out,p+68,136,144)
                elif name in ('P_circle_00','P_circle_01'):
                    # A is the rightmost button, just below the hinge.
                    struct.pack_into('>ff',out,p+36,59,-23)
            elif key == 'characterChange' and re.fullmatch('P_remo[1-4]P(_Light)?',name):
                struct.pack_into('>ff',out,p+68,72,76)
                struct.pack_into('>8f',out,p+96,0,0,1,0,0,1,1,1)
            elif key == 'easyPairing' and name.startswith(('P_remo_','P_remoS_')):
                struct.pack_into('>ff',out,p+68,88,93)
            elif name == 'P_yoko_00':
                struct.pack_into('>ff',out,p+68,182,192)
        p += size
    return out


def patch(key, data):
    if hashlib.sha256(data).hexdigest() != HASH[key]:
        raise ValueError(f'Expected original E1 {key}')
    out = bytearray(data)
    count = struct.unpack_from('>I',data,40)[0]
    changed = 0
    for i in range(1,count):
        tag, pos, size = struct.unpack_from('>III',data,32+12*i)
        if tag >> 24:
            continue
        off = 32+12*count+tag
        name = data[off:data.index(0,off)].decode('ascii')
        src = data[pos:pos+size]
        if name.endswith('.brlyt'):
            out[pos:pos+size] = layout(key,src)
            continue
        match = re.fullmatch(r'Im_remocon(Katamuki|UpDown)(Hand)?_(\d\d)\.tpl',name)
        if match:
            motion = 'tilt' if match[1]=='Katamuki' else 'pitch'
            layer = 'hands' if match[2] else 'body'
            im = Image.open(ART/f'{motion}-{layer}{match[3]}.png').convert('RGBA')
        elif name == 'Im_remoconNormal_02.tpl':
            im = console(120,124)
        elif name == 'im_remoYoko_01.tpl':
            im = console(280,296)
        elif name in ('im_wii_remocon_00.tpl','wii_remoconShine_00.tpl'):
            im = console(120,128)
        else:
            continue
        out[pos:pos+size] = texture(src,im)
        changed += 1
    if len(out)!=len(data) or changed!={'fukidashiInfo':24,'easyPairing':2}.get(key,1):
        raise ValueError(f'Unexpected texture count in {key}')
    return out
