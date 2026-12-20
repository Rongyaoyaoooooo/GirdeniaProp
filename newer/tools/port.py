from pathlib import Path
base=Path('repo/generated/build_shards/base_common')
rt=Path('repo/runtime/src')
def put(f,s):
 if f.exists() and s==f.read_text():return
 f.write_text(s,newline='\n')
def patch(f,a,b):
 s=f.read_text()
 if b in s:return
 assert s.count(a)==1,a
 put(f,s.replace(a,b))
# Move the guest display copy before retrace, retaining the generated register spill/reload.
f=base/'shard_68cc6d07817bf13840e50944.cpp'
s=f.read_text()
if 'DDS early copy' not in s:
 a=s.index('    r3 = r31;',s.index('loc_802BB7A8:'))
 b=s.index('\n}',a)
 body=s[a:b].replace('0x802BB7B0u','0x802BB690u')
 x=s.index('    InvokeDirectCpu<0x801C4EA0u>(ctx);',s.index('loc_802BB660:'))
 y=s.index('\n',x)
 assert 'func_802BAED0' in body and 'FlatRead8(r31)' in s[y:y+80]
 put(f,s[:x]+'    // DDS early copy\n'+body+s[y:a]+s[b:])
f=base/'shard_8900c1375f19ab40a60511aa.cpp'
s=f.read_text()
if 'NewerCamera(ctx)' not in s:
 a=s.index('extern "C" void func_80078EB0(')
 b=s.index('\n',s.index('MKW_STATIC_TRANSLATED_CALL(0x80078D00u',a))
 put(f,s[:a]+'extern "C" void NewerCamera(CpuContext*);\n'+s[a:b]+'\n    NewerCamera(ctx);'+s[b:])
