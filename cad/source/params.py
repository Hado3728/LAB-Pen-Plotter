"""
Lab Record Plotter — master parameters.
All units mm. Coordinate system: X to the right, Y toward the back (tower), Z up.
Origin = front-left corner of the machine footprint, on the table.

Every printed part and every placement reads from this file. Change a value here,
re-run build.py, and all STEP/STL/DXF files regenerate consistently.
"""
import math

# ------------------------------------------------------------------ tolerances
# Tuned for a typical 0.4 mm nozzle FDM printer (PETG/ASA). Print tolerance_coupon
# first and adjust these if your printer runs tight/loose.
CLR = 0.20          # sliding / slip fit, per side
CLR_TIGHT = 0.10    # snug locating fit, per side
M3_CLEAR = 3.4      # M3 clearance hole
M3_TAP = 2.8        # M3 self-tap into plastic (short engagement only)
M3_INSERT_D = 4.0   # heat-set insert hole, M3 x 5.7 (OD 4.6 knurl)
M3_INSERT_L = 6.0
M3_HEAD_D = 5.5 + 0.6  # socket head counterbore
M3_HEAD_H = 3.0 + 0.3
M3_NUT_AF = 5.5 + 0.3  # nut trap across flats
M3_NUT_H = 2.4 + 0.3
M5_CLEAR = 5.5
M5_HEAD_D = 8.5 + 0.6
M5_HEAD_H = 5.0 + 0.3

# ------------------------------------------------------------------ stock parts
EXT = 20.0                 # 2020 V/T-slot aluminium extrusion
ROD_D = 8.0                # hardened chrome rod
ROD_Y_LEN = 400.0          # standard length
ROD_X_LEN = 350.0          # standard length
ROD_HOLE = ROD_D + 0.15    # rod seat in printed part (clamped)
LM8UU = dict(d=8, D=15, L=24, groove_B=17.5, groove_W=1.1, groove_D1=14.3)
LM8UU_BORE = 15.0 + 0.15   # printed pocket, pinch-clamped
ROD6_D = 6.0
ROD6_LEN = 100.0           # 6 mm rod, cut from standard 100 mm length
LM6UU = dict(d=6, D=12, L=19)
LM6UU_BORE = 12.0 + 0.05   # light press fit

NEMA17 = dict(W=42.3, L=40.0, boss_D=22.0, boss_H=2.0, shaft_D=5.0, shaft_L=24.0,
              hole_sp=31.0, hole_d=3.0)
PULLEY = dict(L=16.0, hub_D=16.0, hub_L=7.0, flange_D=18.0, flange_T=1.0,
              teeth_W=7.0, teeth_D=12.2, pitch_D=12.73)  # GT2 20T, 5 mm bore
IDLER = dict(L=8.5, flange_D=18.0, flange_T=1.0, body_D=12.2, bore=3.0,
             pitch_D=12.73)  # GT2 20T idler, 3 mm bore (toothed or smooth)
BELT_W = 6.0
BELT_T = 1.4
R_P = PULLEY["pitch_D"] / 2.0   # belt pitch radius, pulleys and idlers

# ------------------------------------------------------------------ frame
W = 374.0                  # machine width (X)
D = 471.0                  # machine depth (Y), incl. rear tower
POST = 30.0                # front post footprint (square)
BEAM_Z0 = 42.0             # underside of frame beams -> 42 mm notebook tunnel
BEAM_Z1 = BEAM_Z0 + EXT    # 62
SIDE_BEAM_X = (6.0, W - 26.0)          # min-x of left / right side beam
SIDE_BEAM_Y = (4.0, 414.0)             # side beams run front to rear
FRONT_BEAM_Y = 5.0                     # min-y of front beam
FRONT_BEAM_X = (26.0, W - 26.0)        # between side beams (322 long)
REAR_BEAM_Y = 394.0                    # min-y of rear beam (inside tower)
REAR_BEAM_X = (26.0, W - 26.0)

# Y rods (on top of the side beams, clamped front and rear)
ROD_Y_X = (16.0, W - 16.0)
ROD_Y_Z = 74.0
ROD_Y_Y0 = 4.0                         # rod runs y = 4 .. 404

