"""Generate the Lab Record Plotter KiCad 7 schematic (single A2 sheet).

Every pin of every part is listed explicitly in CONN; the generator draws a short
stub from each pin and ends it in a net label, a power symbol, or a no-connect flag.
INTENDED (ref, pin) -> net is written to intended.json for netlist verification.
"""
import math, uuid, json, re
import sexpdata as S
from libtool import find, pins as lib_pins

PROJECT = "LabRecordPlotter"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, "labrecordplotter-root"))
_n = [0]
def U():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"lrp-{_n[0]}"))

POWER = {"+12V": "power:+12V", "+5V": "power:+5V", "+3V3": "power:+3V3", "GND": "power:GND"}
GRID = 1.27
def g(v): return round(round(v / GRID) * GRID, 3)
def f(v): return f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

# ---------------------------------------------------------------- custom symbols
def custom_symbol(name, left, right, half_w, ref="U", value=None, top=None, bottom=None):
    """left/right: list of (pin_number, pin_name, type) top->bottom, 2.54 pitch.
    top/bottom: optional list for vertical pins (number, name, type)."""
    n = max(len(left), len(right))
    h = (n - 1) * 2.54 / 2
    body_h = h + 2.54
    pins = []
    for i, (num, nm, t) in enumerate(left):
        pins.append((num, nm, t, -half_w - 2.54, h - i * 2.54, 0))
    for i, (num, nm, t) in enumerate(right):
        pins.append((num, nm, t, half_w + 2.54, h - i * 2.54, 180))
    short = name.split(":")[1]
    p = []
    for num, nm, t, x, y, a in pins:
        p.append(f'(pin {t} line (at {f(x)} {f(y)} {a}) (length 2.54) '
                 f'(name "{nm}" (effects (font (size 1.27 1.27)))) '
                 f'(number "{num}" (effects (font (size 1.27 1.27)))))')
    txt = (f'(symbol "{name}" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)\n'
           f'  (property "Reference" "{ref}" (at 0 {f(body_h + 1.27)} 0) (effects (font (size 1.27 1.27))))\n'
           f'  (property "Value" "{value or short}" (at 0 {f(-body_h - 1.27)} 0) (effects (font (size 1.27 1.27))))\n'
           f'  (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
           f'  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
           f'  (symbol "{short}_0_1" (rectangle (start {f(-half_w)} {f(body_h)}) (end {f(half_w)} {f(-body_h)}) '
           f'(stroke (width 0.254) (type default)) (fill (type background))))\n'
           f'  (symbol "{short}_1_1" ' + "\n    ".join(p) + "))")
    pin_defs = [{"num": num, "name": nm, "type": t, "at": [x, y, a], "unit": 1} for num, nm, t, x, y, a in pins]
    return txt, pin_defs, body_h, half_w

ESP_L = [("L1", "3V3", "power_out"), ("L2", "3V3", "passive"), ("L3", "RST", "input"),
         ("L4", "GPIO4", "bidirectional"), ("L5", "GPIO5", "bidirectional"), ("L6", "GPIO6", "bidirectional"),
         ("L7", "GPIO7", "bidirectional"), ("L8", "GPIO15", "bidirectional"), ("L9", "GPIO16", "bidirectional"),
         ("L10", "GPIO17", "bidirectional"), ("L11", "GPIO18", "bidirectional"), ("L12", "GPIO8", "bidirectional"),
         ("L13", "GPIO3", "bidirectional"), ("L14", "GPIO46", "bidirectional"), ("L15", "GPIO9", "bidirectional"),
         ("L16", "GPIO10", "bidirectional"), ("L17", "GPIO11", "bidirectional"), ("L18", "GPIO12", "bidirectional"),
         ("L19", "GPIO13", "bidirectional"), ("L20", "GPIO14", "bidirectional"), ("L21", "5V", "passive"),
         ("L22", "GND", "power_in")]
ESP_R = [("R1", "GND", "power_in"), ("R2", "TX/GPIO43", "bidirectional"), ("R3", "RX/GPIO44", "bidirectional"),
         ("R4", "GPIO1", "bidirectional"), ("R5", "GPIO2", "bidirectional"), ("R6", "GPIO42", "bidirectional"),
         ("R7", "GPIO41", "bidirectional"), ("R8", "GPIO40", "bidirectional"), ("R9", "GPIO39", "bidirectional"),
         ("R10", "GPIO38", "bidirectional"), ("R11", "GPIO37", "bidirectional"), ("R12", "GPIO36", "bidirectional"),
         ("R13", "GPIO35", "bidirectional"), ("R14", "GPIO0", "bidirectional"), ("R15", "GPIO45", "bidirectional"),
         ("R16", "GPIO48", "bidirectional"), ("R17", "GPIO47", "bidirectional"), ("R18", "GPIO21", "bidirectional"),
         ("R19", "GPIO20", "bidirectional"), ("R20", "GPIO19", "bidirectional"), ("R21", "GND", "power_in"),
         ("R22", "GND", "power_in")]
