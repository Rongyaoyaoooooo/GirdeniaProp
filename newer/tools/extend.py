from pathlib import Path
import json
root=Path('repo/generated/build_shards/base_common')
f=root/'shard_a6c2b2831c147699cc5cc512.cpp'
s=f.read_text()
if 'StoreNewer' not in s:
 a=s.index('extern "C" void func_80A28310')
 b=s.index('MKW_STATIC_TRANSLATED_CALL(0x800E24B0u',s.index('ctx->lr = 0x80A286A4u;',a))
 f.write_text(s[:a]+'extern "C" bool StoreNewer(CpuContext*);\n'+s[a:b]+'if(!StoreNewer(ctx)) '+s[b:],newline='\n')
f=root/'newer_zh.h'
s=f.read_text()
if 'NewerNode' not in s:
 l=Path('tools/levels.zh').read_text().splitlines()
 ids={k:j*256+i for j,line in enumerate(l) if j for i,k in enumerate(line.split('|'))}
 pairs=[]
 for name,no in ids.items():
  pairs.append('  {u'+json.dumps(name)+','+str(no)+'},')
 s=s.replace('static void NewerZhText','extern "C" void NewerNode(uint32_t);\nstatic void NewerZhText').replace('   uint32_t dst=pos;', '''   struct Known{std::u16string_view value;uint32_t node;};
   static constexpr Known known[]={
'''+ '\n'.join(pairs)+'''
   };
   for(const auto& level:known) if(entry.to==level.value){NewerNode(level.node);break;}
   uint32_t dst=pos;''')
 f.write_text(s,newline='\n')
