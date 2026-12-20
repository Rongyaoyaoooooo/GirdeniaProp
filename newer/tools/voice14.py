from pathlib import Path
from snd14 import sounds,ref,b,u,info
f,=Path('repo/generated/build_shards/base_common').glob('shard_3e719*.cpp')
s=f.read_text()
if 'DDSMapVoice' in s:
 a=s.index('#include <android/log.h>\n// DDSMapVoice')
 k='extern "C" void func_80278AD0(CpuContext* MKW_RESTRICT ctx)\n{'
 s=s[:a]+s[s.index(k,a):].replace(k+'\n    DDSMapVoice(ctx);',k,1)
if 'DDSMapVoice' not in s:
 k='extern "C" void func_80278AD0(CpuContext* MKW_RESTRICT ctx)\n{'
 assert s.count(k)==1
 entries=[]
 for i in [0x323,0x324,*range(0x325,0x330),0x33c,0x35a,0x35f]:
  ids=[]
  for who in ['LU','KO','KO2']:
   name=sounds[i].replace('_MA_','_'+who+'_').replace('PLAYER_DECIDE_MAME','PLAYER_DECIDE')
   # Single-player placeholders in SMNE03 have volume 0 and no sequence.
   if i in (0x326,0x328):name='SE_VOC_'+who+'_CS_COURSE_IN_MULTI'
   if i in (0x323,0x324):name='SE_VOC_'+who+'_CS_DECIDE_JOIN'
   j,=[j for j,n in sounds.items() if n==name]
   p=ref(ref(info)+4+j*8)
   assert b[p+20] and u(ref(p+24)),name
   ids.append(hex(j))
  entries.append('        case '+hex(i)+': { static constexpr uint32_t byType[]={'+','.join(ids)+'}; id=byType[type-1]; break; }')
 code="""#include <android/log.h>
// DDSMapVoice: Newer's KP map directly passes MA cues, bypassing
// the regular actor sound table. Match by BRSAR name, not ID stride.
static inline void DDSMapVoice(CpuContext* cpu) {
    auto& id=cpu->gpr[5];
    if(id<0x323 || id>0x35f || (MemoryInline::FlatRead32(0x80428730u)&65535)!=3)return;
    const auto type=MemoryInline::FlatRead32(0x80354e60u);
    if(type<1 || type>3)return;
    const auto original=id;
    switch(id) {
"""+'\n'.join(entries)+"""
        default: return;
    }
    __android_log_print(4,"DDSMapVoice","map19 type=%u %x -> %x",type,original,id);
}
"""
 f.write_text(s.replace(k,code+k+'\n    DDSMapVoice(ctx);'))
