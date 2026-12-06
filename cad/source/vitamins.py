"""
Purchased ("vitamin") parts, modelled to datasheet dimensions.
Each function returns a cq.Workplane in a documented local frame.
Threads are not modelled (standard practice); all envelopes are true size.
"""
import math
import cadquery as cq
from params import *

# ---------------------------------------------------------------- basics
def cyl(d, h, z0=0.0):
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2).extrude(h)

def tube(D, d, h, z0=0.0):
    return cq.Workplane("XY").workplane(offset=z0).circle(D / 2).circle(d / 2).extrude(h)

def rod(d, L):
    """Rod along +Z, z = 0..L, 0.5 mm end chamfers."""
    return cyl(d, L).faces(">Z or <Z").edges().chamfer(0.5)

# ---------------------------------------------------------------- linear bearings
def lm_uu(spec):
    """LMxUU along +Z, z = 0..L, with retaining-ring grooves."""
    d, D, L = spec["d"], spec["D"], spec["L"]
    b = tube(D, d, L)
    if "groove_B" in spec:
        gB, gW, gD = spec["groove_B"], spec["groove_W"], spec["groove_D1"]
        for zc in ((L - gB) / 2, (L + gB) / 2):
            ring = tube(D + 1, gD, gW, zc - gW / 2)
            b = b.cut(ring)
    return b

def lm8uu():
    return lm_uu(LM8UU)

def lm6uu():
    return lm_uu(dict(d=6, D=12, L=19, groove_B=13.5, groove_W=1.1, groove_D1=11.5))

# ---------------------------------------------------------------- 2020 T-slot extrusion
def ext2020(L):
    """2020 T-slot (B-type, slot 6), along +Z, z = 0..L, centred on XY origin."""
    s = 10.0
    prof = (cq.Workplane("XY").rect(20, 20).extrude(L)
            .edges("|Z").fillet(1.0))
    slot_open, slot_in, depth_neck, depth_in = 6.2, 11.0, 1.8, 6.1
    for ang in (0, 90, 180, 270):
        neck = cq.Workplane("XY").center(s - depth_neck / 2, 0).rect(depth_neck + 0.01, slot_open).extrude(L)
        cav = (cq.Workplane("XY").polyline([
            (s - depth_neck, -slot_in / 2), (s - depth_neck, slot_in / 2),
            (s - depth_in + 1.6, slot_in / 2 - 2.4), (s - depth_in, 3.0),
            (s - depth_in, -3.0), (s - depth_in + 1.6, -slot_in / 2 + 2.4)]).close().extrude(L))
        cut = neck.union(cav).rotate((0, 0, 0), (0, 0, 1), ang)
        prof = prof.cut(cut)
    prof = prof.cut(cyl(4.2, L))
    return prof

# ---------------------------------------------------------------- motion
def nema17(L=None):
    """NEMA17 stepper. Origin at the mounting face centre, body below (-Z), shaft +Z."""
    n = NEMA17
    L = L or n["L"]
    body = (cq.Workplane("XY").rect(n["W"], n["W"]).extrude(-L)
            .edges("|Z").chamfer(4.0))
    # end caps darker band is cosmetic; keep single solid
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(cyl(n["hole_d"] - 0.5, 4.5, -4.5).translate((sx * n["hole_sp"] / 2, sy * n["hole_sp"] / 2, 0)))
    boss = cyl(n["boss_D"], n["boss_H"])
    shaft = cyl(n["shaft_D"], n["shaft_L"]).cut(
        cq.Workplane("XY").center(2.0 + 1.25, 0).rect(2.5, 6).extrude(15).translate((0, 0, n["shaft_L"] - 15)))
    conn = cq.Workplane("XY").box(16, 7, 8).translate((0, -n["W"] / 2 - 3.0, -L + 5))
    return body.union(boss).union(shaft).union(conn)

def gt2_pulley(hub_up=True):
    """GT2 20T 5 mm bore pulley, origin at the bottom face, axis +Z, z = 0..16."""
    p = PULLEY
    hub = cyl(p["hub_D"], p["hub_L"])
    fl1 = cyl(p["flange_D"], p["flange_T"], p["hub_L"])
    teeth = cyl(p["teeth_D"], p["teeth_W"], p["hub_L"] + p["flange_T"])
    fl2 = cyl(p["flange_D"], p["flange_T"], p["hub_L"] + p["flange_T"] + p["teeth_W"])
    b = hub.union(fl1).union(teeth).union(fl2)
    # set-screw bosses
    b = b.cut(cq.Workplane("YZ").circle(1.5).extrude(9).translate((0, 0, p["hub_L"] / 2)))
    b = b.cut(cyl(5.0, p["L"]))
    if hub_up:
        b = b.mirror("XY").translate((0, 0, p["L"]))
    return b