# ------------------------------------------------------------------ gantry
BLOCK_W = 40.0             # end block width (X)
BLOCK_L = 52.0             # end block length (Y): 2 x LM8UU + walls
BLOCK_Z0 = 64.0
BLOCK_Z1 = 101.25           # idler stack starts with a washer on this face
ROD_X_Z = 88.0
ROD_X_DY = 12.0            # X rods at yg +/- 12
ROD_X_X0 = 12.0            # X rods run x = 12 .. 362
FRONT_CLAMP_Y1 = 13.0      # rear face of front rod clamps (Y home stop)

CARR_W = 56.0              # carriage width (X)
CARR_DY = 22.0             # carriage body yg-22 .. yg+22
CARR_Z0 = 78.0
CARR_Z1 = 122.0

# CoreXY belts: two stacked levels
BELT_A_Z = 106.0           # lower belt (motor A, rear-right)
BELT_B_Z = 116.0           # upper belt (motor B, rear-left)
BELT_RUN_X = (20.0, W - 20.0)          # Y-run lines, left / right
IDLER_BLOCK_X = (BELT_RUN_X[0] + R_P, BELT_RUN_X[1] - R_P)

# rear corner elements
Y_FRONT_EL = 407.0          # idlers (front row in tower)
Y_BACK_EL = 439.0           # motor pulleys (back row), +4 mm tension slide

# ------------------------------------------------------------------ pen / Z
PEN_DY = 46.0              # pen axis at yg + 46 (behind carriage)
PEN_D = 10.0               # nominal pen barrel modelled (clamp takes 7-12)
PEN_LEN = 145.0
SLIDER_ROD_DX = 12.0       # two 6 mm rods at xc +/- 12
SLIDER_ROD_DY = 31.0       # at yg + 31
SLIDER_ROD_Z = (50.0, 150.0)

# ------------------------------------------------------------------ tower
TOWER_Y0 = REAR_BEAM_Y      # 394
TOWER_Z1 = 136.0
WALL = 3.0

# ------------------------------------------------------------------ bed / paper
BED_X = (32.0, W - 32.0)
BED_Y = (2.0, 392.0)
BED_CARRIER_H = 8.0
BED_PLATE_T = 3.0
PAPER_Z = BED_CARRIER_H + BED_PLATE_T     # 9
A4 = (210.0, 297.0)
A4_X0, A4_Y0 = 82.0, 85.0                 # sheet lower-left on bed
PUNCH_SP, PUNCH_EDGE, PUNCH_D = 80.0, 12.0, 6.0   # ISO 838
PIN_D = 5.5
DOCK_XY = (305.0, 382.0)                  # pen dock cup centre

# ------------------------------------------------------------------ lid
LID_T = 3.0
LID_X = (-21.0, W + 3.0)   # left side widened for the cable chain
LID_Y = (-3.0, TOWER_Y0 + 3.0)   # back panel sits on the tower's front edge
LID_Z = (BEAM_Z1, 212.0)

# ------------------------------------------------------------------ travel
YG_MIN = FRONT_CLAMP_Y1 + BLOCK_L / 2 + 0.0      # 39
YG_MAX = TOWER_Y0 - 1.0 - (PEN_DY + 10.0)        # pen clamp clears tower
XC_MIN = BLOCK_W + CARR_W / 2 + 0.0              # 68
XC_MAX = W - BLOCK_W - CARR_W / 2                # 306

# Assembly pose for the exported model
YG = 214.0
XC = 190.0
PEN_TIP_Z = PAPER_Z        # pen down on the paper

def travel_report():
    return dict(
        pen_x=(XC_MIN, XC_MAX, XC_MAX - XC_MIN),
        pen_y=(YG_MIN + PEN_DY, YG_MAX + PEN_DY, YG_MAX - YG_MIN),
    )

if __name__ == "__main__":
    print(travel_report())

# ------------------------------------------------------------------ derived Z stack
MOTOR_FACE_A = 93.5         # pulley hub-up, tooth band centred on BELT_A_Z
MOTOR_FACE_B = 103.5
IDLER_A_Z0 = BELT_A_Z - IDLER["L"] / 2      # 101.75
IDLER_B_Z0 = BELT_B_Z - IDLER["L"] / 2      # 111.75
SLIDER_H = 34.0
PEN_BELOW_SLIDER = 45.0     # pen tip sits 45 mm below the slider underside
SB = PEN_TIP_Z + PEN_BELOW_SLIDER   # slider bottom at the export pose
SERVO_AXIS = (31.0 - 0.0, 183.5)    # (y rel. gantry, z) of the servo output shaft
SERVO_ARM_R = 21.0
SERVO_X_SHAFT = 14.0        # x (rel. carriage) of the servo case top / shaft root
