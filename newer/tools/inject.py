from pathlib import Path
import json
root=Path('repo')
folder=root/'generated/build_shards/base_common'
needle='extern "C" void func_802AEFA0(CpuContext* MKW_RESTRICT ctx)'
f=next(x for x in folder.glob('shard_*.cpp') if needle in x.read_text())
s=f.read_text()
a=s.index(needle)
p=s.index('MemoryInline::FlatWrite16(r4_addr_1, static_cast<uint16_t>(r5));',a)
assert p-a<12000
if 'NewerZhText' not in s:
 e=s.index('\n',p)
 s=s[:e]+'\n    NewerZhText(r29,r4,r0>>1);'+s[e:]
 s=s[:a]+'#include "newer_zh.h"\n'+s[a:]
 f.write_text(s,newline='\n')
names=json.loads(Path('work/names.json').read_text())
names.update({'File '+str(i):'存档 '+str(i) for i in range(1,4)})
s=f.read_text().replace('#include "newer_zh.h"\n','')
a=s.index('extern "C" void func_802AEEC0(')
e=s.index('\n',s.index('MemoryInline::FlatWrite16(r4_addr_1, static_cast<uint16_t>(r5));',a))
if 'NewerZhText(r28' not in s:s=s[:e]+'\n    NewerZhText(r28,r4,r0>>1);'+s[e:]
a=s.index('extern "C" void func_802AE430(')
e=s.index('{',a)+1
if 'NewerZhText(box' not in s:s=s[:e]+'''
    { const auto box=ctx->gpr[3]; const auto ptr=MemoryInline::FlatRead32(box+216); if(ptr)NewerZhText(box,ptr,MemoryInline::FlatRead16(box+254)); }'''+s[e:]
s=s[:a]+'#include "newer_zh.h"\n'+s[a:]
f.write_text(s,newline='\n')
pairs=[]
for k,v in sorted(names.items(),key=lambda x:-len(x[0])):
 if len(k)<len(v):print('long',k,v)
 pairs.append('{u'+json.dumps(k)+',u'+json.dumps(v)+'},')
(folder/'newer_zh.h').write_text(r'''// Newer stores level titles and credits as narrow text. Convert only
// completed NW4R strings, after copying, without changing gameplay keys.
#include <string_view>
static void NewerZhText(uint32_t pane,uint32_t addr,uint32_t n){
 if(!addr || n<3 || n>256)return;
 char16_t text[256];
 for(unsigned i=0;i<n;i++)text[i]=MemoryInline::FlatRead16(addr+2*i);
 if(text[0]>127 && text[0]!=11)return;
 std::u16string_view s(text,n);
 struct Pair{std::u16string_view from,to;};
 static constexpr Pair pairs[]={
'''+ '\n'.join(pairs)+r'''
 };
 for(auto& entry:pairs){
   if(entry.from.size()>n || entry.to.size()>entry.from.size())continue;
   auto pos=s.find(entry.from);
   if(pos==s.npos)continue;
   if(pos && text[pos-1]>=u'A' && text[pos-1]<=u'z')continue;
   auto end=pos+entry.from.size();
   if(end<n && text[end]>=u'A' && text[end]<=u'z')continue;
   uint32_t dst=pos;
   for(auto c:entry.to)MemoryInline::FlatWrite16(addr+2*dst++,c);
   for(unsigned i=end;i<n;i++)MemoryInline::FlatWrite16(addr+2*dst++,text[i]);
   MemoryInline::FlatWrite16(addr+2*dst,0);
   MemoryInline::FlatWrite16(pane+254,dst);
   return;
 }
}
''',newline='\n')
