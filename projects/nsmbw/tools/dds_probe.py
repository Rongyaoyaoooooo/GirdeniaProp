"""Compare mapped function entries to actual PPC relative call targets. No patches."""
import struct
import prelink_rels as rel
import variants, verify_variant
from variant_image import Image

def calls(img):
    targets = set()
    for a,b in img.exec_ranges():
        for off,(word,) in enumerate(struct.iter_unpack(">I", img.flat[a-0x80000000:b-0x80000000])):
            if word & 0xfc000003 == 0x48000001:
                disp = ((word & 0x03fffffc) ^ 0x02000000) - 0x02000000
                targets.add(a + 4*off + disp)
    return targets

def main():
    v = variants.get("C")
    dol,raw = rel.read_unpacked(variants.default_game_dir(v))
    starts,_ = verify_variant.read_function_map(variants.PROJECT/"MAP.txt")
    for name in ("E1","P1","J1","P2","E2","J2","K","W","C"):
        table = variants.address_table(dict(v,name=name,address_map_block=name),overrides=False)
        img = Image(dol,raw,table)
        chain = [m.image == table(rel.IMAGE_BASE[i]) for i,m in img.linked.mods.items()]
        observed = calls(img)
        mapped = set(map(table, starts))
        print(name, "matched distinct BL targets",len(observed & mapped),"/",len(observed),
              "REL bases",chain, "first base assumed")
        if name == "C":
            print("candidate layout", {k:hex(x[0]) for k,x in img.rel_layout().items()})
            print("SDA", [hex(a) for a in img.dol.sda_bases()], "entry",hex(img.dol.entry))

            import runtime_scan
            computed = verify_variant.computed_values(v,img)
            table = variants.address_table(v,computed=computed)
            stub = computed[0][0]
            print("generated portrait stub (not on disc)", hex(stub), "->", hex(table(stub)))
            hooks = {r["addr"] for r in runtime_scan.scan(variants.REPO/"runtime")
                     if r["kind"].startswith("hook:")}
            print("hooks",len(hooks),"outside code excluding generated stub",
                  [hex(x) for x in sorted(hooks - {stub}) if table(x) is None or img.kind(table(x)) != "text"])
            for a,expected in [(0x8042B084,608/832),(0x8042DC48,608/832),(0x8042CD78,408),(0x8042BEC4,28)]:
                target = table(a)
                word = img.word(target) if target else None
                got = struct.unpack(">f",struct.pack(">I",word))[0] if word is not None else None
                print(hex(a),hex(target) if target else None, "E1 reference",expected,"found",got)

if __name__ == "__main__":
    main()
