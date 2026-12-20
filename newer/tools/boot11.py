from pathlib import Path
def patch(prefix,edits):
 f,=Path('repo/generated/build_shards/base_common').glob('shard_'+prefix+'*.cpp')
 s=f.read_text()
 if '// DDS boot' in s:return
 for label,old,new in edits:
  a=s.index('loc_'+label+':\n{') if label else 0
  i=s.index(old,a)
  assert i-a<4000 or not label
  s=s[:i]+new+s[i+len(old):]
 f.write_text(s)
patch('da438', [('8010F3A0','loc_8010F3A0:\n{','loc_8010F3A0:\n{\n    // DDS boot: no Wii wrist strap layout.\n    ctx->gpr[3]=1; return;')])
patch('aba09', [
 ('','extern "C" bool NewerLowerHUD();','''extern "C" bool NewerLowerHUD();
// DDS boot: preserve NAND requests and surface interactive notices.
#include <atomic>
static std::atomic<unsigned> bootPhase{};
extern "C" __attribute__((visibility("default"))) unsigned NewerBootPhase(){return bootPhase.load();}'''),
 ('8015CD40','r4 = 1200;','r4 = 1;'),
 ('8015CD40','r0 = 60;','r0 = 1;'),
 ('8015CF70','r0 = 1;\n    MemoryInline::FlatWrite8((r3 + 521)','r0 = 0;\n    MemoryInline::FlatWrite8((r3 + 521)'),
 ('8015D124','r4 = (r4 + 30280);','r4 = (r4 + 30408); // NandCommandEndWait instead of KeyWait'),
 *[(l,'loc_'+l+':\n{','loc_'+l+':\n{\n    bootPhase.store('+str(n)+');') for l,n in [('8015D710',1),('8015D730',2),('8015DAD0',2),('8015DBE0',2)]]])
