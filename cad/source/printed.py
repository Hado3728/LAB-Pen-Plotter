"""
3D-printed parts. Each function returns a cq.Workplane modelled IN ASSEMBLY POSITION.
Frame parts use world coordinates. Gantry parts use world X, and Y relative to the
gantry centre line (yg). Carriage parts use X relative to the carriage centre (xc)
and Y relative to yg. assembly.py applies the pose translation.
PRINT_ORIENT (bottom of file) gives the rotation used for the STL/STEP print files.
"""
import math
import cadquery as cq
from params import *

# ------------------------------------------------------------------ helpers
def B(x0, x1, y0, y1, z0, z1):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def CZ(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))

def CX(y, z, x0, x1, d):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))

def CY(x, z, y0, y1, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))

def HEXZ(x, y, z0, z1, af):
    return cq.Workplane("XY").polygon(6, af / math.cos(math.pi / 6)).extrude(z1 - z0).translate((x, y, z0))

def HEXX(y, z, x0, x1, af):
    return cq.Workplane("YZ").polygon(6, af / math.cos(math.pi / 6)).extrude(x1 - x0).translate((x0, y, z))

def HEXY(x, z, y0, y1, af):
    return cq.Workplane("XZ").polygon(6, af / math.cos(math.pi / 6)).extrude(-(y1 - y0)).translate((x, y0, z))

def mirror_x(wp):
    """Mirror about the machine centre plane x = W/2."""
    return wp.mirror("YZ", basePointVector=(W / 2, 0, 0))

def safe_fillet(wp, sel, r):
    try:
        return wp.edges(sel).fillet(r)
    except Exception:
        return wp

def m3_cb_z(x, y, ztop, depth_head, zbot):
    """M3 SHCS from the top: counterbore + clearance down to zbot."""
    return CZ(x, y, ztop - depth_head, ztop + 0.01, M3_HEAD_D).union(CZ(x, y, zbot, ztop, M3_CLEAR))

def insert_z(x, y, ztop, down=True):
    if down:
        return CZ(x, y, ztop - M3_INSERT_L, ztop + 0.01, M3_INSERT_D)
    return CZ(x, y, ztop - 0.01, ztop + M3_INSERT_L, M3_INSERT_D)

# =================================================================== FRONT POSTS
POST_Z0 = 7.0   # TPU foot underneath, z 0..7

def post_front(side="L"):
    p = B(0, POST, 0, POST, POST_Z0, BEAM_Z1)
    p = safe_fillet(p, "|Z", 2.5)
    # rod clamp tab (also the Y home stop)
    tab = B(4, 28, 0, FRONT_CLAMP_Y1, BEAM_Z1 - 0.01, 84)
    tab = safe_fillet(tab, ">Z and |X", 2.0)
    p = p.union(tab)
    # extrusion pockets (side beam slides in from the back, front beam from the side)
    p = p.cut(B(SIDE_BEAM_X[0] - CLR, SIDE_BEAM_X[0] + EXT + CLR, SIDE_BEAM_Y[0] - CLR, POST + 1,
                BEAM_Z0 - CLR, BEAM_Z1 + 0.01))
    p = p.cut(B(FRONT_BEAM_X[0] - 1, POST + 1, FRONT_BEAM_Y - CLR, FRONT_BEAM_Y + EXT + CLR,
                BEAM_Z0 - CLR, BEAM_Z1 + 0.01))
    # access hole for the blind-joint M5 (side beam -> front beam end)
    p = p.cut(CX(FRONT_BEAM_Y + 10, BEAM_Z0 + 10, -0.01, SIDE_BEAM_X[0] + 0.01, 10.5))
    # Y rod: blind from the back, 4 mm front wall
    p = p.cut(CY(ROD_Y_X[0], ROD_Y_Z, ROD_Y_Y0, FRONT_CLAMP_Y1 + 0.01, ROD_HOLE))
    # pinch slit + M3x25 across it
    p = p.cut(B(ROD_Y_X[0] - 0.6, ROD_Y_X[0] + 0.6, ROD_Y_Y0, FRONT_CLAMP_Y1 + 0.01, ROD_Y_Z, 84.01))
    zc, yc = 80.5, 8.5
    p = p.cut(CX(yc, zc, 3.99, 28.01, M3_CLEAR))
    p = p.cut(CX(yc, zc, 3.99, 4 + M3_HEAD_H, M3_HEAD_D))
    p = p.cut(HEXX(yc, zc, 28 - M3_NUT_H, 28.01, M3_NUT_AF))
    # TPU foot socket
    p = p.cut(B(2, POST - 2, 2, POST - 2, POST_Z0 - 0.01, POST_Z0 + 3))
    # M5 into the side-beam bottom slot (hidden under the foot)
    ys = (10.0, 23.0) if side == "L" else (23.0,)
    for y in ys:
        p = p.cut(CZ(16, y, POST_Z0 - 0.01, 36, M5_HEAD_D))
        p = p.cut(CZ(16, y, 35.9, BEAM_Z0 + 0.01, M5_CLEAR))
    if side == "L":
        # Y endstop microswitch, standing on end beside the rod, lever toward +Y,
        # solder lugs exit the tab's outer (+X) face
        p = p.cut(B(21.3, 28.01, FRONT_CLAMP_Y1 - 6.1, FRONT_CLAMP_Y1 + 0.01, 62.9, 75.9))
        for z in (69.4 - 3.25, 69.4 + 3.25):
            p = p.cut(CY(23.75, z, 2.0, FRONT_CLAMP_Y1, 1.8))   # M2 self-tap
        return p
    # ---- right post: mirror, then the button/LED features on the front face
    p = mirror_x(p)
    bx, bz = W - 15.0, 24.0
    p = p.cut(CY(bx, bz, -0.01, 3.01, 12.4))                # button cap bore
    p = p.cut(CY(bx, bz, -0.01, 1.51, 22.4))                # light ring recess
    for dx in (-9.0, 9.0):
        p = p.cut(CY(bx + dx, bz, 1.4, 3.01, 3.5))          # LED light holes behind ring
    p = p.cut(B(W - 27, W - 3, 3, 18, POST_Z0 - 0.01, 38))   # electronics cavity (open to foot)
    for x in (W - 27.9, W - 3.1):                            # PCB guide grooves
        p = p.cut(B(x - 0.9, x + 0.9, 10.7, 12.7, POST_Z0, 38))
    p = p.cut(CZ(W - 14, 12, 37.9, BEAM_Z0 + 0.01, 6.0))    # wire hole into beam slot
    return p

