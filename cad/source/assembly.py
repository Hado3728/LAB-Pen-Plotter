"""
Builds the full machine in the export pose. Returns a list of part records:
  dict(name, shape (cq.Shape in world coords), color (r,g,b,a), kind, bom, group)
kind: 'printed' | 'vitamin' | 'acrylic'
"""
import math
import cadquery as cq
from params import *
import vitamins as V
import printed as P

COL = {
    "white": (0.93, 0.93, 0.91, 1), "graphite": (0.23, 0.25, 0.27, 1), "teal": (0.13, 0.70, 0.63, 1),
    "tpu": (0.12, 0.12, 0.13, 1), "clear": (0.80, 0.92, 0.95, 0.35), "alu": (0.78, 0.80, 0.82, 1),
    "steel": (0.62, 0.64, 0.66, 1), "chrome": (0.86, 0.88, 0.90, 1), "black": (0.08, 0.08, 0.09, 1),
    "brass": (0.80, 0.62, 0.25, 1), "pcb": (0.05, 0.35, 0.18, 1), "belt": (0.10, 0.10, 0.10, 1),
    "motor": (0.20, 0.21, 0.22, 1), "pen": (0.17, 0.31, 0.62, 1), "bed": (0.10, 0.11, 0.12, 1),
    "paper": (0.98, 0.98, 0.96, 1), "spring": (0.70, 0.72, 0.75, 1), "servo": (0.10, 0.12, 0.40, 1),
    "magnet": (0.55, 0.56, 0.58, 1), "led": (0.95, 0.95, 0.95, 1),
}

def rot(wp, *rs):
    for ax, deg in rs:
        v = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[ax] if isinstance(ax, str) else ax
        wp = wp.rotate((0, 0, 0), v, deg)
    return wp

class Build:
    def __init__(self):
        self.parts = []
        self.counts = {}

    def add(self, name, wp, color, kind, bom=None, group="misc", t=(0, 0, 0)):
        shp = wp.val() if isinstance(wp, cq.Workplane) else wp
        if hasattr(wp, "vals") and isinstance(wp, cq.Workplane) and len(wp.vals()) > 1:
            shp = cq.Compound.makeCompound(wp.vals())
        if t != (0, 0, 0):
            shp = shp.translate(cq.Vector(*t))
        n = self.counts.get(name, 0)
        self.counts[name] = n + 1
        uname = name if n == 0 else f"{name}_{n + 1}"
        self.parts.append(dict(name=uname, shape=shp, color=COL[color] if isinstance(color, str) else color,
                               kind=kind, bom=bom or name, group=group))

# ---------------------------------------------------------------- screw helpers
def screw_down(b, M, L, x, y, z_head, group, kind="shcs"):
    s = V.shcs(M, L) if kind == "shcs" else V.bhcs(M, L)
    b.add(f"M{M}x{L}_{kind.upper()}", s, "steel", "vitamin", f"Screw M{M}x{L} {kind.upper()} (ISO 4762)" if kind == "shcs" else f"Screw M{M}x{L} button head (ISO 7380)", group, (x, y, z_head))

def screw_up(b, M, L, x, y, z_head, group):
    s = rot(V.shcs(M, L), ("X", 180))
    b.add(f"M{M}x{L}_SHCS", s, "steel", "vitamin", f"Screw M{M}x{L} SHCS (ISO 4762)", group, (x, y, z_head))

def screw_axis(b, M, L, head_pt, direction, group, kind="shcs"):
    s = V.shcs(M, L) if kind == "shcs" else V.bhcs(M, L)
    r = {"+X": ("Y", -90), "-X": ("Y", 90), "+Y": ("X", 90), "-Y": ("X", -90)}[direction]
    b.add(f"M{M}x{L}_{kind.upper()}", rot(s, r), "steel", "vitamin",
          f"Screw M{M}x{L} SHCS (ISO 4762)" if kind == "shcs" else f"Screw M{M}x{L} button head (ISO 7380)", group, head_pt)

def insert_at(b, x, y, z_top, group, direction="-Z"):
    i = V.heat_insert_m3()
    r = {"-Z": None, "+Z": ("X", 180), "+Y": ("X", 90), "-Y": ("X", -90), "+X": ("Y", -90), "-X": ("Y", 90)}[direction]
    if r:
        i = rot(i, r)
    b.add("insert_M3", i, "brass", "vitamin", "Heat-set insert M3 x 5.7 (OD 4.6)", group, (x, y, z_top))

def nut_at(b, M, x, y, z0, group, nyloc=False, axis="Z"):
    n = V.hex_nut(M, nyloc)
    if axis == "X":
        n = rot(n, ("Z", 30), ("Y", 90))
    elif axis == "Y":
        n = rot(n, ("X", -90))
    b.add(f"nut_M{M}{'_nyloc' if nyloc else ''}", n, "steel", "vitamin",
          f"Nut M{M}{' nyloc (DIN 985)' if nyloc else ' (DIN 934)'}", group, (x, y, z0))

def washer_at(b, M, x, y, z0, group):
    b.add(f"washer_M{M}", V.washer(M), "steel", "vitamin", f"Washer M{M} (DIN 125)", group, (x, y, z0))

def tnut_at(b, x, y, z_open, group, up=False, axis_rot=None, M=5):
    t = V.tnut_m5() if M == 5 else V.tnut_m3()
    if up:
        t = rot(t, ("X", 180))
    if axis_rot:
        t = rot(t, *axis_rot)
    b.add(f"tnut_M{M}", t, "steel", "vitamin", f"T-nut M{M}, 2020 slot 6 (drop-in)", group, (x, y, z_open))