TMC_L = [("1", "EN", "input"), ("2", "MS1", "input"), ("3", "MS2", "input"), ("4", "SPREAD", "input"),
         ("5", "PDN_UART", "bidirectional"), ("6", "PDN", "passive"), ("7", "STEP", "input"), ("8", "DIR", "input")]
TMC_R = [("9", "VM", "power_in"), ("10", "GND", "power_in"), ("11", "2B", "output"), ("12", "2A", "output"),
         ("13", "1A", "output"), ("14", "1B", "output"), ("15", "VIO", "power_in"), ("16", "GND", "power_in")]

CUSTOM = {}
for name, l, r, hw, val in [
    ("PenPlotter:ESP32-S3-DevKitC-1", ESP_L, ESP_R, 12.7, "ESP32-S3-DevKitC-1 N8R8"),
    ("PenPlotter:TMC2209_StepStick", TMC_L, TMC_R, 10.16, "TMC2209 StepStick"),
    ("PenPlotter:MP1584_Module", [("1", "IN+", "power_in"), ("2", "IN-", "passive")],
     [("3", "OUT+", "power_out"), ("4", "OUT-", "passive")], 7.62, "MP1584EN buck, set 5.0 V"),
    ("PenPlotter:USB_PD_Trigger", [], [("1", "VOUT", "power_out"), ("2", "GND", "power_out")], 7.62,
     "USB-C PD trigger, 12 V"),
]:
    CUSTOM[name] = custom_symbol(name, l, r, hw, value=val)

# ---------------------------------------------------------------- library symbols
LIB_USED = ["Device:R", "Device:C", "Device:C_Polarized", "Device:D_Schottky", "LED:WS2812B",
            "Memory_NVRAM:FM24CL16B", "74xx:74LS125", "Sensor_Proximity:CNY70", "Transistor_FET:IRLZ44N", "Comparator:LM2901", "Device:R_Potentiometer",
            "Motor:Motor_Servo", "Motor:Stepper_Motor_bipolar", "Switch:SW_Push",
            "Connector_Generic:Conn_01x02", "Connector_Generic:Conn_01x03", "Connector_Generic:Conn_01x04",
            "power:+12V", "power:+5V", "power:+3V3", "power:GND"]
LIBSYM_TXT, PIN_DEFS = {}, {}
BASE = {"Transistor_FET:IRLZ44N": "BUZ11"}          # library symbols that 'extend' a base: use the base graphics
for lid in LIB_USED:
    lib, nm = lid.split(":")
    src = BASE.get(lid, nm)
    e = find(lib, src)
    e = [e[0], lid] + e[2:]
    txt = S.dumps(e, true_as="yes", false_as="no", str_as="string")
    if src != nm:
        txt = txt.replace(f'"{src}_', f'"{nm}_').replace(f'"Value" "{src}"', f'"Value" "{nm}"')
    LIBSYM_TXT[lid] = txt
    PIN_DEFS[lid] = [{"num": p["num"], "name": p.get("name"), "type": p["type"], "at": p["at"],
                      "unit": p["unit"]} for p in lib_pins(find(lib, src))]
for lid, (txt, pd, *_r) in CUSTOM.items():
    LIBSYM_TXT[lid] = txt
    PIN_DEFS[lid] = pd

# ---------------------------------------------------------------- geometry
def rot(vx, vy, ang):
    a = math.radians(ang)
    return (vx * math.cos(a) + vy * math.sin(a), -vx * math.sin(a) + vy * math.cos(a))

def pin_pos(sx, sy, sang, px, py):
    dx, dy = rot(px, -py, sang)
    return round(sx + dx, 3), round(sy + dy, 3)

def outward(pang, sang):
    """visual direction (deg, 0=right, 90=up) pointing away from body."""
    return (pang + 180 + sang) % 360

ITEMS = []        # s-expression strings
INTENDED = {}     # (ref,pin) -> net or None
REFS = set()

def wire(x1, y1, x2, y2):
    ITEMS.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid {U()}))')

def label(name, x, y, ang):
    just = {0: "left bottom", 90: "left bottom", 180: "right bottom", 270: "right bottom"}[ang]
    ITEMS.append(f'(label "{name}" (at {f(x)} {f(y)} {ang}) (fields_autoplaced) '
                 f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {U()}))')