def foot():
    f = B(0, POST, 0, POST, 0, POST_Z0)
    f = safe_fillet(f, "|Z", 2.5)
    f = f.union(B(2 + CLR, POST - 2 - CLR, 2 + CLR, POST - 2 - CLR, POST_Z0 - 0.01, POST_Z0 + 2.8))
    return f

def button_cap():
    bx, bz = W - 15.0, 24.0
    c = CY(bx, bz, -0.3, 3.2, 12.0)
    c = c.union(CY(bx, bz, 3.2, 4.2, 15.0))
    c = c.cut(CY(bx, bz, 2.0, 4.21, 3.8))          # socket for the 3.5 mm tact stem
    return c.faces("<Y").edges().fillet(0.8)

def light_ring():
    bx, bz = W - 15.0, 24.0
    return CY(bx, bz, 0.0, 1.5, 22.0).cut(CY(bx, bz, -0.1, 1.6, 13.0))

# =================================================================== REAR CORNER BLOCKS
RC_Y0, RC_Y1 = TOWER_Y0 + WALL, TOWER_Y0 + WALL + 20.0    # 397..417

def rear_corner(side="L"):
    p = B(4, 44, RC_Y0, RC_Y1, BEAM_Z1, BLOCK_Z1)
    p = safe_fillet(p, "|Z", 2.0)
    rx = ROD_Y_X[0]
    p = p.cut(CY(rx, ROD_Y_Z, RC_Y0 - 0.01, ROD_Y_Y0 + ROD_Y_LEN + 1.0, ROD_HOLE))
    p = p.cut(B(rx - 0.6, rx + 0.6, RC_Y0 - 0.01, ROD_Y_Y0 + ROD_Y_LEN + 1.0, ROD_Y_Z, 86))
    yc, zc = RC_Y0 + 4.0, 82.0
    p = p.cut(CX(yc, zc, 3.99, 34, M3_CLEAR))
    p = p.cut(CX(yc, zc, 3.99, 4 + M3_HEAD_H, M3_HEAD_D))
    p = p.cut(HEXX(yc, zc, 28, 30.7, M3_NUT_AF).union(B(28, 30.7, yc - M3_NUT_AF / 2, yc + M3_NUT_AF / 2, zc, BLOCK_Z1 + 0.01)))
    # M5 into side-beam top slot and rear-beam top slot
    for (x, y) in ((16.0, 411.0), (38.0, REAR_BEAM_Y + 10.0)):
        p = p.cut(CZ(x, y, 68.0, BLOCK_Z1 + 0.01, M5_HEAD_D))
        p = p.cut(CZ(x, y, BEAM_Z1 - 0.01, 68.01, M5_CLEAR))
    ix = IDLER_BLOCK_X[0]
    if side == "L":
        p = p.cut(insert_z(ix, Y_FRONT_EL, BLOCK_Z1))
        return p
    p = mirror_x(p)
    ix = IDLER_BLOCK_X[1]
    # lower boss + outboard column + top arm: idler B supported on both ends
    p = p.union(CZ(ix, Y_FRONT_EL, BLOCK_Z1 - 0.01, IDLER_B_Z0 - 0.5, 8.0))
    p = p.union(B(W - 17.0, W - 4.0, RC_Y0, RC_Y1 - 4, BLOCK_Z1 - 0.01, 126.75))
    arm = B(ix - 10.0, W - 4.0, Y_FRONT_EL - 7.0, Y_FRONT_EL + 7.0, IDLER_B_Z0 + IDLER["L"] + 0.5, 126.75)
    p = p.union(safe_fillet(arm, "|Z", 3.0))
    p = p.cut(CZ(ix, Y_FRONT_EL, 94.0, 126.8, M3_CLEAR))
    p = p.cut(HEXZ(ix, Y_FRONT_EL, 94.5, 97.2, M3_NUT_AF).union(
        B(ix - M3_NUT_AF / 2, ix + M3_NUT_AF / 2, RC_Y0 - 0.01, Y_FRONT_EL, 94.5, 97.2)))
    return p

# =================================================================== GANTRY END BLOCKS (y rel. yg)
def end_block(side="L"):
    p = B(0, BLOCK_W, -BLOCK_L / 2, BLOCK_L / 2, BLOCK_Z0, BLOCK_Z1)
    p = safe_fillet(p, "|Z", 3.0)
    rx = ROD_Y_X[0]
    p = p.cut(CY(rx, ROD_Y_Z, -BLOCK_L / 2 - 0.01, BLOCK_L / 2 + 0.01, LM8UU_BORE))
    p = p.cut(B(-0.01, rx - 6.0, -BLOCK_L / 2 - 0.01, BLOCK_L / 2 + 0.01, ROD_Y_Z - 0.5, ROD_Y_Z + 0.5))
    for y in (-13.0, 13.0):
        p = p.cut(m3_cb_z(4.5, y, BLOCK_Z1, M3_HEAD_H, BLOCK_Z0 - 0.01))
        p = p.cut(HEXZ(4.5, y, BLOCK_Z0 - 0.01, BLOCK_Z0 + M3_NUT_H, M3_NUT_AF))
    for s in (-1, 1):
        p = p.cut(CX(s * ROD_X_DY, ROD_X_Z, ROD_X_X0 - 4.0, BLOCK_W + 0.01, ROD_HOLE))
        p = p.cut(insert_z(36.0, s * ROD_X_DY, BLOCK_Z1))
        p = p.cut(CZ(36.0, s * ROD_X_DY, ROD_X_Z, BLOCK_Z1, M3_CLEAR))
    p = p.cut(insert_z(IDLER_BLOCK_X[0], R_P, BLOCK_Z1))
    # cable-chain bracket inserts on the outer face (used on the left block)
    for y in (-8.0, 8.0):
        p = p.cut(CX(y, 92.0, -0.01, M3_INSERT_L, M3_INSERT_D))
    return p if side == "L" else mirror_x(p)

