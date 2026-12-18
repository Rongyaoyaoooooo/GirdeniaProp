from hashlib import sha256
import struct

# Changes to original E1 panes only. Keep children, shadows and text together.
LAYOUTS = {
    'dateFile': ('d58a8162bae4aa0b5126455923f45d3415026f93e08ca0f6470d13f683176da1',
                 {'RootPane': 1.07}),
    'fileSelectBase': ('79416b1b30a7b9a221a31904faf21aa134919e3461b6ce12e349d698743dc869',
                       {'N_titlePos_00': 1.08, 'N_multiButton_00': 1.07,
                        'N_multiCoin_00': 1.07, 'N_back': 1.08}),
    'corseSelectUIGuide': ('e770850f26aa648201085e5f6279025aa59460f1455191433f00d738a7a47db5',
                           {'N_zanki_00': 1.12, 'N_worldBase_00': 1.12,
                            'N_left_01': 1.10, 'N_left_00': 1.10,
                            'N_guideViewL_00': 1.10}),
    'pauseMenu': ('30452ba4b62bf40b201d9769b11b96a2fec0a09539edb3dbe84ce1245d96dd1a',
                  {'RootPane': 1.15}),
    'corseSelectMenu': ('ac3c3284df506412aca3b10c0ff2e65d22e4c46062a40ebc2156238161cc1a72',
                        {'N_corseSelect_00': 1.10}),
}
PATHS = {f'files/Layout/{name}/{name}.arc': name for name in LAYOUTS}


def enlarge_layout(name, data):
    digest, factors = LAYOUTS[name]
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Expected original E1 {name}.arc')
    out = bytearray(data)
    start = data.index(b'RLYT')
    offset = start + 16
    pending = factors.copy()
    for _ in range(struct.unpack_from('>H', data, start + 14)[0]):
        kind, size = struct.unpack_from('>4sI', data, offset)
        if kind == b'pan1':
            pane = data[offset+12:offset+28].split(b'\0')[0].decode('ascii')
            if pane in pending:
                scale = pending.pop(pane)
                x, y = struct.unpack_from('>ff', data, offset + 60)
                struct.pack_into('>ff', out, offset + 60, x * scale, y * scale)
        offset += size
    if pending:
        raise ValueError(f'Missing panes in {name}: {list(pending)}')
    return out

def dual_menu(name, data):
    # Preserve the actual controls, their geometry and animation bindings.
    # Suppress only the graphics whose options now live on display two.
    out = bytearray(data)
    if name == 'openingTitle':
        if sha256(data).hexdigest() != 'ea64e4082debaa7d5cfa2b2083222aa5edee44327f046a9a1af72b44416b9da5':
            raise ValueError('Expected E1 opening title')
        hidden = {'T_Press_00'}
    elif name == 'corseSelectUIGuide':
        out = bytearray(enlarge_layout(name,data))
        # Keep the HUD and pan arrows. Animation tracks still own the guide parents.
        hidden = {'P_bLeft_030','T_guideViewLS_00','P_bCenter_05','T_guideViewC_00',
                  'P_Right_05','T_guideViewR_00','P_bLeft_00','T_guideViewL_01'}
    elif name == 'fileSelectBase':
        out = bytearray(enlarge_layout(name,data))
        hidden = {'T_title_00','P_copy_00','P_delete_00','T_copy_00','T_delete_01',
                  'P_freeBase_00','P_freeLight_00','P_battleUPs_00','T_multiS_00','T_multi_00',
                  'P_shadow_02','P_battleBase_00','P_battleLight','P_battleUPs',
                  'T_multiS_01','T_multi_01','P_shadow_03','W_multiButton_00','W_multiCoin_00'}
    else:
        raise ValueError(name)
    start = data.index(b'RLYT')
    at = start+16
    for _ in range(struct.unpack_from('>H', data, start+14)[0]):
        kind,size = struct.unpack_from('>4sI',data,at)
        if kind in (b'pic1',b'txt1',b'pan1',b'wnd1'):
            pane = data[at+12:at+28].split(bytes(1))[0].decode('ascii')
            if name=='fileSelectBase' and pane in ('N_fSB_00','N_buttonPos_00','N_back'):
                y=struct.unpack_from('>f',out,at+40)[0]
                struct.pack_into('>f',out,at+40,y+(-36 if pane=='N_fSB_00' else 36))
            if pane in hidden:
                hidden.remove(pane)
                if pane in ('W_multiButton_00','W_multiCoin_00'):
                    # E1 also uses these windows as the selection cursor anchors.
                    # A hidden anchor leaves its shadow at the screen origin.
                    struct.pack_into('>f',out,at+36,2048.0)
                else:
                    out[at+8] &= 254
                    out[at+10] = 0
                    struct.pack_into('>ff',out,at+60,0,0)
        at += size
    if hidden:
        raise ValueError(hidden)
    return out