_pwr = [0]
def power_sym(net, x, y, direction):
    _pwr[0] += 1
    lid = POWER[net]
    default = 270 if net == "GND" else 90
    ang = (direction - default) % 360
    ref = f"#PWR{_pwr[0]:03d}"
    # value text offset in direction of the graphic
    vx, vy = rot(0, -3.2 if net != "GND" else 3.2, ang) if False else (0, 0)
    tx, ty = {0: (x + 3.8, y), 90: (x, y - 3.8), 180: (x - 3.8, y), 270: (x, y + 3.8)}[direction]
    ITEMS.append(
        f'(symbol (lib_id "{lid}") (at {f(x)} {f(y)} {ang}) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U()})\n'
        f'  (property "Reference" "{ref}" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'  (property "Value" "{net}" (at {f(tx)} {f(ty)} 0) (effects (font (size 1.27 1.27))))\n'
        f'  (property "Footprint" "" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'  (property "Datasheet" "" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'  (pin "1" (uuid {U()}))\n'
        f'  (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')

def noconn(x, y):
    ITEMS.append(f'(no_connect (at {f(x)} {f(y)}) (uuid {U()}))')

def place(lid, ref, value, x, y, conn, ang=0, unit=None, fp="", stub=2.54, ref_at=None, val_at=None,
          hide_val=False):
    """conn: {pin_number: net | None}. Every pin of the (unit of the) symbol must be listed."""
    x, y = g(x), g(y)
    defs = PIN_DEFS[lid]
    units = sorted({p["unit"] for p in defs if p["unit"]})
    my = [p for p in defs if unit is None or p["unit"] in (unit, 0)]
    nums = {p["num"] for p in my}
    assert set(conn) == nums, f"{ref}: pins {sorted(nums)} vs conn {sorted(conn)}"
    # property positions
    xs = [pin_pos(x, y, ang, *p["at"][:2])[0] for p in my]
    ys = [pin_pos(x, y, ang, *p["at"][:2])[1] for p in my]
    big = lid.startswith("PenPlotter") or len(my) > 4
    if lid in CUSTOM:
        bh = CUSTOM[lid][2]
        ref_at = ref_at or (x, y - bh - 1.5)
        val_at = val_at or (x, y + bh + 2.6)
    if ref_at is None:
        ref_at = (x, min(ys) - 2.0) if big else ((x, y - 2.4) if ang in (90, 270) else (x + 2.6, y - 1.0))
    if val_at is None:
        val_at = (x, max(ys) + 2.6) if big else ((x, y + 2.9) if ang in (90, 270) else (x + 2.6, y + 1.6))
    just = "" if (big or ang in (90, 270)) else " (justify left)"
    u = unit or 1
    fa = 90 if ang in (90, 270) else 0
    pins_txt = "\n".join(f'  (pin "{p["num"]}" (uuid {U()}))' for p in my)
    ITEMS.append(
        f'(symbol (lib_id "{lid}") (at {f(x)} {f(y)} {ang}) (unit {u}) (in_bom yes) (on_board yes) (dnp no) (uuid {U()})\n'
        f'  (property "Reference" "{ref}" (at {f(ref_at[0])} {f(ref_at[1])} {fa}) (effects (font (size 1.27 1.27)){just}))\n'
        f'  (property "Value" "{value}" (at {f(val_at[0])} {f(val_at[1])} {fa}) (effects (font (size 1.27 1.27)){just}{" hide" if hide_val else ""}))\n'
        f'  (property "Footprint" "{fp}" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'  (property "Datasheet" "" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'{pins_txt}\n'
        f'  (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit {u})))))')
    REFS.add(ref)
    ends = []
    nc_spots = []
    for p in my:
        px, py = pin_pos(x, y, ang, *p["at"][:2])
        net = conn[p["num"]]
        INTENDED[f'{ref}:{p["num"]}'] = net
        d = outward(p["at"][2], ang)
        if net is None or p["type"] == "no_connect":
            if net is None:
                noconn(px, py)
            nx, ny = px + stub * math.cos(math.radians(d)), py - stub * math.sin(math.radians(d))
            nc_spots.append((round(nx, 2), round(ny, 2)))
            continue
        ex, ey = px + stub * math.cos(math.radians(d)), py - stub * math.sin(math.radians(d))
        ex, ey = round(ex, 3), round(ey, 3)
        wire(px, py, ex, ey)
        ends.append((net, ex, ey, d))
    occupied = {(round(ex, 2), round(ey, 2)): net for net, ex, ey, d in ends}
    for k in nc_spots: occupied.setdefault(k, '#NC')
    done = set()
    for net, ex, ey, d in ends:
        key = (round(ex, 2), round(ey, 2))
        if net not in POWER:
            label(net, ex, ey, d); continue
        if key in done: continue
        gdir = 270 if net == "GND" else 90
        step = 2.54 if gdir == 270 else -2.54        # screen y step toward the graphic
        if d in (0, 180):
            # walk a run of same-net neighbours toward the graphic side
            run = [key]
            while (key[0], round(run[-1][1] + step, 2)) in occupied and occupied[(key[0], round(run[-1][1] + step, 2))] == net:
                run.append((key[0], round(run[-1][1] + step, 2)))
            # also absorb same-net neighbours on the other side
            back = key
            while (key[0], round(back[1] - step, 2)) in occupied and occupied[(key[0], round(back[1] - step, 2))] == net:
                back = (key[0], round(back[1] - step, 2)); run.insert(0, back)
            for k in run: done.add(k)
            first, last = run[0], run[-1]
            if first != last:
                wire(first[0], first[1], last[0], last[1])
            beyond = (last[0], round(last[1] + step, 2))
            if beyond in occupied:
                glabel(net, ex, ey, d)
            else:
                power_sym(net, last[0], last[1], gdir)
        elif d == gdir:
            done.add(key); power_sym(net, ex, ey, d)
        else:
            done.add(key); glabel(net, ex, ey, d)

def glabel(name, x, y, ang):
    just = {0: "left", 90: "left", 180: "right", 270: "right"}[ang]
    ITEMS.append(f'(global_label "{name}" (shape passive) (at {f(x)} {f(y)} {ang}) (fields_autoplaced) '
                 f'(effects (font (size 1.27 1.27)) (justify {just})) (uuid {U()}) '
                 f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)) hide)))')