def pulley_teeth_center(hub_up=True):
    """Z of the tooth band centre measured from the pulley bottom face."""
    p = PULLEY
    tc = p["hub_L"] + p["flange_T"] + p["teeth_W"] / 2
    return p["L"] - tc if hub_up else tc

def gt2_idler():
    """GT2 20T idler, 3 mm bore. Origin at bottom face, z = 0..8.5."""
    i = IDLER
    b = cyl(i["flange_D"], i["flange_T"])
    b = b.union(cyl(i["body_D"], i["L"] - 2 * i["flange_T"], i["flange_T"]))
    b = b.union(cyl(i["flange_D"], i["flange_T"], i["L"] - i["flange_T"]))
    return b.cut(cyl(i["bore"], i["L"]))

# ---------------------------------------------------------------- fasteners
SHCS = {3: dict(dk=5.5, k=3.0, s=2.5), 4: dict(dk=7.0, k=4.0, s=3.0), 5: dict(dk=8.5, k=5.0, s=4.0)}
NUT = {3: dict(af=5.5, m=2.4, m_ny=4.0), 4: dict(af=7.0, m=3.2, m_ny=5.0), 5: dict(af=8.0, m=4.0, m_ny=5.0)}

def shcs(M, L):
    """Socket head cap screw. Origin at underside of head; head +Z, shank -Z."""
    h = SHCS[M]
    head = cyl(h["dk"], h["k"]).edges(">Z").fillet(0.3)
    head = head.cut(cq.Workplane("XY").polygon(6, h["s"] / math.cos(math.pi / 6)).extrude(h["k"] * 0.6)
                    .translate((0, 0, h["k"] * 0.4)))
    shank = cyl(M, L, -L)
    return head.union(shank)

def bhcs(M, L):
    """Button head screw (ISO 7380). Origin at underside of head."""
    dk, k = {3: (5.7, 1.65), 4: (7.6, 2.2), 5: (9.5, 2.75)}[M]
    head = cq.Workplane("XY").circle(dk / 2).extrude(k).faces(">Z").edges().fillet(k * 0.8)
    return head.union(cyl(M, L, -L))

def grub(M, L):
    return cyl(M, L).cut(cq.Workplane("XY").polygon(6, 1.5 / math.cos(math.pi / 6)).extrude(1.2).translate((0, 0, L - 1.2)))

def hex_nut(M, nyloc=False):
    """Hex nut, origin at bottom face."""
    n = NUT[M]
    h = n["m_ny"] if nyloc else n["m"]
    nut = cq.Workplane("XY").polygon(6, n["af"] / math.cos(math.pi / 6)).extrude(h)
    return nut.cut(cyl(M, h))

def washer(M):
    d2, t = {3: (7.0, 0.5), 4: (9.0, 0.8), 5: (10.0, 1.0)}[M]
    return tube(d2, M + 0.2, t)

def heat_insert_m3():
    """M3 x 5.7 brass heat-set insert, OD 4.6. Origin at top face, body -Z."""
    b = tube(4.6, 3.0, 5.7, -5.7)
    for z in (-1.5, -4.2):
        b = b.cut(tube(5.0, 4.2, 0.8, z - 0.4))
    return b

def tnut_m5():
    """Drop-in (hammer) T-nut for 2020 slot 6. Origin at the slot opening plane,
    body extends -Z into the slot."""
    body = (cq.Workplane("XY").box(10, 6.0, 4.0).translate((0, 0, -2.0 - 1.8)))
    neck = cq.Workplane("XY").box(10, 5.8, 1.8).translate((0, 0, -0.9))
    return body.union(neck).cut(cyl(5, 6, -6))

def tnut_m3():
    body = (cq.Workplane("XY").box(10, 6.0, 4.0).translate((0, 0, -2.0 - 1.8)))
    neck = cq.Workplane("XY").box(10, 5.8, 1.8).translate((0, 0, -0.9))
    return body.union(neck).cut(cyl(3, 6, -6))

def corner_bracket_2020():
    """Cast 2020 L-bracket (2028 type): 20 x 28 x 28, 4 mm wall. Origin at the inner
    corner, legs along +X and +Y, height +Z."""
    t = 4.0
    leg1 = cq.Workplane("XY").box(28, t, 20, centered=False)
    leg2 = cq.Workplane("XY").box(t, 28, 20, centered=False)
    gus = (cq.Workplane("XZ").polyline([(t, 0), (24, 0), (t, 20 - 0.0)]).close().extrude(-24)
           .translate((0, 0, 0)))
    b = leg1.union(leg2)
    b = b.cut(cq.Workplane("XZ").center(18, 10).circle(2.75).extrude(-t))
    b = b.cut(cq.Workplane("YZ").center(18, 10).circle(2.75).extrude(t))
    return b