# ---------------------------------------------------------------- belts
def belt_loops():
    """Returns [(z, [shapes])] for belts A and B at the export pose."""
    r = R_P
    yg, xc = YG, XC
    hw = CARR_W / 2
    out = []
    cL = (IDLER_BLOCK_X[0], yg + r)
    cR = (IDLER_BLOCK_X[1], yg + r)
    # ---- belt A (lower, all CCW wraps)
    zA = BELT_A_Z
    cMA = (IDLER_BLOCK_X[1], Y_BACK_EL)
    cIA = (IDLER_BLOCK_X[0], Y_FRONT_EL)
    d = (cIA[0] - cMA[0], cIA[1] - cMA[1]); L = math.hypot(*d); d = (d[0] / L, d[1] / L)
    n = (d[1], -d[0]); th = math.degrees(math.atan2(n[1], n[0])) % 360
    A = [
        V.belt_strip((xc + hw - 2, yg), (cR[0], yg), zA),
        V.belt_arc(cR, r, 270, 360, zA),
        V.belt_strip((cR[0] + r, cR[1]), (cMA[0] + r, cMA[1]), zA),
        V.belt_arc(cMA, r, 0, th, zA),
        V.belt_strip((cMA[0] + r * n[0], cMA[1] + r * n[1]), (cIA[0] + r * n[0], cIA[1] + r * n[1]), zA),
        V.belt_arc(cIA, r, th, 180, zA),
        V.belt_strip((cIA[0] - r, cIA[1]), (cL[0] - r, cL[1]), zA),
        V.belt_arc(cL, r, 180, 270, zA),
        V.belt_strip((cL[0], yg), (xc - hw + 2, yg), zA),
    ]
    out.append((zA, [s for s in A if s is not None]))
    # ---- belt B (upper, all CW wraps)
    zB = BELT_B_Z
    cMB = (IDLER_BLOCK_X[0], Y_BACK_EL)
    cIB = (IDLER_BLOCK_X[1], Y_FRONT_EL)
    d = (cIB[0] - cMB[0], cIB[1] - cMB[1]); L = math.hypot(*d); d = (d[0] / L, d[1] / L)
    n = (-d[1], d[0]); th = math.degrees(math.atan2(n[1], n[0])) % 360
    Bs = [
        V.belt_strip((xc - hw + 2, yg), (cL[0], yg), zB),
        V.belt_arc(cL, r, 180, 270, zB),
        V.belt_strip((cL[0] - r, cL[1]), (cMB[0] - r, cMB[1]), zB),
        V.belt_arc(cMB, r, th, 180, zB),
        V.belt_strip((cMB[0] + r * n[0], cMB[1] + r * n[1]), (cIB[0] + r * n[0], cIB[1] + r * n[1]), zB),
        V.belt_arc(cIB, r, 0, th, zB),
        V.belt_strip((cIB[0] + r, cIB[1]), (cR[0] + r, cR[1]), zB),
        V.belt_arc(cR, r, -90, 0, zB),
        V.belt_strip((cR[0], yg), (xc + hw - 2, yg), zB),
    ]
    out.append((zB, [s for s in Bs if s is not None]))
    return out

def belt_lengths():
    """Approximate loop lengths (mm) for cutting the belts, incl. 2 x 40 mm grip tails."""
    res = {}
    for z, segs in belt_loops():
        tot = 0.0
        for s in segs:
            bb = s.val().BoundingBox()
            tot += s.val().Volume() / (BELT_W * BELT_T)
        res[z] = tot + 80.0
    return res