# =================================================================== CARRIAGE (x rel xc, y rel yg)
def carriage():
    hw = CARR_W / 2
    p = B(-hw, hw, -CARR_DY, CARR_DY, CARR_Z0, CARR_Z1)
    p = safe_fillet(p, "|Z", 3.0)
    # rear fork for the pen-lift rods
    for s in (-1, 1):
        p = p.union(B(s * 22, s * hw, CARR_DY - 0.01, 40, 48, 160))
    p = p.union(B(-hw, hw, CARR_DY - 0.01, 39.5, 48, 54))
    p = p.union(B(-hw, hw, CARR_DY - 0.01, 40, 140, 160))
    # LM8UU bores + pinch slits + clamp screws
    for s in (-1, 1):
        p = p.cut(CX(s * ROD_X_DY, ROD_X_Z, -hw - 0.01, hw + 0.01, LM8UU_BORE))
        p = p.cut(B(-hw - 0.01, hw + 0.01, s * ROD_X_DY - 0.5, s * ROD_X_DY + 0.5, 94.0, 103.0))
    for x in (-16.0, 16.0):
        p = p.cut(CY(x, 99.5, -CARR_DY - 0.01, CARR_DY + 0.01, M3_CLEAR))
        p = p.cut(CY(x, 99.5, -CARR_DY - 0.01, -CARR_DY + M3_HEAD_H, M3_HEAD_D))
        p = p.cut(HEXY(x, 99.5, CARR_DY - M3_NUT_H, CARR_DY + 0.01, M3_NUT_AF))
    # belt tooth-grip channels, both belts, both sides
    for zb in (BELT_A_Z, BELT_B_Z):
        for s in (-1, 1):
            ch = B(s * 6.0, s * (hw + 0.01), -2.8, 2.8, zb - 3.6, zb + 3.6)
            post = B(s * 9.0, s * (hw - 3.0), -0.8, 0.8, zb - 3.6, zb + 3.6)
            p = p.cut(ch).union(post)
    # pen-lift rods: blind in bottom ear, through the top block
    for x in (-SLIDER_ROD_DX, SLIDER_ROD_DX):
        p = p.cut(CZ(x, SLIDER_ROD_DY, SLIDER_ROD_Z[0], 54.01, ROD6_D + 0.1))
        p = p.cut(CZ(x, SLIDER_ROD_DY, 139.99, 160.01, ROD6_D + 0.1))
        p = p.cut(CY(x, 150.0, 34.0, 40.01, M3_INSERT_D))    # rod set-screw inserts
    # pushrod guide
    p = p.cut(B(-3.2, 3.2, SLIDER_ROD_DY - 3.2, SLIDER_ROD_DY + 3.2, 139.99, 160.01))
    # servo bracket inserts
    for y in (25.0, 37.0):
        p = p.cut(insert_z(14.0, y, 160.0))
    # X endstop microswitch on the left face (lever toward -X, hits the left end block)
    ey, ez = -17.5, 111.0
    p = p.cut(B(-hw - 0.01, -hw + 6.0, ey - 6.6, ey + 6.6, ez - 3.4, ez + 3.4))
    p = p.cut(B(-hw + 2.9 - 0.7, -hw + 2.9 + 0.7, ey - 5.0, ey + 5.0, ez - 7.0, ez - 3.3))
    for y in (ey - 3.25, ey + 3.25):
        p = p.cut(CX(y, ez - 1.0, -hw - 0.01, -hw + 12.0, 1.8))
    # cable tie slots on the fork
    p = p.cut(B(-hw - 0.01, -22 + 0.01, 30, 33, 118, 121))
    return p

def servo_bracket():
    xs = SERVO_X_SHAFT
    tab_x = xs + 4.6 + 2.5              # far side of the mounting tabs
    ya, za = SERVO_AXIS
    zc = za + 5.9                       # case centre (case runs upward from the shaft)
    base = B(10.0, 30.0, 18.0, 44.0, 160.0, 164.0)
    plate = B(tab_x, tab_x + 4.0, 16.0, 46.0, 160.0, zc + 18.5)
    p = base.union(plate)
    p = p.cut(B(tab_x - 0.01, tab_x + 4.01, ya - 6.1 - 0.3, ya + 6.1 + 0.3, zc - 11.4 - 0.3, zc + 11.4 + 0.3))
    for dz in (-13.9, 13.9):
        p = p.cut(CX(ya, zc + dz, tab_x - 0.01, tab_x + 4.01, 1.8))
    for y in (25.0, 37.0):
        p = p.cut(CZ(14.0, y, 159.99, 164.01, M3_CLEAR))
    for y0 in (18.0, 40.0):
        g = (cq.Workplane("XZ").polyline([(10.5, 164), (tab_x, 164), (tab_x, 178)]).close().extrude(-4.0)
             .translate((0, y0, 0)))
        p = p.union(g)
    return p

def servo_arm(phi_deg=-65.0):
    """Custom single arm on the MG90S spline (replaces the stock horn), with a 2 mm pin
    that rides in the pushrod yoke. Arm plane x = 4.0..6.8 (rel. xc)."""
    ya, za = SERVO_AXIS
    r = SERVO_ARM_R
    phi = math.radians(phi_deg)
    py, pz = ya - r * math.cos(phi), za + r * math.sin(phi)
    hub = CX(ya, za, 4.0, 6.8, 8.0)
    L = math.hypot(py - ya, pz - za)
    ang = math.degrees(math.atan2(pz - za, py - ya))
    bar = (cq.Workplane("YZ").center(L / 2, 0).rect(L, 5.0).extrude(2.8)
           .rotate((0, 0, 0), (1, 0, 0), ang).translate((4.0, ya, za)))
    tip = CX(py, pz, 4.0, 6.8, 5.0)
    a = hub.union(bar).union(tip)
    a = a.cut(CX(ya, za, 3.99, 6.81, 4.7))       # spline bore (press on the 4.8 spline)
    a = a.cut(CX(py, pz, 3.99, 6.81, 1.7))       # M2 pin, self-tap
    return a, (py, pz)

