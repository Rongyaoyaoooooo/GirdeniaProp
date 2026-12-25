"""Verify the map-specific texture pattern assumptions against the installed asset set."""
import re,sys,zipfile
from lh import decode
from pathlib import Path
with zipfile.ZipFile(sys.argv[1] if len(sys.argv)>1 else 'test21/import.zip') as z:
 for name,letter in [('Mario','M'),('Luigi','L'),('Kinopio','K')]:
  b=decode(z.read('files/Object/'+name+'.arc.LH'))
  strings=set(re.findall(rb'[ -~]{4,}',b))
  models={(p+letter+'B_model').encode() for p in ('','S','PL','P')}
  assert models <= strings, name
  actual={s for s in strings if s.endswith(b'_switch_swim')}
  assert actual==({b'PB_switch_swim',b'PLB_switch_swim',b'PLMB_switch_swim'} if name=='Mario' else set())
  print(name,len(models),'body models,',len(actual),'map patterns')
f,=Path('repo/generated/build_shards/base_common').glob('shard_fd3d02*.cpp')
s=f.read_text()
for key in ('r4 = kpType;', 'r27 = kpType ? 4 : 0;', 'if (r30 != ddsKPNoPattern)', 'if (ctx->gpr[3] == ddsKPNoPattern) return;'):
 assert s.count(key)==1,key
assert 'DDSKPModel' not in s