# ---------------------------------------------------------------- the build
def build(include_lid=True, include_paper=True):
    b = Build()
    yg, xc = YG, XC
    G = (0, yg, 0)            # gantry-local -> world
    C = (xc, yg, 0)           # carriage-local -> world

    # ======================== FRAME
    for i, x0 in enumerate(SIDE_BEAM_X):
        L = SIDE_BEAM_Y[1] - SIDE_BEAM_Y[0]
        b.add("ext2020_side", rot(V.ext2020(L), ("X", -90)), "alu", "vitamin",
              f"2020 T-slot extrusion, {L:.0f} mm (side, ends tapped M5)", "frame",
              (x0 + 10, SIDE_BEAM_Y[0], BEAM_Z0 + 10))
    Lf = FRONT_BEAM_X[1] - FRONT_BEAM_X[0]
    b.add("ext2020_front", rot(V.ext2020(Lf), ("Y", 90)), "alu", "vitamin",
          f"2020 T-slot extrusion, {Lf:.0f} mm (front/rear, both ends tapped M5)", "frame",
          (FRONT_BEAM_X[0], FRONT_BEAM_Y + 10, BEAM_Z0 + 10))
    b.add("ext2020_rear", rot(V.ext2020(Lf), ("Y", 90)), "alu", "vitamin",
          f"2020 T-slot extrusion, {Lf:.0f} mm (front/rear, both ends tapped M5)", "frame",
          (REAR_BEAM_X[0], REAR_BEAM_Y + 10, BEAM_Z0 + 10))
    # blind end-tap joints: M5x30 BHCS through the side beam into the cross-beam ends
    for (yy) in (FRONT_BEAM_Y + 10, REAR_BEAM_Y + 10):
        screw_axis(b, 5, 30, (SIDE_BEAM_X[0], yy, BEAM_Z0 + 10), "+X", "frame", "bhcs")
        screw_axis(b, 5, 30, (SIDE_BEAM_X[1] + EXT, yy, BEAM_Z0 + 10), "-X", "frame", "bhcs")
    # rear inside corner brackets (2028) + screws
    for s in (0, 1):
        x = FRONT_BEAM_X[0] if s == 0 else FRONT_BEAM_X[1]
        cb = V.corner_bracket_2020()
        cb = rot(cb, ("Z", -90)) if s == 0 else rot(cb, ("Z", 180))
        b.add("corner_bracket_2028", cb, "alu", "vitamin", "2020 corner bracket 2028 (cast, 28x28x20)", "frame",
              (x, REAR_BEAM_Y, BEAM_Z0))
        sx = 1 if s == 0 else -1
        screw_axis(b, 5, 8, (x + sx * 18, REAR_BEAM_Y - 4, BEAM_Z0 + 10), "+Y", "frame", "bhcs")
        tnut_at(b, x + sx * 18, REAR_BEAM_Y, BEAM_Z0 + 10, "frame", axis_rot=[("X", 90)])
        screw_axis(b, 5, 8, (x + sx * 4, REAR_BEAM_Y - 18, BEAM_Z0 + 10), "-X" if s == 0 else "+X", "frame", "bhcs")
        tnut_at(b, x, REAR_BEAM_Y - 18, BEAM_Z0 + 10, "frame",
                axis_rot=[("Z", 90), ("Y", 90 if s == 0 else -90)])

    # front posts + feet + screws
    b.add("post_front_L", P.post_front("L"), "white", "printed", group="frame")
    b.add("post_front_R", P.post_front("R"), "white", "printed", group="frame")
    for x in (0.0, W - POST):
        b.add("foot_tpu", P.foot(), "tpu", "printed", group="frame", t=(x, 0, 0))
    for (x, y) in ((16, 10), (16, 23), (W - 16, 23)):
        screw_up(b, 5, 12, x, y, 36.0, "frame")
        tnut_at(b, x, y, BEAM_Z0, "frame", up=True, axis_rot=[("Z", 90)])
    for s in (0, 1):
        xm = (lambda x: x) if s == 0 else (lambda x: W - x)
        hx = 4.0 if s == 0 else W - 4.0
        screw_axis(b, 3, 25, (hx + (M3_HEAD_H if s == 0 else -M3_HEAD_H), 8.5, 80.5), "+X" if s == 0 else "-X", "frame")
        nut_at(b, 3, xm(28 - M3_NUT_H) if s == 0 else W - 28, 8.5, 80.5, "frame", axis="X")
    # button / light ring / PCB in the right post
    b.add("button_cap", P.button_cap(), "graphite", "printed", group="ui")
    b.add("light_ring", P.light_ring(), "clear", "printed", "Light ring diffuser (clear PETG)", group="ui")
    bx, bz = W - 15.0, 24.0
    pcbw = rot(V.pcb(22, 22), ("X", 90))
    b.add("ui_pcb", pcbw, "pcb", "vitamin", "UI PCB 22x22 (perfboard): 12x12 tact switch + 2x WS2812B-5050", "ui",
          (bx, 12.5, bz))
    b.add("tact_switch", rot(V.tact_12(), ("X", 90)), "black", "vitamin", "Tactile switch 12x12x7.3 mm", "ui",
          (bx, 10.9, bz))
    for dx in (-9.5, 9.5):
        b.add("ws2812b_5050", V.pcb(5, 5, 1.6).translate((0, 0, 0)).rotate((0, 0, 0), (1, 0, 0), 90), "led",
              "vitamin", "WS2812B 5050 LED", "ui", (bx + dx, 10.9, bz))

    # Y rods
    for x in ROD_Y_X:
        b.add("rod_8x400", rot(V.rod(ROD_D, ROD_Y_LEN), ("X", -90)), "chrome", "vitamin",
              "Linear rod 8 mm x 400 mm, hardened chrome (h6)", "motion", (x, ROD_Y_Y0, ROD_Y_Z))

    # Y endstop
    b.add("microswitch", rot(V.microswitch(), ("Y", -90)), "black", "vitamin",
          "Microswitch SS-5GL / KW10 subminiature, lever", "ui", (24.75, FRONT_CLAMP_Y1 - 2.95, 69.4))
    for x in (16 - 3.25, 16 + 3.25):
        screw_axis(b, 2, 8, (x, FRONT_CLAMP_Y1 + 0.5, 64.6), "-Y", "ui") if False else None

    for z in (69.4 - 3.25, 69.4 + 3.25):
        b.add("M2x8_selftap", rot(V.cyl(2.0, 8.0, -8.0).union(V.cyl(3.6, 1.2)), ("X", 90)), "steel", "vitamin",
              "Screw M2x8 pan head, self-tapping", "ui", (23.75, FRONT_CLAMP_Y1 + 1.2, z)) if False else None
    # ======================== REAR CORNERS / IDLERS
    b.add("rear_corner_L", P.rear_corner("L"), "white", "printed", group="frame")
    b.add("rear_corner_R", P.rear_corner("R"), "white", "printed", group="frame")
    for s in (0, 1):
        mx = (lambda x: x) if s == 0 else (lambda x: W - x)
        for (x, y, rz) in ((16.0, 411.0, 90), (38.0, REAR_BEAM_Y + 10.0, 0)):
            screw_down(b, 5, 12, mx(x), y, 68.0, "frame")
            tnut_at(b, mx(x), y, BEAM_Z1, "frame", axis_rot=[("Z", rz)] if rz else None)
        hx = 4.0 if s == 0 else W - 4.0
        screw_axis(b, 3, 25, (hx + (M3_HEAD_H if s == 0 else -M3_HEAD_H), RC_Y0 + 4, 82.0) if False else
                   (hx + (M3_HEAD_H if s == 0 else -M3_HEAD_H), P.RC_Y0 + 4.0, 82.0),
                   "+X" if s == 0 else "-X", "frame")
        nut_at(b, 3, 28.0 if s == 0 else W - 30.7, P.RC_Y0 + 4.0, 82.0, "frame", axis="X")
    # idler A (rear-left), single support into insert
    ix, iy = IDLER_BLOCK_X[0], Y_FRONT_EL
    insert_at(b, ix, iy, BLOCK_Z1, "belts")
    washer_at(b, 3, ix, iy, BLOCK_Z1, "belts")
    b.add("idler_gt2_20T", V.gt2_idler(), "steel", "vitamin", "GT2 20T idler, 3 mm bore, 6 mm belt", "belts",
          (ix, iy, IDLER_A_Z0))
    washer_at(b, 3, ix, iy, IDLER_A_Z0 + IDLER["L"], "belts")
    screw_down(b, 3, 14, ix, iy, IDLER_A_Z0 + IDLER["L"] + 0.5, "belts")
    # idler B (rear-right), double supported
    ix = IDLER_BLOCK_X[1]
    washer_at(b, 3, ix, iy, IDLER_B_Z0 - 0.5, "belts")
    b.add("idler_gt2_20T", V.gt2_idler(), "steel", "vitamin", "GT2 20T idler, 3 mm bore, 6 mm belt", "belts",
          (ix, iy, IDLER_B_Z0))
    washer_at(b, 3, ix, iy, IDLER_B_Z0 + IDLER["L"], "belts")
    screw_down(b, 3, 30, ix, iy, 126.75, "belts")
    nut_at(b, 3, ix, iy, 94.5, "belts")

    # ======================== MOTORS
    for side, cx, zf in (("B", IDLER_BLOCK_X[0], MOTOR_FACE_B), ("A", IDLER_BLOCK_X[1], MOTOR_FACE_A)):
        b.add("nema17_40", rot(V.nema17(), ("Z", 90 if side == "B" else -90)), "motor", "vitamin",
              "Stepper NEMA17 1.8 deg, 40 mm (17HS4401)", "motors", (cx, Y_BACK_EL, zf))
        pul = V.gt2_pulley(hub_up=True)
        zb = (BELT_B_Z if side == "B" else BELT_A_Z) - V.pulley_teeth_center(True)
        b.add("pulley_gt2_20T", pul, "alu", "vitamin", "GT2 20T pulley, 5 mm bore, 6 mm belt", "motors",
              (cx, Y_BACK_EL, zb))
        b.add(f"motor_plate_{side}", P.motor_plate(side), "white", "printed", group="motors")
        b.add(f"motor_cradle_{side}", P.motor_cradle(side), "white", "printed", group="motors")
        for dx in (-15.5, 15.5):
            for dy in (-15.5, 15.5):
                screw_down(b, 3, 6, cx + dx, Y_BACK_EL + dy, zf + 2.2, "motors")
        wx = 52.0 if side == "B" else W - 52.0
        for yy in (Y_BACK_EL - 11.0, Y_BACK_EL + 13.0):
            insert_at(b, wx, yy, zf, "motors")
            washer_at(b, 3, wx, yy, zf + 4.0, "motors")
            screw_down(b, 3, 10, wx, yy, zf + 4.5, "motors")
        yb = REAR_BEAM_Y + EXT + 0.2
        for x in ((62.0, 82.0) if side == "B" else (W - 62.0, W - 82.0)):
            screw_axis(b, 5, 8, (x, yb + 4.0, BEAM_Z0 + 10), "-Y", "motors")
            tnut_at(b, x, REAR_BEAM_Y + EXT, BEAM_Z0 + 10, "motors", axis_rot=[("X", -90)])
        # tension screw through the back wall into the plate's insert
        insert_at(b, cx, Y_BACK_EL + 24.0, zf + 4.0, "motors", direction="-Y")
        screw_axis(b, 3, 12, (cx, D - 1.5, zf + 4.0), "-Y", "motors")

    # ======================== BELTS
    for z, segs in belt_loops():
        lab = "A" if z == BELT_A_Z else "B"
        shp = cq.Compound.makeCompound([s.val() for s in segs])
        b.add(f"belt_{lab}", shp, "belt", "vitamin", "GT2 belt 6 mm, glass-fibre core", "belts")

    # ======================== GANTRY
    for side in ("L", "R"):
        b.add(f"end_block_{side}", P.end_block(side), "white", "printed", group="gantry", t=G)
        mx = (lambda x: x) if side == "L" else (lambda x: W - x)
        rx = ROD_Y_X[0] if side == "L" else ROD_Y_X[1]
        for y0 in (-25.0, 1.0):
            b.add("lm8uu", rot(V.lm8uu(), ("X", -90)), "steel", "vitamin", "Linear bearing LM8UU", "gantry",
                  (rx, yg + y0, ROD_Y_Z))
        for y in (-13.0, 13.0):
            screw_down(b, 3, 35, mx(4.5), yg + y, BLOCK_Z1 - M3_HEAD_H, "gantry")
            nut_at(b, 3, mx(4.5), yg + y, BLOCK_Z0, "gantry")
        for s in (-1, 1):
            insert_at(b, mx(36.0), yg + s * ROD_X_DY, BLOCK_Z1, "gantry")
            b.add("grub_M3x8", rot(V.grub(3, 8), ("X", 180)), "black", "vitamin", "Set screw M3x8 (ISO 4026)",
                  "gantry", (mx(36.0), yg + s * ROD_X_DY, ROD_X_Z + 4.08 + 8.0))
        # idler stack (A low, B high) on one M3x25 into an insert
        ix = IDLER_BLOCK_X[0] if side == "L" else IDLER_BLOCK_X[1]
        iy = yg + R_P
        insert_at(b, ix, iy, BLOCK_Z1, "gantry")
        washer_at(b, 3, ix, iy, BLOCK_Z1, "gantry")
        b.add("idler_gt2_20T", V.gt2_idler(), "steel", "vitamin", "GT2 20T idler, 3 mm bore, 6 mm belt", "belts",
              (ix, iy, IDLER_A_Z0))
        for k in range(3):
            washer_at(b, 3, ix, iy, IDLER_A_Z0 + IDLER["L"] + 0.5 * k, "gantry")
        b.add("idler_gt2_20T", V.gt2_idler(), "steel", "vitamin", "GT2 20T idler, 3 mm bore, 6 mm belt", "belts",
              (ix, iy, IDLER_B_Z0))
        washer_at(b, 3, ix, iy, IDLER_B_Z0 + IDLER["L"], "gantry")
        screw_down(b, 3, 25, ix, iy, IDLER_B_Z0 + IDLER["L"] + 0.5, "gantry")
        for y in (-8.0, 8.0):
            xo = 0.0 if side == "L" else W
            insert_at(b, xo, yg + y, 92.0, "gantry", direction="+X" if side == "L" else "-X")
    # X endstop (on the carriage, lever toward -X)
    b.add("microswitch", rot(V.microswitch(), ("Z", 90)), "black", "vitamin",
          "Microswitch SS-5GL / KW10 subminiature, lever", "ui", (xc - CARR_W / 2 + 2.9, yg - 17.5, 111.0))
    # X rods
    for s in (-1, 1):
        b.add("rod_8x350", rot(V.rod(ROD_D, ROD_X_LEN), ("Y", 90)), "chrome", "vitamin",
              "Linear rod 8 mm x 350 mm, hardened chrome (h6)", "motion", (ROD_X_X0, yg + s * ROD_X_DY, ROD_X_Z))

    # ======================== CARRIAGE + PEN LIFT
    b.add("carriage", P.carriage(), "white", "printed", group="carriage", t=C)
    for s in (-1, 1):
        for x0 in (-27.0, 3.0):
            b.add("lm8uu", rot(V.lm8uu(), ("Y", 90)), "steel", "vitamin", "Linear bearing LM8UU", "carriage",
                  (xc + x0, yg + s * ROD_X_DY, ROD_X_Z))
    for x in (-16.0, 16.0):
        screw_axis(b, 3, 40, (xc + x, yg - CARR_DY + M3_HEAD_H, 99.5), "+Y", "carriage")
        nut_at(b, 3, xc + x, yg + CARR_DY - M3_NUT_H, 99.5, "carriage", axis="Y")
    for x in (-SLIDER_ROD_DX, SLIDER_ROD_DX):
        b.add("rod_6x100", V.rod(ROD6_D, ROD6_LEN), "chrome", "vitamin", "Linear rod 6 mm x 100 mm (h6)",
              "penlift", (xc + x, yg + SLIDER_ROD_DY, SLIDER_ROD_Z[0]))
        insert_at(b, xc + x, yg + 40.0, 150.0, "penlift", direction="-Y") if False else None
        b.add("insert_M3", rot(V.heat_insert_m3(), ("X", 90)), "brass", "vitamin",
              "Heat-set insert M3 x 5.7 (OD 4.6)", "penlift", (xc + x, yg + 40.0, 150.0))
        b.add("grub_M3x6", rot(V.grub(3, 6), ("X", 90)), "black", "vitamin", "Set screw M3x6 (ISO 4026)", "penlift",
              (xc + x, yg + 40.0 - 0.5, 150.0)) if False else b.add(
            "grub_M3x6", rot(V.grub(3, 6), ("X", -90)), "black", "vitamin", "Set screw M3x6 (ISO 4026)", "penlift",
            (xc + x, yg + 40.0, 150.0))
        b.add("lm6uu", V.lm6uu(), "steel", "vitamin", "Linear bearing LM6UU", "penlift",
              (xc + x, yg + SLIDER_ROD_DY, SB + 13.0))
        b.add("spring_return", V.spring(9.0, 0.4, SB + 12.0 - 54.0, 9), "spring", "vitamin",
              "Compression spring OD 9 x 0.4 wire x 70 free, ~20 coils (pen-up return)", "penlift",
              (xc + x, yg + SLIDER_ROD_DY, 54.0))
    b.add("slider", P.slider(), "white", "printed", group="penlift", t=C)
    b.add("pen_pad", P.pen_pad(), "tpu", "printed", group="penlift", t=C)
    insert_at(b, xc + 14.0, yg + 46.0, SB + SLIDER_H / 2, "penlift", direction="-X")
    b.add("thumbscrew_M3x12", rot(V.shcs(3, 12), ("X", 90)) if False else rot(V.shcs(3, 12), ("X", -90)), "graphite", "vitamin",
          "Thumb screw M3x12, knurled head", "penlift", (xc, yg + 57.0 + 0.0, SB + SLIDER_H / 2)) if False else None
    ts = rot(V.shcs(3, 10), ("X", 90)).translate((0, 0, 0))
    b.add("thumbscrew_M3x10", ts, "graphite", "vitamin", "Thumb screw M3x10, knurled head (DIN 464)", "penlift",
          (xc, yg + 57.0 + 3.0, SB + SLIDER_H / 2)) if False else b.add(
        "thumbscrew_M3x10", rot(V.shcs(3, 10), ("Y", 90)), "graphite", "vitamin",
        "Thumb screw M3x10, knurled head (DIN 464)", "penlift", (xc + PEN_D / 2 + 2.0 + 10.0, yg + 46.0, SB + SLIDER_H / 2))
    b.add("spring_pressure", V.spring(7.0, 0.6, 9.0, 4), "spring", "vitamin",
          "Compression spring OD 7 x 0.6 wire x 15 free (pen pressure)", "penlift",
          (xc, yg + SLIDER_ROD_DY, SB + SLIDER_H - 5.0))
    b.add("pushrod", P.pushrod(), "white", "printed", group="penlift", t=C)
    b.add("servo_bracket", P.servo_bracket(), "white", "printed", group="penlift", t=C)
    for y in (25.0, 37.0):
        insert_at(b, xc + 14.0, yg + y, 160.0, "penlift")
        screw_down(b, 3, 8, xc + 14.0, yg + y, 164.0, "penlift")
    ya, za = SERVO_AXIS
    sv = V.mg90s().rotate((0, 0, 0), (1, 0, -1), 180)
    b.add("servo_mg90s", sv, "servo", "vitamin", "Servo MG90S (metal gear)", "penlift",
          (xc + SERVO_X_SHAFT, yg + ya, za))
    arm, pin = P.servo_arm()
    b.add("servo_arm", arm, "graphite", "printed", group="penlift", t=C)
    for dz in (-13.9, 13.9):
        b.add("M2x8_screw", rot(V.shcs(2, 8) if 2 in V.SHCS else V.cyl(2, 8), ("Y", 0)), "steel", "vitamin",
              "Screw M2x8 self-tapping (servo tabs)", "penlift", (0, 0, 0)) if False else None
    for dz in (-13.9, 13.9):
        s2 = rot(V.cyl(2.0, 8.0).union(V.cyl(3.6, 1.5, 8.0)), ("Y", -90))
        b.add("M2x8_selftap", s2, "steel", "vitamin", "Screw M2x8 pan head, self-tapping", "penlift",
              (xc + SERVO_X_SHAFT + 4.6 + 2.5 + 4.0 + 1.5, yg + ya, za + 5.9 + dz))
    pin_s = rot(V.cyl(2.0, 9.0).union(V.cyl(3.6, 1.5, 9.0)), ("Y", -90))
    b.add("M2x10_pin", pin_s, "steel", "vitamin", "Screw M2x10 pan head (servo arm pin)", "penlift",
          (xc + 6.8 + 1.5 + 9.0 - 9.0 + 1.5, yg + pin[0], pin[1])) if False else b.add(
        "M2x10_pin", rot(V.cyl(2.0, 10.0), ("Y", -90)).union(rot(V.cyl(3.6, 1.5), ("Y", 90))), "steel", "vitamin",
        "Screw M2x10 pan head (servo arm pin)", "penlift", (xc + 6.8, yg + pin[0], pin[1]))
    # line-scan sensor in the slider fin
    b.add("tcrt5000", rot(V.tcrt5000(), ("Z", 90)), "black", "vitamin", "TCRT5000 reflective sensor (bare)", "penlift",
          (xc - 13.0, yg + 46.0, SB - 42.0))
    # pen
    pen = V.cyl(PEN_D, PEN_LEN - 12).translate((0, 0, 12)).union(
        cq.Workplane("XY").circle(1.0).workplane(offset=12).circle(PEN_D / 2).loft())
    b.add("pen", pen, "pen", "vitamin", "Pen (user supplied, 7-12 mm barrel)", "penlift", (xc, yg + PEN_DY, PEN_TIP_Z))

    # ======================== CABLE CHAIN
    for k in (0, 1):
        b.add(f"chain_tray_{k + 1}of2", P.chain_tray(k), "white", "printed", group="cable")
    for y in (90.0, 210.0, 330.0):
        b.add("chain_tray_bracket", P.chain_tray_bracket(y), "white", "printed", group="cable")
        screw_axis(b, 5, 8, (SIDE_BEAM_X[0] - 3.0, y, 52.0), "+X", "cable")
        tnut_at(b, SIDE_BEAM_X[0], y, 52.0, "cable", axis_rot=[("Z", 90), ("Y", -90)])
        for yy in (y - 4, y + 4):
            b.add("M2.5x6_selftap", V.cyl(2.5, 6, -6).union(V.cyl(4.5, 1.5)), "steel", "vitamin",
                  "Screw M2.5x6 pan head, self-tapping", "cable", (-11.0, yy, P.TRAY_Z - 0.6))
        for yy in (y - 4, y + 4):
            screw_up(b, 3, 8, -8.0, yy, P.TRAY_Z - 6.0, "cable") if False else None
    b.add("chain_end_bracket", P.chain_end_bracket(), "white", "printed", group="cable", t=G)
    for y in (-8.0, 8.0):
        screw_axis(b, 3, 6, (-5.0 + M3_HEAD_H, yg + y, 92.0), "+X", "cable")
    # chain links along a U path: lower run on the tray, R18 bend, upper run to the moving bracket
    Rb, pitch = 18.0, 15.0
    zl = P.TRAY_Z + 5.25
    zu = zl + 2 * Rb
    ym = yg - 12.0                       # last pivot just in front of the moving bracket arm
    yfix = 380.0
    nlinks = 26
    Lc = nlinks * pitch
    yb = (yfix + ym - (Lc - math.pi * Rb)) / 2.0
    xch = (P.TRAY_X[0] + P.TRAY_X[1]) / 2
    Ll = yfix - yb
    for k in range(nlinks):
        s_ = k * pitch
        if s_ <= Ll:
            (yy, zz), ang = (yfix - s_, zl), 180.0
        elif s_ <= Ll + math.pi * Rb:
            a = (s_ - Ll) / Rb
            (yy, zz), ang = (yb - Rb * math.sin(a), zl + Rb - Rb * math.cos(a)), 180.0 - math.degrees(a)
        else:
            (yy, zz), ang = (yb + (s_ - Ll - math.pi * Rb), zu), 0.0
        lk = rot(V.drag_chain_link(), ("Z", 90), ("X", ang))
        b.add("chain_link", lk, "graphite", "vitamin", "Cable chain 7x7 mm, R18 (per link)", "cable",
              (xch, yy, zz))

    # ======================== TOWER
    b.add("tower_left", P.tower_left(), "white", "printed", group="tower")
    b.add("tower_right", P.tower_right(), "white", "printed", group="tower")
    b.add("tower_cover_L", P.tower_cover("L"), "white", "printed", group="tower")
    b.add("tower_cover_R", P.tower_cover("R"), "white", "printed", group="tower")
    for (y, z) in P.TOWER_SPLIT_PTS:
        screw_axis(b, 3, 8, (P.SPLIT - 6.0 + M3_HEAD_H, y, z), "+X", "tower")
        insert_at(b, P.SPLIT, y, z, "tower", direction="+X")
    for px in (70.0, 150.0, W - 70.0, W - 150.0):
        screw_up(b, 5, 12, px, REAR_BEAM_Y + 10, BEAM_Z0 - 6.0, "tower")
        tnut_at(b, px, REAR_BEAM_Y + 10, BEAM_Z0, "tower", up=True)
    b.add("light_pipe", P.light_pipe(), "clear", "printed", "Light pipe (clear PETG)", group="tower")
    b.add("led_holder", P.led_holder(), "graphite", "printed", group="tower")
    b.add("ws2812_strip_8", rot(V.ws2812_strip(8), ("X", 90)), "pcb", "vitamin",
          "WS2812B strip, 60 LED/m, 8 LEDs (133 mm), 10 mm wide", "tower", (W / 2, TOWER_Y0 + 9.0, 99.0))
    for x in (111.0, W - 111.0):
        insert_at(b, x, TOWER_Y0 + 9.0, 99.0, "tower", direction="-Y")
        screw_axis(b, 3, 8, (x, TOWER_Y0 + 12.0, 99.0), "-Y", "tower")
    for x in (111.0, W - 111.0):
        insert_at(b, x, TOWER_Y0 + 9.0, 99.0, "tower", direction="-Y") if False else b.add(
            "insert_M3", rot(V.heat_insert_m3(), ("X", -90)), "brass", "vitamin", "Heat-set insert M3 x 5.7 (OD 4.6)",
            "tower", (x, TOWER_Y0 + 3.0 + 5.7, 99.0)) if False else None
    # electronics
    EB = P.EB_Y
    b.add("mainboard_tray", P.mainboard_tray(), "graphite", "printed", group="electronics")
    for (x, y) in ((75.0, EB - 17.5), (165.0, EB - 17.5), (75.0, EB + 17.5), (165.0, EB + 17.5)):
        insert_at(b, x, y, WALL + 5.0, "electronics")
        screw_down(b, 3, 6, x, y, WALL + 8.0, "electronics")
    bz = WALL + 14.0
    b.add("perfboard_100x50", V.pcb(100, 50), "pcb", "vitamin", "Perfboard 100x50 mm (mainboard carrier)",
          "electronics", (120.0, EB, bz))
    for (x, y) in ((80.0, EB - 12.5), (160.0, EB - 12.5), (80.0, EB + 12.5), (160.0, EB + 12.5)):
        b.add("M2.5x6_selftap", V.cyl(2.5, 6, -6).union(V.cyl(4.5, 1.5, 1.6)), "steel", "vitamin",
              "Screw M2.5x6 pan head, self-tapping", "electronics", (x, y, bz))
    b.add("esp32_s3_devkitc1", rot(V.esp32_s3_devkit(), ("Z", 90)), "pcb", "vitamin",
          "ESP32-S3-DevKitC-1 (N8R8) on 2x 1x22 female headers", "electronics", (106.65, EB + 11.5, bz + 1.6 + 8.5))
    for y in (EB - 12.5, EB + 10.5):
        b.add("tmc2209", V.tmc2209_stick(), "pcb", "vitamin", "TMC2209 StepStick driver (UART) + heatsink",
              "electronics", (157.0, y, bz + 1.6 + 8.5))
    b.add("fram_mb85rc256v", V.module_box(20, 17.8, 1.2), "pcb", "vitamin", "FRAM breakout MB85RC256V (I2C, 32 KB)",
          "electronics", (95.0, EB - 13.0, bz + 1.6))
    # power: USB-C PD trigger + 5 V buck on a cradle at the back wall
    b.add("power_cradle", P.B(215.0, 292.0, 432.0, D - WALL - 0.2, WALL, 16.75).cut(
        P.B(218.0, 289.0, 435.0, D - WALL - 3.2, WALL + 2.0, 16.8)), "graphite", "printed", group="electronics")
    pd = V.pcb(13.0, 34.0).union(cq.Workplane("XY").box(9.0, 7.5, 3.3).translate((0, 17.0 - 3.75 + 0.5, 1.6 + 1.65)))
    b.add("usbc_pd_trigger", pd, "pcb", "vitamin", "USB-C PD trigger board, 12 V fixed (IP2721 / CH224K)",
          "electronics", (255.0, D - WALL - 17.9, 16.75))
    b.add("buck_mp1584", V.module_box(17.0, 22.0, 4.0), "pcb", "vitamin", "Buck converter MP1584EN, set to 5 V",
          "electronics", (230.0, 448.0, 16.75))
    # pen dock
    b.add("pen_dock", P.pen_dock(), "white", "printed", group="tower")
    b.add("dock_cap_tpu", P.dock_cap_tpu(), "tpu", "printed", group="tower")
    for x in (DOCK_XY[0] - 8.0, DOCK_XY[0] + 8.0):
        screw_axis(b, 3, 20, (x, DOCK_XY[1] - 9.0 + M3_HEAD_H, 7.5), "+Y", "tower")
        insert_at(b, x, TOWER_Y0, 7.5, "tower", direction="+Y")
        b.add("insert_M3", rot(V.heat_insert_m3(), ("X", -90)), "brass", "vitamin",
              "Heat-set insert M3 x 5.7 (OD 4.6)", "tower", (x, TOWER_Y0 - 0.0, 16.0)) if False else None
    # ======================== BED
    for ix in (0, 1):
        for iy in (0, 1):
            b.add(f"bed_carrier_{ix}{iy}", P.bed_carrier_tile(ix, iy), "graphite", "printed", group="bed")
    b.add("bed_plate", P.bed_plate(), "bed", "acrylic", "Bed plate, 3 mm black cast acrylic, laser cut + engraved", "bed")
    for (x, y) in P.PIN_PTS[:2]:
        b.add("sheet_pin", P.sheet_pin(x, y), "teal", "printed", group="bed")
    b.add("corner_stop", P.corner_stop(), "teal", "printed", group="bed")
    for (x, y) in P.MAGNET_PTS:
        b.add("magnet_button", P.magnet_button(x, y), "graphite", "printed", group="bed")
        b.add("magnet_10x3", V.magnet_disc(10, 3), "magnet", "vitamin", "Neodymium magnet disc 10x3 mm N52", "bed",
              (x, y, PAPER_Z + 0.1))
        b.add("magnet_10x3", V.magnet_disc(10, 3), "magnet", "vitamin", "Neodymium magnet disc 10x3 mm N52", "bed",
              (x, y, BED_CARRIER_H - 3.05))
    for (x, y) in P.SENSOR_PTS:
        b.add("tcrt5000", rot(V.tcrt5000(leads=False), ("X", 180)), "black", "vitamin",
              "TCRT5000 reflective sensor (bare)", "bed", (x, y, BED_CARRIER_H - 0.1))
    if include_paper:
        b.add("paper_A4", P.B(A4_X0, A4_X0 + A4[0], A4_Y0, A4_Y0 + A4[1], PAPER_Z, PAPER_Z + 0.1).cut(
            cq.Workplane("XY").pushPoints([(x, y) for (x, y) in P.PIN_PTS[:2]]).circle(3.0).extrude(1).translate(
                (0, 0, PAPER_Z - 0.5))), "paper", "vitamin", "A4 record sheet (reference)", "bed")

    # ======================== LID
    if include_lid:
        for (nm, shp) in lid_panels():
            b.add(nm, shp, "clear", "acrylic", "Lid panel, 3 mm clear cast acrylic, laser cut", "lid")
        for hx in P.HINGE_X:
            b.add("hinge_tower_leaf", P.hinge_tower_leaf(hx), "graphite", "printed", group="lid")
            b.add("hinge_lid_leaf", P.hinge_lid_leaf(hx), "graphite", "printed", group="lid")
            for dx in (-16.0, 16.0):
                insert_at(b, hx + dx, TOWER_Y0 + 8.0, TOWER_Z1, "lid")
                screw_down(b, 3, 8, hx + dx, TOWER_Y0 + 8.0, TOWER_Z1 + 2.5, "lid")
            ya, za = P.HINGE_AXIS
            screw_axis(b, 3, 20, (hx - 9.0, ya, za), "+X", "lid")
            nut_at(b, 3, hx + 9.0, ya, za, "lid", nyloc=True, axis="X")
            for dx in (-9.0, 9.0):
                insert_at(b, hx + dx, LID_Y[1], za + 16.0, "lid", direction="+Y")
                screw_axis(b, 3, 6, (hx + dx, LID_Y[1] - LID_T, za + 16.0), "+Y", "lid", "bhcs")
        for side in ("L", "R"):
            b.add(f"lid_rest_{side}", P.lid_rest(side), "graphite", "printed", group="lid")
    return b