def text(s, x, y, size=1.27, bold=False):
    s = s.replace('"', "'")
    ITEMS.append(f'(text "{s}" (at {f(x)} {f(y)} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) '
                 f'(justify left bottom)) (uuid {U()}))')

def image(path, cx, cy, width_mm):
    import base64
    from PIL import Image as _I
    w_px = _I.open(path).width
    native_mm = w_px / 300 * 25.4          # KiCad assumes 300 ppi
    scale = width_mm / native_mm
    b = base64.b64encode(open(path, "rb").read()).decode()
    lines = "\n      ".join(b[i:i + 76] for i in range(0, len(b), 76))
    ITEMS.append(f'(image (at {f(cx)} {f(cy)}) (scale {scale:.4f}) (uuid {U()})\n    (data\n      {lines}\n    )\n  )')

def sparkle(cx, cy, r):
    """4-point star like the one on the Fallen logo."""
    k = r * 0.22
    pts = [(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k),
           (cx - r, cy), (cx - k, cy - k), (cx, cy - r)]
    xy = " ".join(f"(xy {f(round(a, 3))} {f(round(b, 3))})" for a, b in pts)
    ITEMS.append(f'(polyline (pts {xy}) (stroke (width 0.35) (type default) (color 0 0 132 1)) (uuid {U()}))')

def frame(x1, y1, x2, y2, title):
    ITEMS.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.25) (type dash)) '
                 f'(fill (type none)) (uuid {U()}))')
    text(title, x1 + 2, y1 + 5, 2.2, True)

# footprints (for a future PCB; perfboard build ignores them)
FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_CE = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
FP_XH = lambda n: f"Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02d}_P2.50mm_Vertical"
FP_PH = lambda n: f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"

def _orient(n1, n2, ang):
    if ang == 0 and (n2 in ("+12V", "+5V", "+3V3") or n1 == "GND"):
        return 180
    return ang
def R(ref, val, x, y, n1, n2, ang=0):
    ang = _orient(n1, n2, ang)
    place("Device:R", ref, val, x, y, {"1": n1, "2": n2}, ang=ang, fp=FP_R)
def C(ref, val, x, y, n1, n2, pol=False, ang=0):
    ang = ang if pol else _orient(n1, n2, ang)
    place("Device:C_Polarized" if pol else "Device:C", ref, val, x, y, {"1": n1, "2": n2}, ang=ang,
          fp=FP_CE if pol else FP_C)

# ================================================================= GRID: 3 x 3 equal cells
GX0, GY0, GX1, GY1 = 12.0, 14.0, 582.0, 372.0
CW, CH = (GX1 - GX0) / 3, (GY1 - GY0) / 3
def cell(c, r, title):
    x0, y0 = GX0 + c * CW, GY0 + r * CH
    frame(x0 + 1.5, y0 + 1.5, x0 + CW - 1.5, y0 + CH - 1.5, title)
    return x0, y0

# ----------------------------------------------------------------- A: POWER
ox, oy = cell(0, 0, "A. POWER: USB-C PD 12 V in, 5 V buck, ESP32 feed")
place("PenPlotter:USB_PD_Trigger", "U1", "USB-C PD trigger, set 12 V", ox + 40, oy + 40, {"1": "+12V", "2": "GND"})
place("PenPlotter:MP1584_Module", "U2", "MP1584EN buck, set 5.0 V", ox + 130, oy + 40,
      {"1": "+12V", "2": "GND", "3": "+5V", "4": "GND"})
C("C3", "470uF 16V", ox + 45, oy + 78, "+5V", "GND", pol=True)
place("Device:D_Schottky", "D1", "1N5819", ox + 130, oy + 78, {"2": "+5V", "1": "+5V_ESP"},
      fp="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", ref_at=(ox + 130, oy + 74), val_at=(ox + 130, oy + 83.5))
text("D1 stops the 5 V rail back-feeding the USB port when the ESP32 is on a laptop.", ox + 5, oy + 102)
text("C3 sits by the servo and LED plugs and soaks up their current spikes.", ox + 5, oy + 106)
text("Set U1 to 12 V and U2 to 5.0 V with a multimeter BEFORE fitting the ESP32 or drivers.", ox + 5, oy + 110)