# =================================================================== PEN SLIDER (x rel xc, y rel yg)
def slider(sb=None):
    """Pen slider. Pen clamp: pen pressed into a 90 deg V (on -X) by a thumb screw from +X,
    so nothing sticks out behind the pen toward the tower."""
    sb = SB if sb is None else sb
    st = sb + SLIDER_H
    p = B(-20, 20, 23, 40, sb, st)
    p = p.union(B(-11, 14, 39.9, 53.0, sb, st))
    p = safe_fillet(p, "|Z", 1.5)
    apex = -5.0 * math.sqrt(2)          # a 10 mm pen sits centred on x = 0
    v = (cq.Workplane("XY").polyline([(apex, 46.0), (apex + 16, 62.0), (apex + 16, 30.0)]).close()
         .extrude(SLIDER_H + 0.02).translate((0, 0, sb - 0.01)))
    p = p.cut(v.intersect(B(apex, 8.0, 40.0, 52.0, sb - 0.02, st + 0.02)))
    p = p.cut(CX(46.0, sb + SLIDER_H / 2, 7.99, 14.01, M3_INSERT_D))       # thumb-screw insert
    for x in (-SLIDER_ROD_DX, SLIDER_ROD_DX):
        p = p.cut(CZ(x, SLIDER_ROD_DY, sb + 13.0, st + 0.01, LM6UU_BORE))
        p = p.cut(CZ(x, SLIDER_ROD_DY, sb - 0.01, sb + 13.01, 6.8))
        p = p.cut(CZ(x, SLIDER_ROD_DY, sb - 0.01, sb + 12.0, 9.8))
    p = p.cut(CZ(0, SLIDER_ROD_DY, st - 5.0, st + 0.01, 7.6))              # pressure-spring seat
    fin = B(-17.0, -9.0, 40.0, 52.0, sb - 42.0, sb + 0.01)                 # line-scan sensor fin
    p = p.union(fin)
    p = p.cut(B(-13 - 3.05, -13 + 3.05, 46 - 5.25, 46 + 5.25, sb - 42.01, sb - 35.0))
    p = p.cut(B(-14.6, -11.4, 41.9, 50.1, sb - 35.01, sb + 0.02))
    return p

def pen_pad(sb=None):
    sb = SB if sb is None else sb
    return B(PEN_D / 2, PEN_D / 2 + 2.0, 41.5, 50.5, sb + 5.0, sb + SLIDER_H - 5.0)

def pushrod(sb=None):
    sb = SB if sb is None else sb
    zb = sb + SLIDER_H - 5.0 + 9.0           # spring seated (5 deep) and compressed to 9 mm
    ytop = 160.5 + (zb - (SB + SLIDER_H + 4.0))
    y0 = SLIDER_ROD_DY
    p = B(-3.0, 3.0, y0 - 3.0, y0 + 3.0, zb, ytop)
    p = p.union(CZ(0, y0, zb, zb + 3.0, 7.0))
    p = p.cut(CZ(0, y0, zb - 0.01, zb + 2.0, 5.0))           # spring locator
    yoke = B(-3.0, 3.0, 6.0, y0 + 3.0, ytop, ytop + 8.0)
    p = p.union(yoke)
    p = p.cut(B(-3.01, 3.01, 8.5, 23.6, ytop + 4.0 - 1.15, ytop + 4.0 + 1.15))
    return p

# =================================================================== MOTOR CRADLES + PLATES
def motor_plate(side="B", slide=0.0):
    """Sliding motor plate. side B = rear-left (upper belt), A = rear-right."""
    cx = IDLER_BLOCK_X[0] if side == "B" else IDLER_BLOCK_X[1]
    zf = MOTOR_FACE_B if side == "B" else MOTOR_FACE_A
    cy = Y_BACK_EL + slide
    x0, x1 = (3.3, 56.0) if side == "B" else (W - 56.0, W - 3.3)
    p = B(x0, x1, cy - 21.5, cy + 21.5, zf, zf + 4.0)
    p = safe_fillet(p, "|Z", 2.0)
    p = p.cut(CZ(cx, cy, zf - 0.01, zf + 4.01, 22.6))
    for dx in (-15.5, 15.5):
        for dy in (-15.5, 15.5):
            p = p.cut(CZ(cx + dx, cy + dy, zf - 0.01, zf + 4.01, M3_CLEAR))
            p = p.cut(CZ(cx + dx, cy + dy, zf + 2.2, zf + 4.01, M3_HEAD_D))
    wx = 52.0 if side == "B" else W - 52.0
    for yy in (Y_BACK_EL - 11.0, Y_BACK_EL + 13.0):
        slot = (cq.Workplane("XY").slot2D(3.4 + 4.0, 3.4, 90).extrude(4.02)
                .translate((wx, yy + 2.0 - slide, zf - 0.01)))
        p = p.cut(slot)
    # tension boss on the back edge: insert along +Y, clearance continues 6 mm deeper
    boss = B(cx - 6, cx + 6, cy + 15.0, cy + 24.0, zf, zf + 8.0)
    p = p.union(safe_fillet(boss, "|Y and >Z", 2.0))
    p = p.cut(CY(cx, zf + 4.0, cy + 18.0, cy + 24.01, M3_INSERT_D))
    p = p.cut(CY(cx, zf + 4.0, cy + 12.0, cy + 18.01, M3_CLEAR))
    p = p.cut(CZ(cx, cy, zf - 0.01, zf + 4.01, 22.6))
    return p

def motor_cradle(side="B"):
    """Fixed cradle: wall beside the motor (carries the plate inserts) and a front
    plate bolted to the rear beam's back slot with 2x M5."""
    zf = MOTOR_FACE_B if side == "B" else MOTOR_FACE_A
    yb = REAR_BEAM_Y + EXT + 0.2
    if side == "B":
        p = B(48.0, 56.0, 417.6, 462.0, WALL, zf).union(B(48.0, 56.0, yb, 417.61, WALL, 95.0))
        p = p.union(B(48.0, 90.0, yb, yb + 4.0, BEAM_Z0, BEAM_Z1))
        p = p.union(B(48.0, 62.0, yb, 462.0, WALL, WALL + 4))
        xs = (62.0, 82.0)
    else:
        p = B(W - 56.0, W - 48.0, 417.6, 462.0, WALL, zf).union(B(W - 56.0, W - 48.0, yb, 417.61, WALL, min(95.0, zf - 0.2)))
        p = p.union(B(W - 90.0, W - 48.0, yb, yb + 4.0, BEAM_Z0, BEAM_Z1))
        p = p.union(B(W - 62.0, W - 48.0, yb, 462.0, WALL, WALL + 4))
        xs = (W - 62.0, W - 82.0)
    for x in xs:
        p = p.cut(CY(x, BEAM_Z0 + 10, yb - 0.01, yb + 4.01, M5_CLEAR))
    wx = 52.0 if side == "B" else W - 52.0
    for yy in (Y_BACK_EL - 11.0, Y_BACK_EL + 13.0):
        p = p.cut(insert_z(wx, yy, zf))
    x0, x1 = (48.0, 56.0) if side == "B" else (W - 56.0, W - 48.0)
    p = p.cut(B(x0 - 0.01, x1 + 0.01, 428, 450, 20, zf - 12))     # motor connector / wire window
    return p

# =================================================================== TOWER
TW = TOWER_Y0
SPLIT = W / 2
EB_Y = 440.0     # electronics board centre (y)

