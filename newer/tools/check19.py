from snd14 import *
import textwrap
src=Path('../GirdeniaProp/prop/boot_coin.py').read_text(encoding='utf8')
exec(textwrap.dedent(src[src.index('    def entry'):src.index('    check(b[:4]')]))
for i in [0x326,0x36e,0x3b5,0x3fb]:
 sound=entry(0,i);cue=ref(sound+24)
 seq,_=file(u(sound+4))
 bank,war=file(u(entry(1,u(cue+4))+4))
 start=seq+u(seq+16)+12+u(cue)
 notes=b[start:start+16]
 print(sounds[i],notes.hex(),hex(bank),hex(war))
 base=bank+u(bank+16)+8
 instr=base+u(base+8+notes[notes.index(129)+1]*8)
 sample=war+u(war+24)+u(war+u(war+16)+16+u(instr)*12)
 print(hex(sample),b[sample:sample+4],b[sample+40:sample+43])
 assert b[sample:sample+4]==b'RWAV' and b[sound+20]>0
 exec(textwrap.dedent(src[src.index('    wi ='):src.index('    # RSEQ')]))
 assert max(map(abs,pcm))>1000
 print(rate,len(pcm)/rate,max(map(abs,pcm)))