# ----------------------------------------------------------------- B: ESP32
ox, oy = cell(1, 0, "B. CONTROLLER: ESP32-S3-DevKitC-1 (N8R8)")
espL = {"L1": "+3V3", "L2": "+3V3", "L3": None, "L4": "STEP_A", "L5": "DIR_A", "L6": "STEP_B", "L7": "DIR_B",
        "L8": "DRV_EN", "L9": "SERVO_PWM", "L10": "TMC_TX", "L11": "TMC_UART", "L12": "SENSE_LINE",
        "L13": None, "L14": None, "L15": "SENSE_BED_L", "L16": "SENSE_BED_R", "L17": "ENDSTOP_X",
        "L18": "ENDSTOP_Y", "L19": "IR_EN", "L20": "BTN", "L21": "+5V_ESP", "L22": "GND"}
espR = {"R1": "GND", "R2": None, "R3": None, "R4": None, "R5": None, "R6": "PAPER_R", "R7": "PAPER_L",
        "R8": "I2C_SCL", "R9": "I2C_SDA", "R10": None, "R11": None, "R12": None, "R13": None, "R14": None,
        "R15": None, "R16": None, "R17": "LED_BTN_3V3", "R18": "LED_BAR_3V3", "R19": None, "R20": None,
        "R21": "GND", "R22": "GND"}
place("PenPlotter:ESP32-S3-DevKitC-1", "U3", "ESP32-S3-DevKitC-1 N8R8", ox + 95, oy + 55, {**espL, **espR})
text("Left column = header J1, right column = header J3 (pin 1 at the USB end).", ox + 5, oy + 102)
text("Left free: GPIO0/3/45/46 strapping, 19/20 USB, 35-37 PSRAM, 38/48 RGB, 43/44 console. 41/42 = paper flags.", ox + 5, oy + 106)
text("Sensors use ADC1 (GPIO8/9/10) so analog reads keep working while WiFi is on.", ox + 5, oy + 110)

# ----------------------------------------------------------------- C: MOTION
ox, oy = cell(2, 0, "C. MOTION: 2x TMC2209 (UART addr 0 / 1) + NEMA17")
for i, (ref, mot, conn_ref, mref, cref, ms1, nets, dx) in enumerate([
        ("U4", "A", "J1", "M1", "C1", "GND", ("STEP_A", "DIR_A"), 0),
        ("U5", "B", "J2", "M2", "C2", "+3V3", ("STEP_B", "DIR_B"), 92)]):
    p = "MA" if mot == "A" else "MB"
    place("PenPlotter:TMC2209_StepStick", ref, f"TMC2209 motor {mot} (addr {i})", ox + 40 + dx, oy + 33,
          {"1": "DRV_EN", "2": ms1, "3": "GND", "4": None, "5": "TMC_UART", "6": None, "7": nets[0], "8": nets[1],
           "9": "+12V", "10": "GND", "11": f"{p}_2B", "12": f"{p}_2A", "13": f"{p}_1A", "14": f"{p}_1B",
           "15": "+3V3", "16": "GND"})
    C(cref, "100uF 35V", ox + 10 + dx, oy + 70, "+12V", "GND", pol=True)
    place("Connector_Generic:Conn_01x04", conn_ref, f"Motor {mot} (JST-XH 4)", ox + 40 + dx, oy + 72,
          {"1": f"{p}_1A", "2": f"{p}_1B", "3": f"{p}_2A", "4": f"{p}_2B"}, fp=FP_XH(4),
          ref_at=(ox + 40 + dx, oy + 66), val_at=(ox + 40 + dx, oy + 81))
    place("Motor:Stepper_Motor_bipolar", mref, f"NEMA17 {mot}", ox + 70 + dx, oy + 75,
          {"1": f"{p}_1A", "2": f"{p}_1B", "3": f"{p}_2A", "4": f"{p}_2B"},
          ref_at=(ox + 77, oy + 71) if False else (ox + 77 + dx, oy + 71), val_at=(ox + 77 + dx, oy + 81))
R("R1", "1k", ox + 30, oy + 90, "TMC_TX", "TMC_UART", ang=90)
R("R2", "10k", ox + 85, oy + 90, "DRV_EN", "+3V3", ang=90)
text("R1: one-wire UART. ESP TX drives the bus through 1k; ESP RX (TMC_UART) reads it directly.", ox + 5, oy + 98)
text("Addresses: U4 MS1=0 MS2=0 -> 0, U5 MS1=1 MS2=0 -> 1, sharing one UART bus.", ox + 5, oy + 102)
text("R2 holds EN high (motors off) while the ESP32 boots. Put C1/C2 right at each VM pin.", ox + 5, oy + 106)
text("UART is the 5th left pin on BTT/FYSETC v1.x boards. Find coil pairs with a multimeter.", ox + 5, oy + 110)

