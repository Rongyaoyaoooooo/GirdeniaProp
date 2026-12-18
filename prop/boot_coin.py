"""Render the E1 pickup cue for the interval before the Wii mixer starts."""
import io
import struct
import wave
from array import array
import sys


def coin_wav(archive):
    b = archive.read_bytes()

    def u(p):
        return struct.unpack_from('>I', b, p)[0]

    def check(ok):
        if not ok:
            raise ValueError('Unsupported E1 sound archive or coin cue')

    info = u(24) + 8

    def ref(p):
        return info + u(p + 4)

    def entry(table, index):
        return ref(ref(info + table * 8) + 4 + index * 8)

    def file(index):
        loc = ref(ref(entry(3, index) + 20) + 4)
        group = entry(4, u(loc))
        part = ref(ref(group + 32) + 4 + 8 * u(loc + 4))
        return u(group + 16) + u(part + 4), u(group + 24) + u(part + 12)

    check(b[:4] == b'RSAR')
    sound = entry(0, 567)
    sym = u(16) + 8
    name = sym + u(sym + u(sym) + 4 + 4 * u(sound))
    check(b[name:name+16] == b'SE_OBJ_GET_COIN\0')
    cue = ref(sound + 24)
    seq, _ = file(u(sound + 4))
    bank, war = file(u(entry(1, u(cue + 4)) + 4))
    check(b[seq:seq+4] == b'RSEQ' and b[bank:bank+4] == b'RBNK')
    start = seq + u(seq + 16) + 12 + u(cue)
    notes = b[start:start+47]
    check(notes[:2] == b'\x81\x6b' and notes[14:17] == bytes([83,100,6])
          and notes[29:32] == bytes([88,105,0]))
    base = bank + u(bank+16) + 8
    instr = base + u(base + 8 + notes[1] * 8)
    sample = war + u(war+24) + u(war + u(war+16) + 16 + u(instr)*12)
    check(b[sample:sample+4] == b'RWAV' and b[sample+40:sample+43] == b'\x02\x01\x01')
    wi = sample + u(sample+16) + 8
    rate = int.from_bytes(b[wi+4:wi+6], 'big')
    channel = wi + u(wi + u(wi+16))
    coeff = struct.unpack_from('>16h', b, wi + u(channel+4))
    data = sample + u(sample+24) + 8 + u(channel)
    end = u(wi+12)
    pcm = []
    last = older = 0
    for pos in range(0, end, 16):
        block = b[data+pos//2:data+pos//2+8]
        pred = block[0] >> 4
        scale = 1 << (block[0] & 15)
        a, c = coeff[2*pred:2*pred+2]
        for j in range(2, min(16, end-pos)):
            v = block[j//2] >> (0 if j&1 else 4) & 15
            v = (v-16 if v>=8 else v)*scale + ((a*last+c*older+1024)>>11)
            older, last = last, max(-32768, min(32767, v))
            pcm.append(last)
    # RSEQ, 48 ticks/beat at 120 BPM. Approximate the hardware envelope
    # with the cue's two volume ramps, retaining its sample and tuning.
    hz = 48000
    out = [0.0] * (hz*64//96)
    loop = u(wi+8)
    loop = loop//16*14 + max(0, loop%16-2)
    for index, offset in enumerate([14,29]):
        key, velocity = notes[offset:offset+2]
        ratio = rate/hz * 2**((key-b[instr+12])/12)
        for j in range((55 if index else 7)*hz//96):
            t = 96*j/hz
            gain = max(0, min(1, (55-t)/35)) if index else min(1, 7-t)
            x = ratio*j
            if x >= len(pcm)-1:
                x = loop + (x-loop) % (len(pcm)-1-loop)
            k = int(x)
            value = pcm[k] + (pcm[k+1]-pcm[k])*(x-k)
            out[j + index*notes[16]*hz//96] += value*gain*velocity/127
    peak = max(map(abs,out))
    check(peak>100)
    raw = array('h', (round(v*16000/peak) for v in out))
    if sys.byteorder != 'little':
        raw.byteswap()
    buf = io.BytesIO()
    with wave.open(buf,'wb') as wav:
        wav.setparams((1,2,hz,0,'NONE','NONE'))
        wav.writeframes(raw.tobytes())
    return buf.getvalue()