def _tower_base():
    """Left half x 0..187, side-agnostic features only."""
    y0, y1 = TW, D
    z1 = TOWER_Z1 - 3.0
    t = B(0, SPLIT, y0, y1, 0, z1)
    t = safe_fillet(t, "|Z and <X", 5.0)
    t = t.cut(B(WALL, SPLIT + 1, y0 + WALL, y1 - WALL, WALL, z1 + 1))
    # beam window in the front wall (rear beam + side beam pass through)
    t = t.cut(B(SIDE_BEAM_X[0] - CLR, SPLIT + 1, y0 - 0.01, y0 + WALL + 0.01, BEAM_Z0 - CLR, BEAM_Z1 + CLR))
    # Y rod hole and belt slot
    t = t.cut(CY(ROD_Y_X[0], ROD_Y_Z, y0 - 0.01, y0 + WALL + 0.01, ROD_D + 1.0))
    t = t.cut(B(BELT_RUN_X[0] - 6, BELT_RUN_X[0] + 6, y0 - 0.01, y0 + WALL + 0.01, 99.0, 123.0))
    # blind-joint access hole (side beam -> rear beam end)
    t = t.cut(CX(REAR_BEAM_Y + 10, BEAM_Z0 + 10, -0.01, WALL + 0.01, 10.5))
    # split flanges (front, back, floor)
    t = t.union(B(SPLIT - 6, SPLIT, y0 + WALL - 0.01, y0 + 11, WALL - 0.01, z1))
    t = t.union(B(SPLIT - 6, SPLIT, y1 - 11, y1 - WALL + 0.01, WALL - 0.01, z1))
    t = t.union(B(SPLIT - 6, SPLIT, y0 + 11 - 0.01, y1 - 11 + 0.01, WALL - 0.01, WALL + 6))
    t = t.cut(B(SPLIT - 6.01, SPLIT + 0.01, y0 - 0.01, REAR_BEAM_Y + EXT + CLR, BEAM_Z0 - CLR, BEAM_Z1 + CLR))
    t = t.cut(B(SPLIT - 6.01, SPLIT + 0.01, y0 + WALL - 0.01, y0 + 13.0, 92.0, 106.0))     # light pipe / LED holder
    # rear-beam support pillars (M5 up into the beam's bottom slot)
    for px in (70.0, 150.0):
        t = t.union(B(px - 8, px + 8, y0 + WALL - 0.01, REAR_BEAM_Y + EXT - 2, WALL - 0.01, BEAM_Z0 - CLR))
        t = t.cut(CZ(px, REAR_BEAM_Y + 10, -0.01, BEAM_Z0 - 6, M5_HEAD_D))
        t = t.cut(CZ(px, REAR_BEAM_Y + 10, BEAM_Z0 - 6.01, BEAM_Z0 + 0.01, M5_CLEAR))
    # cover snap grooves (inner wall faces)
    t = t.cut(B(WALL - 0.8, SPLIT - 6.0, y0 + WALL - 0.8, y1 - WALL + 0.8, z1 - 4.5, z1 - 3.0)
              .cut(B(WALL, SPLIT + 2, y0 + WALL, y1 - WALL, z1 - 5, z1)))
    # light-pipe window + LED holder boss
    t = t.cut(B(117.0, SPLIT + 0.01, TW - 0.01, TW + WALL + 0.01, 96.0, 102.0))
    t = t.union(B(108.0, 114.0, TW + WALL - 0.01, TW + 9.0, 93.0, 105.0))
    t = t.cut(CY(111.0, 99.0, TW + 3.0, TW + 9.01, M3_INSERT_D))
    # electronics bosses
    for (x, y) in ((75.0, EB_Y - 17.5), (165.0, EB_Y - 17.5), (75.0, EB_Y + 17.5), (165.0, EB_Y + 17.5)):
        t = t.union(CZ(x, y, WALL - 0.01, WALL + 5.0, 8.0))
        t = t.cut(insert_z(x, y, WALL + 5.0))
    return t

def _tower_side(t, side):
    """Motor-plate ledge + tension screw hole (side-specific height)."""
    zf = MOTOR_FACE_B if side == "L" else MOTOR_FACE_A
    if side == "L":
        t = t.union(B(WALL - 0.01, WALL + 2.0, Y_BACK_EL - 20.0, Y_BACK_EL + 23.0, zf - 4.0, zf))
        cx = IDLER_BLOCK_X[0]
    else:
        t = t.union(B(W - WALL - 2.0, W - WALL + 0.01, Y_BACK_EL - 20.0, Y_BACK_EL + 23.0, zf - 4.0, zf))
        cx = IDLER_BLOCK_X[1]
    t = t.cut(CY(cx, zf + 4.0, D - WALL - 0.01, D + 0.01, M3_CLEAR))
    t = t.cut(CY(cx, zf + 4.0, D - 1.5, D + 0.01, M3_HEAD_D))
    return t

def tower_split_holes(t, side):
    """M3 screws across the split flanges: clearance+head on the left, inserts on the right."""
    for (y, z) in TOWER_SPLIT_PTS:
        if side == "L":
            t = t.cut(CX(y, z, SPLIT - 6.01, SPLIT + 0.01, M3_CLEAR))
            t = t.cut(CX(y, z, SPLIT - 6.01, SPLIT - 6 + M3_HEAD_H, M3_HEAD_D))
        else:
            t = t.cut(CX(y, z, SPLIT - 0.01, SPLIT + M3_INSERT_L, M3_INSERT_D))
    for (y, z) in ((TW + 7, 30.0), (D - 7, 100.0)):
        t = t.cut(CX(y, z, SPLIT - 4.0, SPLIT + 4.0, 1.9))
    return t

TOWER_SPLIT_PTS = [(TOWER_Y0 + 7, 15.0), (TOWER_Y0 + 7, 80.0), (TOWER_Y0 + 7, 122.0),
                   (D - 7, 20.0), (D - 7, 70.0), (D - 7, 122.0), (430.0, WALL + 3.0)]

def tower_left():
    t = _tower_side(_tower_base(), "L")
    t = t.cut(B(40.0, 100.0, TW - 0.01, TW + 0.6, 66.0, 74.0))          # logo recess
    t = t.cut(CX(TW + 8.0, 30.0, -0.01, WALL + 0.01, 10.0))             # cable entry from the chain tray
    return tower_split_holes(t, "L")