# ----------------------------------------------------------------- D: SERVO / ENDSTOPS / BUTTON INPUT
ox, oy = cell(0, 1, "D. PEN SERVO, ENDSTOPS, BUTTON INPUT")
place("Connector_Generic:Conn_01x03", "J3", "Servo (SIG +5V GND)", ox + 35, oy + 28,
      {"1": "SERVO_PWM", "2": "+5V", "3": "GND"}, fp=FP_PH(3), ref_at=(ox + 35, oy + 22), val_at=(ox + 35, oy + 36))
place("Motor:Motor_Servo", "M3", "MG90S pen lift", ox + 85, oy + 28, {"1": "SERVO_PWM", "2": "+5V", "3": "GND"},
      ref_at=(ox + 91, oy + 23), val_at=(ox + 91, oy + 35))
R("R5", "10k", ox + 130, oy + 30, "BTN", "+3V3")
C("C6", "100nF", ox + 160, oy + 30, "BTN", "GND")
for cref, sref, rref, ccref, net, y in [("J4", "SW1", "R3", "C4", "ENDSTOP_X", 60),
                                        ("J5", "SW2", "R4", "C5", "ENDSTOP_Y", 88)]:
    place("Connector_Generic:Conn_01x02", cref, f"{net.split('_')[1]} endstop (JST-XH 2)", ox + 35, oy + y,
          {"1": net, "2": "GND"}, fp=FP_XH(2), ref_at=(ox + 35, oy + y - 5), val_at=(ox + 35, oy + y + 6))
    place("Switch:SW_Push", sref, "KW10-Z1P (NO)", ox + 85, oy + y, {"1": net, "2": "GND"},
          ref_at=(ox + 85, oy + y - 4), val_at=(ox + 82, oy + y + 8))
    R(rref, "10k", ox + 130, oy + y, net, "+3V3")
    C(ccref, "100nF", ox + 160, oy + y, net, "GND")
text("Switches pull their line LOW when pressed. RC = 10k x 100nF = 1 ms debounce.", ox + 5, oy + 110)

# ----------------------------------------------------------------- E: STATUS LIGHT
ox, oy = cell(1, 1, "E. STATUS LIGHT: 3.3 V -> 5 V shifter + WS2812B")
place("74xx:74LS125", "U6", "74AHCT125", ox + 35, oy + 28, {"1": "GND", "2": "LED_BAR_3V3", "3": "LED_BAR_5V"}, unit=1,
      ref_at=(ox + 35, oy + 20), val_at=(ox + 41, oy + 35))
place("74xx:74LS125", "U6", "74AHCT125", ox + 35, oy + 58, {"4": "GND", "5": "LED_BTN_3V3", "6": "LED_BTN_5V"}, unit=2,
      ref_at=(ox + 35, oy + 50), val_at=(ox + 41, oy + 65))
place("74xx:74LS125", "U6", "74AHCT125", ox + 35, oy + 88, {"10": "+5V", "9": "GND", "8": None}, unit=3,
      ref_at=(ox + 35, oy + 80), val_at=(ox + 41, oy + 95))
place("74xx:74LS125", "U6", "74AHCT125", ox + 80, oy + 88, {"13": "+5V", "12": "GND", "11": None}, unit=4,
      ref_at=(ox + 80, oy + 80), val_at=(ox + 86, oy + 95))
place("74xx:74LS125", "U6", "74AHCT125", ox + 140, oy + 82, {"14": "+5V", "7": "GND"}, unit=5,
      ref_at=(ox + 144, oy + 79), val_at=(ox + 144, oy + 85))
C("C7", "100nF", ox + 165, oy + 82, "+5V", "GND")
R("R6", "330", ox + 85, oy + 28, "LED_BAR_5V", "LED_BAR_DIN", ang=90)
R("R7", "330", ox + 85, oy + 58, "LED_BTN_5V", "LED_BTN_DIN", ang=90)
place("Connector_Generic:Conn_01x03", "J6", "Light bar (9x WS2812B)", ox + 150, oy + 30,
      {"1": "+5V", "2": "LED_BAR_DIN", "3": "GND"}, fp=FP_XH(3), ref_at=(ox + 150, oy + 24), val_at=(ox + 150, oy + 38))
text("Unused gates 3 and 4: OE tied high (off), inputs tied low.", ox + 5, oy + 106)
text("Light bar = 9 pixels cut from the 60 LED/m strip, behind the light pipe.", ox + 5, oy + 110)

