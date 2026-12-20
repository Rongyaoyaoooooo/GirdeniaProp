from pathlib import Path
f,=Path('repo/generated/build_shards/base_common').glob('shard_fd3d02*.cpp')
s=f.read_text()
if 'ddsKPNoPattern' in s:raise SystemExit()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
k='extern "C" void func_80E09BE8(CpuContext* MKW_RESTRICT ctx)\n{'
rep(k,'''// KP creates a single overworld actor. Only Mario.arc.LH has the extra
// switch_swim PAT0 body palettes. Other models already select their own
// skin. Leave skeletal movement and the normal model animator running.
static uint32_t ddsKPNoPattern = 0;
'''+k+'''
    const uint32_t playerType=MemoryInline::FlatRead32(0x80354e60u);
    const uint32_t kpType=playerType<=3 ? playerType : 0;
    ddsKPNoPattern=kpType ? ctx->gpr[3] : 0;''')
rep('r4 = 0;\n    r4 = (r4 & 255);\n    ctx->lr = 0x80E09C30u;', 'r4 = kpType;\n    ctx->lr = 0x80E09C30u;')
rep('    r27 = 0;\n    goto loc_80E09D1C;', '    r27 = kpType ? 4 : 0;\n    goto loc_80E09D1C;')
a=s.rindex('    r3 = MemoryInline::FlatRead32((r30 + 296));',0,s.index('ctx->lr = 0x80E0A104u;'))
b=s.index('    f29.d = MemoryInline::FlatReadFloat32((r30 + 228));',a)
assert b-a<5000
s=s[:a]+'    if (r30 != ddsKPNoPattern) {\n'+s[a:b]+'    }\n'+s[b:]
k='extern "C" void func_80E0A4AC(CpuContext* MKW_RESTRICT ctx)\n{'
rep(k,k+'\n    if (ctx->gpr[3] == ddsKPNoPattern) return;')
f.write_text(s)