# ---------------------------------------------------------------- lid panels (also feed the DXF)
def lid_panel_specs():
    """Each panel: name, size (w, h), plane placement, hole list in panel coords (u, v)."""
    x0, x1 = LID_X
    y0, y1 = LID_Y
    z0, z1 = LID_Z
    t = LID_T
    specs = []
    specs.append(dict(name="lid_top", w=x1 - x0, h=y1 - y0, plane="XY", origin=(x0, y0, z1 - t), holes=[]))
    specs.append(dict(name="lid_front", w=x1 - x0, h=(z1 - t) - z0, plane="XZ", origin=(x0, y0, z0), holes=[]))
    specs.append(dict(name="lid_side_L", w=(y1) - (y0 + t), h=(z1 - t) - z0, plane="YZ", origin=(x0, y0 + t, z0),
                      holes=[]))
    specs.append(dict(name="lid_side_R", w=(y1) - (y0 + t), h=(z1 - t) - z0, plane="YZ", origin=(x1 - t, y0 + t, z0),
                      holes=[]))
    zb0 = P.HINGE_AXIS[1] + 5.0
    holes = []
    for hx in P.HINGE_X:
        for dx in (-9.0, 9.0):
            holes.append((hx + dx - (x0 + t), P.HINGE_AXIS[1] + 16.0 - zb0, 3.4))
    specs.append(dict(name="lid_back", w=(x1 - t) - (x0 + t), h=(z1 - t) - zb0, plane="XZ",
                      origin=(x0 + t, y1 - t, zb0), holes=holes))
    return specs

def lid_panels():
    out = []
    for sp in lid_panel_specs():
        w, h, t = sp["w"], sp["h"], LID_T
        if sp["plane"] == "XY":
            s = P.B(0, w, 0, h, 0, t)
            for (u, v, d) in sp["holes"]:
                s = s.cut(P.CZ(u, v, -0.1, t + 0.1, d))
        elif sp["plane"] == "XZ":
            s = P.B(0, w, 0, t, 0, h)
            for (u, v, d) in sp["holes"]:
                s = s.cut(P.CY(u, v, -0.1, t + 0.1, d))
        else:
            s = P.B(0, t, 0, w, 0, h)
        ox, oy, oz = sp["origin"]
        out.append((sp["name"], s.translate((ox, oy, oz))))
    return out