# ----------------------------------------------------------------- F: FRAM
ox, oy = cell(2, 1, "F. RESUME MEMORY (FRAM) + PAPER DETECT (LM2901)")
place("Memory_NVRAM:FM24CL16B", "U7", "FM24CL16B (2 KB FRAM)", ox + 40, oy + 32,
      {"1": None, "2": None, "3": None, "4": "GND", "5": "I2C_SDA", "6": "I2C_SCL", "7": "GND", "8": "+3V3"},
      fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", ref_at=(ox + 45, oy + 21), val_at=(ox + 64, oy + 40))
R("R8", "4.7k", ox + 115, oy + 32, "I2C_SDA", "+3V3")
R("R9", "4.7k", ox + 140, oy + 32, "I2C_SCL", "+3V3")
C("C8", "100nF", ox + 165, oy + 32, "+3V3", "GND")
# comparator: output released (pulled high) when the sensor voltage drops below THRESH = white paper present
place("Comparator:LM2901", "U11", "LM2901", ox + 30, oy + 68, {"5": "THRESH", "4": "SENSE_BED_L", "2": "PAPER_L"}, unit=1,
      fp="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", ref_at=(ox + 30, oy + 61), val_at=(ox + 36, oy + 75))
place("Comparator:LM2901", "U11", "LM2901", ox + 30, oy + 90, {"7": "THRESH", "6": "SENSE_BED_R", "1": "PAPER_R"}, unit=2,
      ref_at=(ox + 30, oy + 83), val_at=(ox + 36, oy + 97))
place("Comparator:LM2901", "U11", "LM2901", ox + 100, oy + 90, {"11": "GND", "10": "GND", "13": None}, unit=3,
      ref_at=(ox + 100, oy + 83), val_at=(ox + 106, oy + 97))
place("Comparator:LM2901", "U11", "LM2901", ox + 135, oy + 90, {"9": "GND", "8": "GND", "14": None}, unit=4,
      ref_at=(ox + 135, oy + 83), val_at=(ox + 141, oy + 97))
place("Comparator:LM2901", "U11", "LM2901", ox + 165, oy + 68, {"3": "+5V", "12": "GND"}, unit=5,
      ref_at=(ox + 169, oy + 66), val_at=(ox + 169, oy + 71))
C("C10", "100nF", ox + 180, oy + 68, "+5V", "GND")
place("Device:R_Potentiometer", "RV1", "10k trimpot", ox + 85, oy + 66, {"1": "+3V3", "2": "THRESH", "3": "GND"},
      fp="Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical", ref_at=(ox + 77, oy + 64), val_at=(ox + 72, oy + 69))
R("R17", "10k", ox + 120, oy + 68, "PAPER_L", "+3V3")
R("R18", "10k", ox + 140, oy + 68, "PAPER_R", "+3V3")
text("FRAM keeps job, page, stroke and pen state (10^14 writes, never wears out).", ox + 5, oy + 106)
text("LM2901 on 5 V: PAPER_L/R go high when paper is there. Set RV1 between paper and no-paper.", ox + 5, oy + 110)

# ----------------------------------------------------------------- G: BUTTON BOARD
ox, oy = cell(0, 2, "G. BUTTON BOARD (separate 22 x 22 mm perfboard)")
place("Connector_Generic:Conn_01x04", "J7", "To button board (main side)", ox + 35, oy + 30,
      {"1": "+5V", "2": "LED_BTN_DIN", "3": "BTN", "4": "GND"}, fp=FP_XH(4), ref_at=(ox + 35, oy + 24), val_at=(ox + 35, oy + 39))
place("Connector_Generic:Conn_01x04", "J8", "From main board", ox + 35, oy + 72,
      {"1": "+5V", "2": "LED_BTN_DIN", "3": "BTN", "4": "GND"}, fp=FP_XH(4), ref_at=(ox + 35, oy + 66), val_at=(ox + 35, oy + 81))
place("LED:WS2812B", "D2", "WS2812B (left of button)", ox + 90, oy + 35,
      {"1": "+5V", "2": "LED_BTN_D2", "3": "GND", "4": "LED_BTN_DIN"}, fp="LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
      ref_at=(ox + 97, oy + 29), val_at=(ox + 97, oy + 43))
place("LED:WS2812B", "D3", "WS2812B (right of button)", ox + 150, oy + 35,
      {"1": "+5V", "2": None, "3": "GND", "4": "LED_BTN_D2"}, fp="LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
      ref_at=(ox + 157, oy + 29), val_at=(ox + 157, oy + 43))
place("Switch:SW_Push", "SW3", "12x12x7.3 tact (main button)", ox + 95, oy + 75, {"1": "BTN", "2": "GND"},
      ref_at=(ox + 95, oy + 71), val_at=(ox + 92, oy + 83))
C("C9", "100nF", ox + 150, oy + 75, "+5V", "GND")
text("J7 and J8 are the two ends of one 4-wire cable, so they share nets.", ox + 5, oy + 110)

# ----------------------------------------------------------------- H: IR SENSORS
ox, oy = cell(1, 2, "H. IR SENSORS: 3x TCRT5000, switched IR")
place("Transistor_FET:IRLZ44N", "Q1", "IRLZ44N", ox + 22, oy + 35, {"1": "IR_EN", "2": "IR_SW", "3": "GND"},
      fp="Package_TO_SOT_THT:TO-220-3_Vertical", ref_at=(ox + 29, oy + 33), val_at=(ox + 29, oy + 37))
R("R10", "10k", ox + 15, oy + 70, "IR_EN", "GND")
for k, (nm, sense) in enumerate([("line (carriage)", "SENSE_LINE"), ("sheet L (bed)", "SENSE_BED_L"),
                                 ("sheet R (bed)", "SENSE_BED_R")]):
    y = oy + 25 + k * 27
    jr, ur, rk, rp = f"J{9 + k}", f"U{8 + k}", f"R{11 + k}", f"R{14 + k}"
    kn = f"IR_K{k + 1}"
    place("Connector_Generic:Conn_01x04", jr, f"Sensor {nm}", ox + 65, y,
          {"1": "+5V", "2": kn, "3": sense, "4": "GND"}, fp=FP_XH(4), ref_at=(ox + 65, y - 6), val_at=(ox + 65, y + 9))
    place("Sensor_Proximity:CNY70", ur, "TCRT5000", ox + 105, y, {"1": "+5V", "2": kn, "3": sense, "4": "GND"},
          fp="OptoDevice:Vishay_CNY70", ref_at=(ox + 105, y - 6), val_at=(ox + 105, y + 7))
    R(rk, "220", ox + 160, y - 4, kn, "IR_SW", ang=90)
    R(rp, "10k", ox + 160, y + 5, sense, "+3V3", ang=90)
text("IR LEDs: 5 V -> LED -> 220R -> Q1 (~17 mA each). Firmware reads with IR off, then on, and subtracts,", ox + 5, oy + 106)
text("so room light and an open lid don't matter. Paper pulls SENSE low; ink lines read high. (CNY70 graphic.)", ox + 5, oy + 110)

# ----------------------------------------------------------------- I: NOTES + FALLEN
ox, oy = cell(2, 2, "I. NOTES")
for i, s_ in enumerate([
    "+12V: PD trigger -> both TMC2209 VM pins and the buck input.",
    "+5V: buck -> servo, LEDs, 74AHCT125, IR LEDs, ESP32 (via D1).",
    "+3V3: ESP32 regulator -> driver logic, FRAM, every pull-up.",
    "ESP32 pins are NOT 5 V tolerant: nothing 5 V touches a GPIO.",
    "ESP32 + drivers sit in female headers; off-board parts use JST-XH.",
]):
    text(s_, ox + 5, oy + 14 + i * 4.2)
image("fallen_logo.png", ox + CW / 2, oy + 54, width_mm=78)
text("FALLEN EDITION", ox + CW / 2 - 22.5, oy + 82, 3.6, True)
for sx in (ox + CW / 2 - 36, ox + CW / 2 + 36):
    sparkle(sx, oy + 80.2, 3.2)
sparkle(ox + CW / 2 + 44, oy + 77, 1.6)
sparkle(ox + CW / 2 - 44, oy + 83, 1.6)
for i, s_ in enumerate([
    "Built at Hack Club Fallen. It writes your lab records,",
    "in your handwriting, while you go and sleep.",
    "No hostel WiFi was harmed in the making of this machine.",
    "If the light bar is green, the page is done: go flip it.",
]):
    text(s_, ox + 18, oy + 90 + i * 4.6, 1.5)

# ================================================================= write file
title = ('(title_block (title "Lab Record Plotter: main electronics") (date "2026-11-25") (rev "1.0") '
         '(company "Lab Record Plotter") (comment 1 "Main board on 100x50 perfboard + 22x22 button board") '
         '(comment 2 "ESP32-S3 / 2x TMC2209 / FRAM / WS2812B / 3x TCRT5000"))')
out = [f'(kicad_sch (version 20230121) (generator eeschema)', f'  (uuid {ROOT})', '  (paper "A2")', "  " + title,
       '  (lib_symbols']
for lid in LIB_USED + list(CUSTOM):
    out.append("    " + LIBSYM_TXT[lid])
out.append("  )")
out += ["  " + it for it in ITEMS]
out.append(f'  (sheet_instances (path "/" (page "1")))')
out.append(")")
open(f"{PROJECT}.kicad_sch", "w").write("\n".join(out) + "\n")
json.dump(INTENDED, open("intended.json", "w"), indent=0)

# project file + local symbol library for the custom modules
open(f"{PROJECT}.kicad_pro", "w").write(json.dumps({
    "meta": {"filename": f"{PROJECT}.kicad_pro", "version": 1},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    "sheets": [[ROOT, ""]], "text_variables": {}}, indent=2))
lib = ["(kicad_symbol_lib (version 20220914) (generator kicad_symbol_editor)"]
for lid, (txt, *_r) in CUSTOM.items():
    lib.append("  " + txt.replace(f'(symbol "{lid}"', f'(symbol "{lid.split(":")[1]}"', 1))
lib.append(")")
open("PenPlotter.kicad_sym", "w").write("\n".join(lib) + "\n")
open("sym-lib-table", "w").write('(sym_lib_table\n  (lib (name "PenPlotter")(type "KiCad")(uri "${KIPRJMOD}/PenPlotter.kicad_sym")(options "")(descr "Lab Record Plotter modules"))\n)\n')
print("parts:", len(REFS), "pins:", len(INTENDED))
