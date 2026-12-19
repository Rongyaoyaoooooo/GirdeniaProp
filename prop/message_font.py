"""Rebuild just the Han glyphs of the local CN message font."""
from hashlib import sha256
from pathlib import Path
import struct


def replace_han(src, face):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    from fontTools.ttLib import TTFont

    if sha256(src).hexdigest() != 'ba29b76aa9053ba74880868f4d019c7febd1f419ef43a0488fd69e1dc950c7a4':
        raise ValueError('Requires the original CN message BRFNT')
    data = bytearray(src)
    def u32(p):
        return struct.unpack_from('>I', src, p)[0]
    t = u32(32)
    cw, ch, size, fmt, cols, rows, sw, sh, start = struct.unpack_from('>BB2xI2x5HI',src,t)
    assert (cw,ch,fmt,sw,sh)==(26,26,2,256,256)
    metrics = u32(36)+8
    m = u32(u32(40)+8)
    count = struct.unpack_from('>H',src,m+12)[0]
    chars = {chr(code):idx for code,idx in struct.iter_unpack('>HH',src[m+14:m+14+count*4])
             if 0x4e00 <= code <= 0x9fff}
    with TTFont(str(face)) as tt:
        missing = [c for c in chars if ord(c) not in tt.getBestCmap()]
    if missing:
        raise ValueError('Missing characters '+''.join(missing))
    font = ImageFont.truetype(str(face), 84)
    for c, idx in chars.items():
        left,w,advance = struct.unpack_from('>bBB',src,metrics+3*idx)
        glyph=Image.new('L',(112,112))
        ImageDraw.Draw(glyph).text((12,10),c,font=font,fill=255)
        box=glyph.getbbox()
        if not box:
            raise ValueError('Empty glyph '+c)
        glyph=glyph.crop(box)
        # Keep the original advances and bearings. Allow two pixels for ink.
        glyph.thumbnail(((w-4)*4,80),Image.Resampling.LANCZOS)
        ink=Image.new('L',(cw*4,ch*4))
        x=min((w-2)*4-glyph.width,max(8,round((advance/2-left)*4-glyph.width/2)))
        ink.paste(glyph,(x,50-glyph.height//2))
        outline=ink.filter(ImageFilter.MaxFilter(15))
        ink=ink.resize((cw,ch),Image.Resampling.LANCZOS)
        outline=outline.resize((cw,ch),Image.Resampling.LANCZOS)
        page,cell=divmod(idx,cols*rows)
        base=start+size*page
        for y in range(ch):
            for x in range(cw):
                px=1+(cell%cols)*(cw+1)+x
                py=1+(cell//cols)*(ch+1)+y
                # GX IA4 stores 8x4 tiles, alpha first.
                off=base+((py//4)*(sw//8)+(px//8))*32+(py%4)*8+px%8
                i=(ink.getpixel((x,y))+8)//17
                a=max(i,(outline.getpixel((x,y))+8)//17)
                data[off]=(a<<4)|i
    print('CN glyphs replaced:',len(chars))
    return bytes(data)


def menu_glyphs(face):
    """A small coverage atlas for larger touch controls, indexed by Unicode."""
    from PIL import Image, ImageDraw, ImageFont
    chars=sorted(set('文件选择存档自由模式金币对战删除复制返回连接人数角色重新开始游戏准备完成马力欧路易吉黄蓝奇诺比奥等待加入菜单查看地图物品世界触摸屏幕或按确定藏宝影片之家大炮挑战翻牌配对无敌星向上进门倾斜瞄准靠近宝箱'))
    font=ImageFont.truetype(str(face),88)
    out=bytearray(b'DDS1')
    for c in chars:
        image=Image.new('L',(96,96))
        draw=ImageDraw.Draw(image)
        x0,y0,x1,y1=font.getbbox(c)
        draw.text(((96-x0-x1)//2,(96-y0-y1)//2),c,font=font,fill=255)
        out+=struct.pack('>H',ord(c))+image.tobytes()
    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('face',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    result=replace_han(args.source.read_bytes(),args.face)
    with args.output.open('xb') as out:
        out.write(result)
    args.output.with_suffix('.ddsfont').write_bytes(menu_glyphs(args.face))
