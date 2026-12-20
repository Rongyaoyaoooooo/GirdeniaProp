from pathlib import Path
def save(f,s):f.write_text(s,newline='\n')
base=Path('repo/generated/build_shards/base_common')
for file,addr in [('aba09f3b22ba79fe3362f2cd','801590B0'),('1896e9f784e0c3c88d30e28c','800151D0')]:
 f=base/('shard_'+file+'.cpp')
 s=f.read_text()
 if 'NewerLowerHUD' in s:continue
 a=s.index('extern "C" void func_'+addr+'(')
 if addr=='801590B0':
  for target,n in [('801590B0',2),('80159630',1),('801597A0',1)]:
   x=s.index('extern "C" void func_'+target+'(')
   y=s.index('#line 1',x)
   call='MKW_STATIC_TRANSLATED_CALL(0x8016C890u, func_8016C890, ctx);'
   assert s[x:y].count(call)==n
   s=s[:x]+s[x:y].replace(call,'if (!NewerLowerHUD()) '+call)+s[y:]
 else:
  x=s.index('{',a)+1
  s=s[:x]+'''
    if(NewerLowerHUD() && (MemoryInline::FlatRead32(ctx->gpr[3]+0x1fc)&~4u)==16u)return;'''+s[x:]
 save(f,s[:a]+'extern "C" bool NewerLowerHUD();\n'+s[a:])