def tower_right():
    t = _tower_side(mirror_x(_tower_base()), "R")
    t = t.cut(B(250.0, 260.0, D - WALL - 0.01, D + 0.01, 18.0, 22.0))   # USB-C
    for x in (DOCK_XY[0] - 8.0, DOCK_XY[0] + 8.0):
        t = t.union(B(x - 4, x + 4, TW + WALL - 0.01, TW + 9.0, WALL - 0.01, 13.0))
        t = t.cut(CY(x, 7.5, TW - 0.01, TW + 9.01, M3_INSERT_D))
    return tower_split_holes(t, "R")

def tower_cover(side="L"):
    z1 = TOWER_Z1 - 3.0
    x0, x1 = (0.0, SPLIT) if side == "L" else (SPLIT, W)
    c = B(x0, x1, TW, D, z1, TOWER_Z1)
    c = safe_fillet(c, "|Z and " + ("<X" if side == "L" else ">X"), 5.0)
    lx0 = WALL + CLR if side == "L" else SPLIT + 6.4
    lx1 = SPLIT - 6.4 if side == "L" else W - WALL - CLR
    lip = B(lx0, lx1, TW + WALL + CLR, D - WALL - CLR, z1 - 5.0, z1 + 0.01)
    lip = lip.cut(B(lx0 + 2, lx1 - 2, TW + WALL + CLR + 2, D - WALL - CLR - 2, z1 - 5.1, z1 + 0.02))
    c = c.union(lip)
    for xx in ((lx0 + 30, lx1 - 30)):
        for (y, s) in ((TW + WALL + CLR, -1), (D - WALL - CLR, 1)):
            c = c.union(B(xx - 8, xx + 8, y, y + s * 0.7, z1 - 4.4, z1 - 3.1))
    hx = HINGE_X[0] if side == "L" else HINGE_X[1]
    for dx in (-16.0, 16.0):
        c = c.cut(insert_z(hx + dx, TW + 8.0, TOWER_Z1))
    return c

def light_pipe():
    p = B(117.2, 256.8, TW, TW + WALL, 96.2, 101.8)
    p = p.union(B(115.0, 259.0, TW + WALL, TW + WALL + 2.0, 93.0, 105.0))
    return p

def led_holder():
    h = B(106.0, W - 106.0, TW + 9.0, TW + 12.0, 93.0, 105.0)
    h = safe_fillet(h, "|Y", 1.5)
    for x in (111.0, W - 111.0):
        h = h.cut(CY(x, 99.0, TW + 8.99, TW + 12.01, M3_CLEAR))
    return h

def mainboard_tray():
    t = B(68.0, 172.0, EB_Y - 24.5, EB_Y + 24.5, WALL + 5.0, WALL + 8.0)
    t = safe_fillet(t, "|Z", 3.0)
    for (x, y) in ((75.0, EB_Y - 17.5), (165.0, EB_Y - 17.5), (75.0, EB_Y + 17.5), (165.0, EB_Y + 17.5)):
        t = t.cut(CZ(x, y, WALL + 4.99, WALL + 8.01, M3_CLEAR))
    for (x, y) in ((80.0, EB_Y - 12.5), (160.0, EB_Y - 12.5), (80.0, EB_Y + 12.5), (160.0, EB_Y + 12.5)):
        t = t.union(CZ(x, y, WALL + 7.99, WALL + 14.0, 6.0)).cut(CZ(x, y, WALL + 8.0, WALL + 14.01, 2.2))
    return t

# =================================================================== PEN DOCK
def pen_dock():
    """Low body (z 0..12) bolted to the tower front, with a raised Ø16 cup boss.
    Leaves room for the sensor fin when the pen is parked."""
    cx, cy = DOCK_XY
    d = B(cx - 12, cx + 12, cy - 9, TW, 0.0, 12.0)
    d = safe_fillet(d, "|Z and <Y", 4.0)
    d = d.union(CZ(cx, cy, 11.99, 22.0, 16.0))
    d = d.cut(CZ(cx, cy, 12.0, 22.01, 13.0))          # TPU cap pocket
    for x in (cx - 8.0, cx + 8.0):
        d = d.cut(CY(x, 7.5, cy - 9.01, TW + 0.01, M3_CLEAR))
        d = d.cut(CY(x, 7.5, cy - 9.01, cy - 9 + M3_HEAD_H, M3_HEAD_D))
    return d

def dock_cap_tpu():
    cx, cy = DOCK_XY
    c = CZ(cx, cy, 12.0, 22.0, 12.8)
    c = c.cut(CZ(cx, cy, 15.0, 22.01, 8.0))
    return c

# =================================================================== BED
BED_SPLIT_X = (BED_X[0] + BED_X[1]) / 2
BED_SPLIT_Y = 210.0
PIN_PTS = [(A4_X0 + PUNCH_EDGE, A4_Y0 + A4[1] / 2 + s * PUNCH_SP / 2) for s in (-1, 1)] + \
          [(A4_X0 + A4[0] - PUNCH_EDGE, A4_Y0 + A4[1] / 2 + s * PUNCH_SP / 2) for s in (-1, 1)]
SENSOR_PTS = [(A4_X0 + 38.0, A4_Y0 + A4[1] / 2), (A4_X0 + A4[0] - 30.0, A4_Y0 + 35.0)]
MAGNET_PTS = [(A4_X0 + 14.0, A4_Y0 + 14.0), (A4_X0 + A4[0] - 14.0, A4_Y0 + 14.0)]
STOP_PEGS = [(A4_X0 - 1.5, A4_Y0 + A4[1] - 30.0), (A4_X0 + 30.0, A4_Y0 + A4[1] + 1.5)]
DOCK_NOTCH = (DOCK_XY[0] - 13.0, DOCK_XY[0] + 13.0, DOCK_XY[1] - 10.0, BED_Y[1] + 0.01)

def bed_plate_2d_outline():
    x0, x1 = BED_X
    y0, y1 = BED_Y
    return (x0, x1, y0, y1)

def bed_plate():
    x0, x1 = BED_X
    y0, y1 = BED_Y
    z0 = BED_CARRIER_H
    p = B(x0, x1, y0, y1, z0, z0 + BED_PLATE_T)
    p = safe_fillet(p, "|Z", 6.0)
    p = p.cut(B(DOCK_NOTCH[0], DOCK_NOTCH[1], DOCK_NOTCH[2], y1 + 0.1, z0 - 0.1, z0 + 4))
    for (x, y) in PIN_PTS:
        p = p.cut(CZ(x, y, z0 - 0.1, z0 + 4, PIN_D + 0.1))
    for (x, y) in SENSOR_PTS:
        p = p.cut(B(x - 5.5, x + 5.5, y - 3.5, y + 3.5, z0 - 0.1, z0 + 4))
    for (x, y) in STOP_PEGS:
        p = p.cut(CZ(x, y, z0 - 0.1, z0 + 4, 3.2))
    return p

