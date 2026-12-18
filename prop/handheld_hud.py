from hashlib import sha256
import struct


def handheld_hud(src, *, dual=False):
    if sha256(src).hexdigest() != '076d03683f8d4f8de3bbf0551383d921f213abc190085538c242c38fa996b0ad':
        raise ValueError("Requires the original E1 gameScene.arc")
    b = bytearray(src)

    def pane(p, name, dx=0, dy=0, scale=None, hidden=False):
        if b[p+12:p+28].split(bytes(1))[0].decode() != name:
            raise ValueError("Unexpected HUD pane " + name)
        if hidden:
            # Keep named panes and child bindings for the native counters.
            b[p+8] &= 0xfe
            scale = 0
        if dx or dy:
            x, y = struct.unpack_from('>ff', b, p+36)
            struct.pack_into('>ff', b, p+36, x+dx, y+dy)
        if scale is not None:
            struct.pack_into('>ff', b, p+60, scale, scale)

    if dual:
        pane(0x137c, 'N_left_00', hidden=True)
        pane(0x1ff4, 'N_collection_00', hidden=True)
        pane(0x251c, 'N_score_00', hidden=True)
        # N_coin_00 already has 0.75 scale. Align the inner icon and
        # digit centres with the clock instead of moving the whole HUD.
        pane(0x1dfc, 'N_areaCoin_00', -3.6, 35.5, 1.10)
        pane(0x1ea4, 'P_coin_00', scale=0.64)
        pane(0x1f24, 'T_coin_00', 8, 8.75, 1.1)
        pane(0x265c, 'P_timer_00', -3, 1.6)
    else:
        pane(0x1328, 'N_areaZanki_00', 5, 0, 1.10)
        pane(0x1dfc, 'N_areaCoin_00', 5, -4, 1.10)
        pane(0x24c8, 'N_areaScore_00', -7, 0, 1.10)
    pane(0x2608, 'N_time_00', -2, 0, 1.10)
    return b