# ---------------------------------------------------------------- springs
def spring(OD, wire, free_L, coils):
    """Helical compression spring, axis +Z, z = 0..free_L, closed ends approximated."""
    r = (OD - wire) / 2
    pitch = free_L / coils
    helix = cq.Wire.makeHelix(pitch, free_L - wire, r).translate(cq.Vector(0, 0, wire / 2))
    start = helix.startPoint()
    tangent = helix.tangentAt(0)
    plane = cq.Plane(origin=start, xDir=cq.Vector(0, 0, 1).cross(tangent).normalized(), normal=tangent)
    prof = cq.Workplane(plane).circle(wire / 2)
    s = prof.sweep(cq.Workplane().add(helix), isFrenet=True)
    return s

# ---------------------------------------------------------------- belts
def belt_strip(p0, p1, z_center):
    """Straight belt span between two XY points, 6 x 1.4 mm, at height z_center."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.05:
        return None
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    b = cq.Workplane("XY").box(L, BELT_T, BELT_W).translate((L / 2, 0, 0))
    return b.rotate((0, 0, 0), (0, 0, 1), ang).translate((x0, y0, z_center))

def belt_arc(c, r, a0, a1, z_center):
    """Belt wrapped on a pulley: arc from angle a0 to a1 (deg, CCW positive)."""
    if abs(a1 - a0) < 0.5:
        return None
    ri, ro = r - BELT_T / 2, r + BELT_T / 2
    span = a1 - a0
    a_start = min(a0, a1)
    ring = (cq.Workplane("XY").circle(ro).circle(ri).extrude(BELT_W).translate((0, 0, -BELT_W / 2)))
    wedge_pts = [(0, 0)]
    n = max(4, int(abs(span) / 10) + 1)
    for i in range(n + 1):
        a = math.radians(a_start + abs(span) * i / n)
        wedge_pts.append((2 * ro * math.cos(a), 2 * ro * math.sin(a)))
    wedge = cq.Workplane("XY").polyline(wedge_pts).close().extrude(BELT_W + 2).translate((0, 0, -BELT_W / 2 - 1))
    return ring.intersect(wedge).translate((c[0], c[1], z_center))

# ---------------------------------------------------------------- electronics & misc
def mg90s():
    """MG90S micro servo. Origin at the output shaft axis, at the top of the case
    (mounting-tab plane ~ case top - 4.6). Body hangs -Z, shaft +Z. Case 22.8 x 12.2."""
    case = cq.Workplane("XY").box(22.8, 12.2, 22.7).translate((-5.9, 0, -22.7 / 2))
    tabs = cq.Workplane("XY").box(32.2, 12.2, 2.5).translate((-5.9, 0, -4.6 - 1.25))
    for sx in (-1, 1):
        tabs = tabs.cut(cyl(2.0, 3).translate((-5.9 + sx * 13.9, 0, -7.5)))
    top = cyl(11.8, 4.0).translate((0, 0, 0)).union(cyl(6.0, 4.0).translate((-5.5, 0, 0)))
    shaft = cyl(4.8, 3.2, 4.0)
    return case.union(tabs).union(top).union(shaft)

def servo_horn_single():
    """Stock single-arm horn: hub d7 x 3.9, arm 17 mm. Origin at horn hub bottom."""
    hub = cyl(7.0, 3.9)
    arm = cq.Workplane("XY").polyline([(0, -3.5), (17, -2.0), (17, 2.0), (0, 3.5)]).close().extrude(1.6)
    return hub.union(arm)

def tcrt5000(leads=True):
    """TCRT5000 reflective sensor, bare part (10.2 x 5.8 x 7). Origin at sensing face
    centre, body +Z (above), face looks -Z."""
    b = cq.Workplane("XY").box(10.2, 5.8, 7.0).translate((0, 0, 3.5))
    if not leads:
        return b
    leads = cq.Workplane("XY").box(7.6, 2.6, 6).translate((0, 0, 10.0))
    return b.union(leads)

def tcrt5000_module():
    """TCRT5000 breakout PCB 32 x 10.5 x 1.6 with sensor at one end (face -Z)."""
    pcb = cq.Workplane("XY").box(32, 10.5, 1.6).translate((0, 0, 7.0 + 0.8))
    sens = cq.Workplane("XY").box(10.2, 5.8, 7.0).translate((-10.5, 0, 3.5))
    pot = cq.Workplane("XY").box(6.5, 6.5, 4.5).translate((4.0, 0, 7.0 + 1.6 + 2.25))
    hdr = cq.Workplane("XY").box(2.6, 10.2, 8.5).translate((14.5, 0, 7.0 + 1.6 + 4.25))
    return pcb.union(sens).union(pot).union(hdr)

def microswitch():
    """Miniature lever microswitch (SS-5GL / KW10 subminiature): 12.8 x 5.8 x 6.5,
    holes 2.3 @ 6.5 pitch. Origin at body centre; actuator on +X face, lever +Y."""
    body = cq.Workplane("XY").box(12.8, 5.8, 6.5)
    for x in (-3.25, 3.25):
        body = body.cut(cq.Workplane("XZ").center(x, -1.0).circle(1.15).extrude(3).translate((0, 3, 0)).union(
            cq.Workplane("XZ").center(x, -1.0).circle(1.15).extrude(-3).translate((0, -3, 0))))
    lever = cq.Workplane("XY").box(13.0, 0.4, 3.5).translate((1.0, 3.4, 1.2)).rotate((6.4, 3.4, 0), (6.4, 3.4, 1), 8)
    pins = cq.Workplane("XY").box(9, 0.6, 3.5).translate((0, 0, -4.9))
    return body.union(lever).union(pins)

def tact_12():
    """12 x 12 x 7.3 tactile switch with round 12 mm cap stem. Origin at PCB top."""
    b = cq.Workplane("XY").box(12, 12, 3.6).translate((0, 0, 1.8))
    stem = cyl(3.5, 3.7, 3.6)
    return b.union(stem)

def pcb(w, l, t=1.6):
    return cq.Workplane("XY").box(w, l, t).translate((0, 0, t / 2))

def esp32_s3_devkit():
    """ESP32-S3-DevKitC-1: 69.3 x 25.4 PCB, module, 2 USB-C, pin headers down."""
    b = pcb(25.4, 69.3)
    mod = cq.Workplane("XY").box(18, 25.5, 3.2).translate((0, 69.3 / 2 - 14, 1.6 + 1.6))
    usb1 = cq.Workplane("XY").box(9, 7.5, 3.3).translate((-6, -69.3 / 2 + 3.2, 1.6 + 1.65))
    usb2 = cq.Workplane("XY").box(9, 7.5, 3.3).translate((6, -69.3 / 2 + 3.2, 1.6 + 1.65))
    hdr = cq.Workplane("XY").box(2.54, 55.9, 8.5).translate((-11.4, -2, -4.25)).union(
        cq.Workplane("XY").box(2.54, 55.9, 8.5).translate((11.4, -2, -4.25)))
    return b.union(mod).union(usb1).union(usb2).union(hdr)

def tmc2209_stick():
    """StepStick TMC2209 module 15.2 x 20.3 with heatsink, pins down."""
    b = pcb(15.2, 20.3)
    hs = cq.Workplane("XY").box(9, 9, 5).translate((0, 0, 1.6 + 2.5))
    hdr = cq.Workplane("XY").box(2.54, 20.3, 8.5).translate((-6.35, 0, -4.25)).union(
        cq.Workplane("XY").box(2.54, 20.3, 8.5).translate((6.35, 0, -4.25)))
    return b.union(hs).union(hdr)

def module_box(w, l, h, t=1.6):
    """Generic breakout: PCB plus a component envelope of height h."""
    return pcb(w, l, t).union(cq.Workplane("XY").box(w * 0.7, l * 0.7, h).translate((0, 0, t + h / 2)))

def ws2812_strip(n, pitch=16.67):
    """60 LED/m WS2812B strip, 10 mm wide."""
    L = n * pitch
    s = cq.Workplane("XY").box(L, 10, 0.3).translate((0, 0, 0.15))
    for i in range(n):
        s = s.union(cq.Workplane("XY").box(5, 5, 1.6).translate((-L / 2 + pitch * (i + 0.5), 0, 0.3 + 0.8)))
    return s

def magnet_disc(d, t):
    return cyl(d, t)

def drag_chain_link():
    """7 x 7 mm (inner) cable chain link, pitch 15. Origin at link pivot, chain runs +X."""
    outer = cq.Workplane("XY").box(17, 11.5, 10.5).edges("|Y").fillet(2.0).translate((7.5, 0, 0))
    inner = cq.Workplane("XY").box(19, 7.2, 7.0).translate((7.5, 0, 0))
    return outer.cut(inner)