def bed_carrier_tile(ix, iy):
    """ix, iy in {0,1}: quadrant of the bed carrier (each < 220 x 220)."""
    x0 = BED_X[0] if ix == 0 else BED_SPLIT_X
    x1 = BED_SPLIT_X if ix == 0 else BED_X[1]
    y0 = BED_Y[0] if iy == 0 else BED_SPLIT_Y
    y1 = BED_SPLIT_Y if iy == 0 else BED_Y[1]
    h = BED_CARRIER_H
    t = B(x0, x1, y0, y1, 0, h)
    t = t.cut(B(x0 + 4, x1 - 4, y0 + 4, y1 - 4, 1.2, h + 0.1))       # 1.2 mm floor, 4 mm rim
    # ribs
    nx = int((x1 - x0) // 40)
    ny = int((y1 - y0) // 40)
    for i in range(1, nx + 1):
        xx = x0 + (x1 - x0) * i / (nx + 1)
        t = t.union(B(xx - 1, xx + 1, y0 + 2, y1 - 2, 0, h))
    for j in range(1, ny + 1):
        yy = y0 + (y1 - y0) * j / (ny + 1)
        t = t.union(B(x0 + 2, x1 - 2, yy - 1, yy + 1, 0, h))
    # outer corner fillets on the true bed corners
    clip = B(BED_X[0], BED_X[1], BED_Y[0], BED_Y[1], -1, h + 1)
    clip = safe_fillet(clip, "|Z", 6.0)
    t = t.intersect(clip)
    inside = lambda x, y: x0 < x < x1 and y0 < y < y1
    for (x, y) in PIN_PTS:
        if inside(x, y):
            t = t.union(CZ(x, y, 0, h, 11.0)).cut(CZ(x, y, 1.2, h + 0.1, PIN_D + 0.1))
    for (x, y) in MAGNET_PTS:
        if inside(x, y):
            t = t.union(CZ(x, y, 0, h, 14.0)).cut(CZ(x, y, h - 3.1, h + 0.1, 10.2))
    for (x, y) in SENSOR_PTS:
        if inside(x, y):
            t = t.union(B(x - 7.5, x + 7.5, y - 5, y + 5, 0, h))
            t = t.cut(B(x - 5.25, x + 5.25, y - 3.05, y + 3.05, 0.6, h + 0.1))
            t = t.cut(B(x - 13.0, x - 3.0, y - 1.5, y + 1.5, 0.6, h + 0.1))   # lead channel (leads bent sideways)
    for (x, y) in STOP_PEGS:
        if inside(x, y):
            t = t.union(CZ(x, y, 0, h, 7.0)).cut(CZ(x, y, 1.2, h + 0.1, 3.2))
    # dock notch
    t = t.cut(B(DOCK_NOTCH[0], DOCK_NOTCH[1], DOCK_NOTCH[2], BED_Y[1] + 0.1, -0.1, h + 0.1))
    # joint dowels (1.75 filament) along the split lines
    if ix == 0:
        for yy in (y0 + 40, y1 - 40):
            t = t.cut(CX(yy, h / 2, x1 - 5.0, x1 + 0.01, 1.9))
    else:
        for yy in (y0 + 40, y1 - 40):
            t = t.cut(CX(yy, h / 2, x0 - 0.01, x0 + 5.0, 1.9))
    if iy == 0:
        for xx in (x0 + 40, x1 - 40):
            t = t.cut(CY(xx, h / 2, y1 - 5.0, y1 + 0.01, 1.9))
    else:
        for xx in (x0 + 40, x1 - 40):
            t = t.cut(CY(xx, h / 2, y0 - 0.01, y0 + 5.0, 1.9))
    return t.intersect(B(x0, x1, y0, y1, -0.1, h + 0.1))

def sheet_pin(x, y):
    z0 = 1.2
    p = CZ(x, y, z0, PAPER_Z + 3.0, PIN_D)
    return p.faces(">Z").edges().chamfer(0.8)

def corner_stop():
    x0, y1 = A4_X0, A4_Y0 + A4[1]
    z0 = PAPER_Z
    s = B(x0 - 3.0, x0, y1 - 40.0, y1 + 3.0, z0, z0 + 3.0)
    s = s.union(B(x0 - 3.0, x0 + 40.0, y1, y1 + 3.0, z0, z0 + 3.0))
    s = safe_fillet(s, "|Z and >X and >Y", 1.0)
    for (x, y) in STOP_PEGS:
        s = s.union(CZ(x, y, 1.2, z0 + 0.01, 3.0))
    return s

def magnet_button(x, y):
    z0 = PAPER_Z + 0.1
    b = CZ(x, y, z0, z0 + 5.0, 20.0)
    b = b.faces(">Z").edges().fillet(1.5)
    b = b.cut(CZ(x, y, z0 - 0.01, z0 + 3.1, 10.2))
    for i in range(24):
        a = 2 * math.pi * i / 24
        b = b.cut(CZ(x + 10.2 * math.cos(a), y + 10.2 * math.sin(a), z0 + 1.0, z0 + 5.1, 1.0))
    return b

# =================================================================== LID HARDWARE
HINGE_X = (60.0, W - 60.0)
HINGE_AXIS = (TW + 8.0, TOWER_Z1 + 7.5)   # (y, z)

def hinge_tower_leaf(hx):
    ya, za = HINGE_AXIS
    p = B(hx - 20, hx + 20, TW + 2.0, TW + 14.0, TOWER_Z1, TOWER_Z1 + 2.5)
    p = safe_fillet(p, "|Z", 2.0)
    for (a, b) in ((-9.0, -3.2), (3.2, 9.0)):
        k = CX(ya, za, hx + a, hx + b, 9.0).union(B(hx + a, hx + b, ya - 4.5, ya + 4.5, TOWER_Z1, za))
        p = p.union(k)
    p = p.cut(CX(ya, za, hx - 9.1, hx + 9.1, M3_CLEAR))
    for dx in (-16.0, 16.0):
        p = p.cut(CZ(hx + dx, TW + 8.0, TOWER_Z1 - 0.01, TOWER_Z1 + 2.51, M3_CLEAR))
    return p

def hinge_lid_leaf(hx):
    """Lid-side leaf: knuckle on the pin between the tower-leaf knuckles, arm back to a
    plate on the OUTSIDE of the back panel (above the knuckles), 2x M3 BHCS from inside."""
    ya, za = HINGE_AXIS
    yb = LID_Y[1]                      # back panel outer face (y = 397)
    k = CX(ya, za, hx - 3.0, hx + 3.0, 9.0)
    arm = B(hx - 3.0, hx + 3.0, yb, ya, za - 4.5, za + 4.5)
    riser = B(hx - 3.0, hx + 3.0, yb, yb + 4.0, za, za + 6.0)
    plate = B(hx - 14.0, hx + 14.0, yb, yb + 4.0, za + 5.0, za + 28.0)
    p = k.union(arm).union(riser).union(safe_fillet(plate, "|Y", 2.0))
    p = p.cut(CX(ya, za, hx - 3.1, hx + 3.1, M3_CLEAR))
    for dx in (-9.0, 9.0):
        p = p.cut(CY(hx + dx, za + 16.0, yb - 0.01, yb + M3_INSERT_L, M3_INSERT_D))
    return p

def lid_rest(side="L"):
    """Glued inside the lid front corners; rests on the post tab tops (z = 84)."""
    x0, x1 = (4.0, 28.0) if side == "L" else (W - 28.0, W - 4.0)
    r = B(x0, x1, LID_Y[0] + LID_T, FRONT_CLAMP_Y1, 84.0, 90.0)
    r = r.union(B(x0, x1, LID_Y[0] + LID_T, LID_Y[0] + LID_T + 3.0, 84.0, 110.0))
    return safe_fillet(r, "|X", 1.0)

# =================================================================== CABLE CHAIN
TRAY_X = (-17.5, -4.5)
TRAY_Y = (POST + 2.0, TW - 2.0)
TRAY_Z = 44.0

def chain_tray(part=None):
    """Chain tray, printed in two halves split at y = 212 (joined over the middle bracket)."""
    x0, x1 = TRAY_X
    t = B(x0 - 1.5, x1 + 1.5, TRAY_Y[0], TRAY_Y[1], TRAY_Z - 2.0, TRAY_Z)
    t = t.union(B(x0 - 1.5, x0, TRAY_Y[0], TRAY_Y[1], TRAY_Z - 0.01, TRAY_Z + 6.0))
    t = t.union(B(x1, x1 + 1.5, TRAY_Y[0], TRAY_Y[1], TRAY_Z - 0.01, TRAY_Z + 6.0))
    for y in (90.0, 210.0, 330.0):
        for yy in (y - 4, y + 4):
            t = t.cut(CZ(-11.0, yy, TRAY_Z - 2.01, TRAY_Z + 0.01, M3_CLEAR))
            t = t.cut(CZ(-11.0, yy, TRAY_Z - 0.6, TRAY_Z + 0.01, 6.0))
    if part is None:
        return t
    ys = (TRAY_Y[0], 212.0) if part == 0 else (212.0, TRAY_Y[1])
    return t.intersect(B(x0 - 2, x1 + 2, ys[0], ys[1], TRAY_Z - 3, TRAY_Z + 7))

def chain_tray_bracket(y):
    x_in = TRAY_X[1] + 1.5
    b = B(x_in, SIDE_BEAM_X[0], y - 8, y + 8, TRAY_Z - 2.0, BEAM_Z1)
    b = b.union(B(TRAY_X[0] - 1.5, x_in + 0.01, y - 8, y + 8, TRAY_Z - 6.0, TRAY_Z - 2.0))
    b = b.cut(CX(y, BEAM_Z0 + 10, x_in - 0.01, SIDE_BEAM_X[0] + 0.01, M5_CLEAR))
    b = b.cut(CX(y, BEAM_Z0 + 10, x_in - 0.01, SIDE_BEAM_X[0] - 3.0, M5_HEAD_D))
    for yy in (y - 4, y + 4):
        b = b.cut(CZ(-11.0, yy, TRAY_Z - 6.01, TRAY_Z - 1.99, 2.5))
    return b

def chain_end_bracket():
    """Moving end, on the left end block outer face (y rel yg). The last chain link
    screws to the arm, which sits on top of the upper run."""
    zt = TRAY_Z + 5.25 + 36.0 + 5.25          # top of the upper run
    b = B(-5.0, 0.0, -14.0, 14.0, 84.0, 100.0)
    b = b.union(B(TRAY_X[0], -4.99, -12.0, 4.0, zt + 0.2, zt + 3.2))
    for y in (-8.0, 8.0):
        b = b.cut(CX(y, 92.0, -5.01, 0.01, M3_CLEAR)).cut(CX(y, 92.0, -5.01, -5 + M3_HEAD_H, M3_HEAD_D))
    for y in (-8.0, 0.0):
        b = b.cut(CZ((TRAY_X[0] + TRAY_X[1]) / 2, y, zt + 0.1, zt + 3.3, 2.5))
    return b

# =================================================================== CALIBRATION
def tolerance_coupon():
    """Print first. Holes/pegs that test every fit class used in the design."""
    c = B(0, 90, 0, 40, 0, 6)
    xs = 8
    for d in (ROD_HOLE, LM8UU_BORE, LM6UU_BORE, M3_INSERT_D, M3_CLEAR, M5_CLEAR, ROD6_D + 0.1, PIN_D + 0.1):
        c = c.cut(CZ(xs, 12, -0.1, 6.1, d))
        xs += max(d, 6) + 4
    c = c.cut(HEXZ(10, 30, 3.3, 6.1, M3_NUT_AF))
    c = c.cut(B(20, 40.4, 22, 42.4, -0.1, 6.1).translate((0, -4, 0)))      # 2020 pocket corner
    c = c.cut(B(50, 72.6, 26, 34, 3, 6.1))                                  # 22.6 motor boss slot
    return c

# =================================================================== print orientation
# rotation (axis, deg) applied to put each part flat on the bed for the STL/STEP print files
PRINT_ORIENT = {
    "post_front_L": None, "post_front_R": None, "foot_tpu": None,
    "rear_corner_L": None, "rear_corner_R": None,
    "end_block_L": None, "end_block_R": None,
    "carriage": (("Y", 0),), "servo_bracket": None, "slider": None, "pushrod": (("Y", 90),),
    "tower_left": None, "tower_right": None, "tower_cover_L": (("X", 180),), "tower_cover_R": (("X", 180),),
}
