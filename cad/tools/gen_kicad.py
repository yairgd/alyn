#!/usr/bin/env python3
"""Generate the ALYN pool-game KiCad projects (schematics, BOM, netlist).

Run:  python3 cad/tools/gen_kicad.py        (from anywhere)
Sources: docs/alyn_docs/pdf/*.pdf, CPU Interfaces docx, game-controller/boards/nucleo_f429zi.overlay
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kicad_lib import *

CAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------ shared symbols
R0805 = sym_res("Alyn:R", "Resistor_SMD:R_0805_2012Metric")
R1206 = sym_res("Alyn:R_1206", "Resistor_SMD:R_1206_3216Metric")
LED = sym_diode("Alyn:LED", "D", "LED_THT:LED_D3.0mm", "LED indicator")
ZEN = sym_diode("Alyn:BZX84C5V6", "D", "Package_TO_SOT_SMD:SOT-23", "Zener 5.6V (VERIFY SOT-23 pin order: K=3, A=1 per drawing)", zener=True)
ZEN.pins[0] = ("1", "A", "passive", 0, 3.81, 270, 2.54)
ZEN.pins[1] = ("3", "K", "passive", 0, -3.81, 90, 2.54)
ZEN.pinmap = {p[0]: p for p in ZEN.pins}
# NB: zener is drawn with the cathode on the *bottom* pin of the symbol; see zen() helper for nets.
DIODE = sym_diode("Alyn:Diode", "D", "Diode_SMD:D_SMA", "Power diode")
NMOS = sym_fet("Alyn:DMG3414UQ-7", "N", "Package_TO_SOT_SMD:SOT-23", "N-MOSFET 20V 4.2A (Diodes Inc DMG3414UQ-7)", {"G": "1", "S": "2", "D": "3"})
PMOS = sym_fet("Alyn:IRF9610", "P", "Package_TO_SOT_THT:TO-220-3_Vertical", "P-MOSFET 200V (IRF9610)", {"G": "1", "D": "2", "S": "3"})

def nm(G, D, S):  return {"1": G, "3": D, "2": S}          # DMG3414 pads G1 S2 D3
def pm(G, S, D):  return {"1": G, "3": S, "2": D}          # IRF9610 pads G1 D2 S3
def res(a, b):    return {"1": a, "2": b}                  # a on top/left, b bottom/right
def led(a, k):    return {"1": a, "2": k}
def zen(k, a):    return {"3": a, "1": k}                  # symbol: pin1 top shown as A in lib; see note below
# zener symbol: top pin ("1", A) bottom pin ("3", K).  For a clamp to GND we want K on the signal side:
def clamp(sig, gnd="GND"): return {"3": sig, "1": gnd}      # K(3)=signal, A(1)=GND  (drawn upside-down but electrically right)

def conn(name, labels, cols, fp, desc, start=1):
    return sym_conn(name, [(str(i + start), l) for i, l in enumerate(labels)], cols, fp, desc)

# =====================================================================================
#  PROJECT 1 : current design (Nucleo-F429ZI controller + underwater driver + stations)
# =====================================================================================
P = Project("alyn", CAD)

# ---------------------------------------------------------------- 01 system / cables
s = P.sheet("system_block.kicad_sch", "01 System connectivity and cables", "A2", "A", "2025-05-05",
            ["Source: SCHEMATIC1(TOP).pdf 'Connectivity-Block-Diagram' + STATION.pdf 'Upper box physical view'.",
             "Each net name below is one cable (C<n> = cable number from the docs). Block pin names are descriptive only.",
             "Charger PN9 and '220V Kumkum socket' PN21 are crossed out in the source and omitted here."])
def block(name, left, right, w=45.72):
    return sym_block("Alyn:" + name, [(str(i + 1), l[0]) for i, l in enumerate(left)],
                     [(str(len(left) + i + 1), r[0]) for i, r in enumerate(right)], w)
def place_block(sh, ref, title, left, right, x, y, w=None):
    ml = max([len(l[0]) for l in left] or [0]); mr = max([len(r[0]) for r in right] or [0])
    w = math.ceil(((ml + mr) * 1.27 + 6) / 2.54) * 2.54
    sym = block("Blk_" + ref, left, right, max(w, 20.32))
    nets = {}
    for i, l in enumerate(left): nets[str(i + 1)] = l[1]
    for i, r in enumerate(right): nets[str(len(left) + i + 1)] = r[1]
    sh.part(sym, ref, title, x, y, nets)

place_block(s, "SW1", "ON/OFF switch (12V) PN16", [], [("12V (cable 15)", "C15_12V"), ("GND", "C15_GND")], 70, 60)
place_block(s, "PS1", "Power Supply PCB PN25 (in 12V, out 12V/5V/5V)",
            [("IN 12V (cable 15)", "C15_12V"), ("IN GND", "C15_GND"), ("IN PN20 power", "C20_PWR"), ("IN PN20 GND", "C20_GND")],
            [("5V/12V to uC", "C_UC_PWR"), ("5V USB (6.3.4)", "C634_5V"), ("5V Display (6.3.5)", "C635_5V"), ("12V Driver (6.3.2)", "C632_12V"), ("GND", "C_PS_GND")],
            190, 110)
place_block(s, "UC1", "uController PCB PN4.1 (Nucleo-F429ZI)",
            [("PWR in 5V/12V", "C_UC_PWR"), ("CN1 5V USB (6.3.4)", "C634_5V"), ("GND", "C_PS_GND")],
            [("CN7 Display (7.1)", "C71_DISPLAY"), ("CN10 Driver (6.3.1/7.2)", "C631_CTRL"), ("Joystick (14.1)", "C141_JOY"), ("JTAG", "JTAG_PORT")],
            330, 110)
place_block(s, "DM1", "Display Matrix PN6.1.1", [("Data (7.1)", "C71_DISPLAY"), ("5V (6.3.5)", "C635_5V"), ("GND", "C_PS_GND")], [], 470, 50)
place_block(s, "ESD1", "ESD protection PCB PN14.4", [("from uC (14.1)", "C141_JOY")], [("to joystick (14.2)", "C142_JOY")], 470, 120)
place_block(s, "JS1", "Joystick (cable 14.3, 1700 mm)", [("signals", "C142_JOY")], [], 470, 180)
place_block(s, "DRV1", "Underwater Driver PCB PN8",
            [("CTRL from uC", "C631_CTRL"), ("12V (6.3.2)", "C632_12V"), ("GND", "C_PS_GND")],
            [("sensor bus (6.3.3)", "C633_BUS")], 330, 250)
place_block(s, "ST1", "Sensors #1..#8 (stations, daisy chain)", [("Shore-Pool #38 (4.4 m)", "C633_BUS")], [("Pool-Pool #40 x7", "C40_NEXT")], 470, 250)
place_block(s, "CH1", "Charger 220V/12V PCB PN24.2", [("220V in", "MAINS_220V")], [("12V out (24.3)", "C243_12V")], 70, 340)
place_block(s, "BB1", "Battery box (lower box) ASSY#18 + Battery 12V PN19",
            [("charger in (24.3)", "C243_12V")], [("PWR out (PN20)", "C20_PWR"), ("GND", "C20_GND")], 200, 340)
s.text("Battery box -> upper box: cable PN20, length TBD (Yaron).", 40, 380)

# ---------------------------------------------------------------- 02 controller
s = P.sheet("controller_nucleo.kicad_sch", "02 Controller: Nucleo-F429ZI interface (CN10 / keypad)", "A3", "A", "2025-05-05",
            ["GPIO names come from game-controller/boards/nucleo_f429zi.overlay (Zephyr device tree).",
             "Connector J3 pin n mates driver J3 pin n (Elec drawing: 'PN10 to CN10 (uC)').",
             "ADC channels in the overlay: PB1 (ch9), PA1 (ch1), PA4 (ch4) - signal assignment is NOT in the sources (TBD).",
             "PA4 is also SPI1 NSS (LED panel LAT) in the overlay: check for conflict before using it as an ADC input."])
J3L = ["", "", "AGND", "", "GND", "", "RGB_CURRENT_SENSE", "", "Station_Sense_R_OR_G", "", "Station_Sense_B_OR_G", "", "", "", "", "", "", "",
       "", "STATION-0", "STATION-1", "", "STATION-2", "STATION-3", "STATION-4", "STATION-5", "GND", "STATION-6", "STATION-7", "DIG_SW_STATE",
       "R-OUT", "G-OUT", "B-OUT", "ADDR_STATE", "", ""]
J3_PINNAME_GPIO = {"STATION-0": "PE7", "STATION-1": "PD12", "STATION-2": "PD11", "STATION-3": "PE10", "STATION-4": "PE2", "STATION-5": "PE12",
                   "STATION-6": "PE14", "STATION-7": "PA0", "R-OUT": "PB0", "G-OUT": "PF13", "B-OUT": "PE0"}
def j3_syms(role):
    lab = []
    for i, n in enumerate(J3L):
        if n: lab.append((str(i + 1), n + (f" [{J3_PINNAME_GPIO[n]}]" if role == "uc" and n in J3_PINNAME_GPIO else "")))
        else: lab.append((str(i + 1), "NC"))
    return sym_conn("Alyn:CN10_Nucleo" if role == "uc" else "Alyn:J3_Driver_18x2", lab, 2, "Connector_PinHeader_2.54mm:PinHeader_2x18_P2.54mm_Vertical", "2x18 0.1in header")
cn10 = j3_syms("uc")
s.part(cn10, "CN10", "Nucleo-F429ZI CN10 (to driver J3)", 130, 120, {str(i + 1): n for i, n in enumerate(J3L) if n})
keys = ["BTN_UP [PF2]", "BTN_DOWN [PF0]", "BTN_LEFT [PD0]", "BTN_RIGHT [PF1]", "BTN_MIDDLE [PD1]", "BTN_STOP_BLINK [PE15]", "GND"]
kn = {str(i + 1): l.split(" ")[0] for i, l in enumerate(keys)}
kn["7"] = "GND"
s.part(conn("Alyn:Keypad_7", keys, 1, "Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical", "Joystick/keypad (active low, pull-up)"),
       "J10", "Joystick / keypad (14.1)", 270, 100, kn)
s.text("Buttons are GPIO_ACTIVE_LOW with internal pull-up (overlay). Long-press = 2000 ms (zephyr,input-longpress).", 215, 140)
s.text("Station enable outputs (overlay 'enables'): STATION-0..7 = PE7, PD12, PD11, PE10, PE2, PE12, PE14, PA0.", 20, 200)
s.text("RGB outputs: R=PB0, G=PF13, B=PE0 (overlay station_led_r/g/b).", 20, 206)
s.text("LED panel (HUB75-style) uses SPI1: NSS=PA4, SCK=PB3, MISO=PB4, MOSI=PB5; row mux A..D = PA7, PD14, PD15, PF12; OE = PA6.", 20, 212)
s.text("Console: USART3 (shell).", 20, 218)

# ---------------------------------------------------------------- 03 underwater driver
s = P.sheet("underwater_driver.kicad_sch", "03 Underwater driver PCB (PN8) - 8 station drivers + RGB driver", "A2", "A", "2025-05-05",
            ["Source: '3(E) Under Water Driver-Elec..pdf' (rev 05-05-2025).",
             "Per station: DMG3414 pulls the gate node of an IRF9610 low through an indicator LED, IRF9610 switches +12V to ANODE-n.",
             "RGB: three DMG3414 sink the common cathode lines R/G/B-CATODE through R84 0.1R (RGB_CURRENT_SENSE, 0.1 V/A).",
             "Ambiguities: R116 label overlaps R79 in the PDF (assumed G->B_OR_G); D11 is printed twice (blue indicator named D13 here)."])
R104 = [104, 105, 106, 107, 108, 109, 110, 111]
RPD = [96, 97, 98, 99, 100, 101, 102, 103]
RPU = [77, 85, 86, 87, 88, 89, 90, 91]
QP = [28, 34, 36, 38, 40, 42, 44, 46]
for i in range(8):
    y = 45 + i * 40
    s.part(R0805, f"R{R104[i]}", "1k", 40, y, res(f"STATION-{i}", f"GN{i}"), rot=90)
    s.part(R0805, f"R{RPD[i]}", "10k", 68, y + 20, res(f"GN{i}", "GND"))
    s.part(NMOS, f"Q{i+1}", "DMG3414UQ-7", 90, y, nm(f"GN{i}", f"DN{i}", "GND"))
    s.part(LED, f"D{i+1}", "LED", 125, y, led(f"PG{i}", f"DN{i}"))
    s.part(R0805, f"R{RPU[i]}", "10k", 150, y, res("+12V", f"PG{i}"))
    s.part(PMOS, f"Q{QP[i]}", "IRF9610", 185, y, pm(f"PG{i}", "+12V", f"ANODE-{i}"))
s.text("IRF9610: P-channel, TO-220. Station n active when STATION-n is high.", 40, 25)
# J1 power, J2 stations, J3 controller
s.part(conn("Alyn:Barrel_PP3", ["12V", "GND"], 1, "Connector_BarrelJack:BarrelJack_Horizontal", "2.1/5.5 mm socket (mate PP3-002A)"),
       "J1", "12V in (2.1/5.5 barrel)", 360, 45, {"1": "+12V", "2": "GND"})
J2L = [f"ANODE-{i}" for i in range(8)] + ["NC", "R-CATODE", "NC", "G-CATODE", "NC", "B-CATODE", "NC", "SW_STATE"]
s.part(conn("Alyn:J2_Stations_16", J2L, 1, "Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical", "to STATIONs: 8x3 LEDs, 8x1 switches"),
       "J2", "to STATIONs (16)", 400, 120, {str(i + 1): n for i, n in enumerate(J2L) if n != "NC"})
j3 = j3_syms("drv")
s.part(j3, "J3", "to uC (CN10)", 480, 120, {str(i + 1): n for i, n in enumerate(J3L) if n})
# RGB driver
for k, (c, col) in enumerate([("R", "R-OUT"), ("G", "G-OUT"), ("B", "B-OUT")]):
    y = 385 + 0
    x = 250 + k * 70
    q_ref = {"R": 30, "G": 31, "B": 32}[c]; rg = {"R": 117, "G": 118, "B": 119}[c]; ri = {"R": 81, "G": 82, "B": 83}[c]; di = {"R": 11, "G": 12, "B": 13}[c]
    s.part(R0805, f"R{rg}", "1k", x - 40, 345, res(col, f"RG{c}"), rot=90)
    s.part(NMOS, f"Q{q_ref}", "DMG3414UQ-7", x, 345, nm(f"RG{c}", f"{c}-CATODE", "RGB_CURRENT_SENSE"))
    s.part(R0805, f"R{ri}", "1k", x - 40, 375, res(col, f"IND{c}"))
    s.part(LED, f"D{di}", "LED", x - 40, 395, led(f"IND{c}", "GND"))
s.part(R0805, "R84", "0R1", 330, 385, res("RGB_CURRENT_SENSE", "GND"))
s.text("RGB_CURRENT_SENSE: V = 0.1 V per ampere (read while switches are pressed).", 230, 415)
# sensing (testability)
s.part(R0805, "R78", "10k", 40, 350, res("R-CATODE", "Station_Sense_R_OR_G"), rot=90)
s.part(R0805, "R79", "10k", 40, 365, res("G-CATODE", "Station_Sense_R_OR_G"), rot=90)
s.part(R0805, "R116", "10k", 40, 380, res("G-CATODE", "Station_Sense_B_OR_G"), rot=90)
s.part(R0805, "R80", "10k", 40, 395, res("B-CATODE", "Station_Sense_B_OR_G"), rot=90)
s.part(R0805, "R112", "2k7", 130, 355, res("Station_Sense_R_OR_G", "GND"))
s.part(R0805, "R113", "2k7", 130, 390, res("Station_Sense_B_OR_G", "GND"))
s.text("Testability: sense all LEDs of all stations while switches are NOT pressed.", 20, 330)
# SW_STATE conditioning
s.part(R0805, "R94", "10k", 400, 300, res("SW_STATE", "DIG_SW_STATE"), rot=90)
s.part(ZEN, "D28", "BZX84C5V6", 430, 320, clamp("DIG_SW_STATE"))
s.part(R0805, "R95", "2k7", 460, 320, res("DIG_SW_STATE", "GND"))
s.part(R0805, "R93", "10k", 400, 350, res("SW_STATE", "ADDR_STATE"), rot=90)
s.part(ZEN, "D27", "BZX84C5V6", 430, 370, clamp("ADDR_STATE"))
s.text("DIG_SW_STATE = 1 while <addr> AND sw_pressed.  ADDR_STATE = 1 while <addr> (per drawing).", 380, 285)

# ---------------------------------------------------------------- 04 station
s = P.sheet("station_sensor.kicad_sch", "04 Station sensor PCB (one of 8, IP68 box)", "A3", "A", "2025-05-05",
            ["Source: STATION.pdf. J1 = input (to/from previous station), J2 = output (next station), pass-through 1:1.",
             "J3 = address select: a jumper from ANODE-N to ANODE-<n> sets the station number (8 positions).",
             "J5 = reed switch (rotor magnet). R44 10k keeps a trickle current in the RGB LED when released; pressed = full current.",
             "INTERPRETATION: SW_STATE is tied to LED-ANODE; the PDF is ambiguous (pin 1/15/16 of the mini PCB drawing differ from the driver J2 map)."])
st16 = ["ANODE-0", "ANODE-1", "ANODE-2", "ANODE-3", "ANODE-4", "ANODE-5", "ANODE-6", "ANODE-7", "NC", "R-CATODE", "NC", "G-CATODE", "NC", "B-CATODE", "NC", "SW_STATE"]
for ref, x, ttl in (("J1", 70, "J1 INPUT (16) from previous station / driver"), ("J2", 300, "J2 OUTPUT (16) to next station")):
    s.part(conn("Alyn:Stn_16", st16, 1, "Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical", "IP68 16-way"), ref, ttl, x, 110,
           {str(i + 1): n for i, n in enumerate(st16) if n != "NC"})
s.part(conn("Alyn:Stn_Addr9", ["ANODE-N"] + [f"ANODE-{i}" for i in range(8)], 1, "Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical", "Address select"),
       "J3", "J3 address select (jumper)", 180, 110, {"1": "ANODE-N", **{str(i + 2): f"ANODE-{i}" for i in range(8)}})
s.part(conn("Alyn:Stn_Sw", ["ANODE-N", "LED-ANODE"], 1, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "Reed switch (P5)"),
       "J5", "J5 reed switch P5 (rotor)", 70, 220, {"1": "ANODE-N", "2": "LED-ANODE"})
s.part(conn("Alyn:Stn_Led4", ["LED-ANODE", "R-CATODE", "G-CATODE", "B-CATODE"], 1, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "RGB LED flex (IP68 4-way)"),
       "J4", "J4 RGB LED flex", 300, 220, {"1": "LED-ANODE", "2": "R-CATODE", "3": "G-CATODE", "4": "B-CATODE"})
s.part(R0805, "R44", "10k", 180, 220, res("ANODE-N", "LED-ANODE"))
s.part(R0805, "R94S", "0R", 180, 265, res("SW_STATE", "LED-ANODE"))
s.text("R94S (0R) is the 'SW_STATE = LED-ANODE' interpretation; remove/replace once the real circuit is confirmed.", 40, 290)

# ---------------------------------------------------------------- 05 cable sensor chain
s = P.sheet("cable_sensor_chain.kicad_sch", "05 Cables: driver -> stations (6.3.3, #38, #40, RGB flex)", "A3", "A", "2025-05-05",
            ["Straight 1:1 16-conductor cables; net names equal the driver J2 / station J1 nets so the whole chain is one netlist.",
             "Cable#6.3.3 = driver J2 to IP68 bulkhead; #38 Shore-Pool 4.4 m; #40 Pool-Pool 1.7 m / 3.6 m, max 7 duplications.",
             "Each station also has a 4-way IP68 RGB LED flex (LED-ANODE, R, G, B)."])
def cab16(ref, title, x, y, sfx=""):
    lab = [f"ANODE-{i}" for i in range(8)] + ["NC", "R-CATODE", "NC", "G-CATODE", "NC", "B-CATODE", "NC", "SW_STATE"]
    s.part(conn("Alyn:Cab16", lab, 1, "", "cable end, 16-way"), ref, title, x, y, {str(i + 1): n for i, n in enumerate(lab) if n != "NC"})
cab16("X1", "6.3.3 end A: driver J2 plug", 60, 90); cab16("X2", "6.3.3 end B: IP68 male", 150, 90)
cab16("X3", "#38 end A: IP68 female (shore)", 240, 90); cab16("X4", "#38 end B: station-1 J1", 330, 90)
cab16("X5", "#40 end A: station-n J2", 240, 190); cab16("X6", "#40 end B: station-n+1 J1", 330, 190)
s.part(conn("Alyn:Cab4", ["LED-ANODE", "R-CATODE", "G-CATODE", "B-CATODE"], 1, "", "RGB LED flex 4-way"), "X7", "RGB LED flex (per station)", 60, 190,
       {"1": "LED-ANODE", "2": "R-CATODE", "3": "G-CATODE", "4": "B-CATODE"})

# ---------------------------------------------------------------- 06 cable CN7 LED panel
s = P.sheet("cable_led_panel.kicad_sch", "06 Cable: CPU CN7 -> LED panel (PUT_IN / PUT_OUT)", "A3", "A", "2025-05-05",
            ["Source: CPU Interfaces.Alyn Pool.05-05-2025.docx, section 1 (wiring table). L1 = 300 mm, L2 = 200 mm (TBD Yaron).",
             "X1 = CN7 2x10 0.1in male (Nucleo ZIO), X2 = LED panel PUT_IN 2x8 female, X3 = LED panel PUT_OUT 2x8 female (same wires, 1:1).",
             "CN7 pins for G1,B1,R2,G2,B2 are not given in the docs (TBD) - left open on the CPU side.",
             "Net names HUB_* are private to this cable; they are NOT connected to the driver netlist."])
hub = [("R1", "Brown", "13", "D22 PB5 SPI_B MOSI"), ("G1", "Red", None, "TBD"), ("B1", "Orange", None, "TBD"), ("GND", "Yellow", "8", "GND"),
       ("R2", "Green", None, "TBD"), ("G2", "Blue", None, "TBD"), ("B2", "Purple", None, "TBD"), ("NC", "Gray", None, "N.C."),
       ("A", "White", "14", "D11 PA7 mux(4) A [LSB]"), ("B", "Black", "16", "D10 PD14 mux(3) B"), ("C", "Brown2", "18", "D9 PD15 mux(2) C"),
       ("D", "Red2", "20", "D8 PF12 mux(1) D [MSB]"), ("CLK", "Orange2", "15", "D23 PB3 SPI_B SCK"), ("LAT", "Yellow2", "17", "D24 PA4 SPI_B CS (LAT/STB)"),
       ("OE", "Green2", "12", "D12 PA6 line enable"), ("NC", "Blue2", None, "N.C.")]
cn7_names = {str(i): "NC" for i in range(1, 21)}
x1 = {}
for idx, (sig, col, pin, desc) in enumerate(hub):
    if pin: cn7_names[pin] = f"{sig} {desc.split(' ')[1] if desc[0]=='D' else ''}".strip(); x1[pin] = f"HUB_{sig}" if sig != "GND" else "HUB_GND"
cn7_lab = [(str(i), cn7_names[str(i)]) for i in range(1, 21)]
s.part(sym_conn("Alyn:CN7_2x10", cn7_lab, 2, "Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical", "Nucleo-144 ZIO CN7"), "X1", "CN7 (Nucleo ZIO)", 80, 100, x1)
put = [(str(i + 1), f"{h[0]} ({h[1]})") for i, h in enumerate(hub)]
pin_nets = {str(i + 1): (f"HUB_{h[0]}" if h[0] != "NC" else None) for i, h in enumerate(hub)}
s.part(sym_conn("Alyn:Panel_2x8", put, 2, "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "HUB75 style 2x8"), "X2", "LED panel PUT_IN (2x8 female)", 230, 100, pin_nets)
s.part(sym_conn("Alyn:Panel_2x8", put, 2, "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "HUB75 style 2x8"), "X3", "LED panel PUT_OUT (2x8 female)", 380, 100, pin_nets)
s.text("Wire colours INPUT-1..16: Brown, Red, Orange, Yellow, Green, Blue, Purple, Gray, White, Black, Brown2, Red2, Orange2, Yellow2, Green2, Blue2.", 40, 190)

# ---------------------------------------------------------------- 07 cable CN9 -> driver
s = P.sheet("cable_cn9_driver.kicad_sch", "07 Cable: CPU CN9 -> underwater sensor & LED driver (older table, 15/04/2024)", "A3", "A", "2025-05-05",
            ["Source: CPU Interfaces docx, section 2. Even CN9 pins for STATION-4..7 are given in parentheses (tentative) in the docx.",
             "NOTE: the Zephyr overlay (STATION-n = PE7,PD12,...; R/G/B = PB0,PF13,PE0) and the Elec drawing (J3 -> CN10) do NOT match this table;",
             "the CN9 cable looks like the previous hardware revision. PA7/PF2/PF1/PF0 here also collide with mux/keypad pins in the overlay.",
             "Net names CN9_* are private to this cable."])
cn9 = [("1", "Brown", "NC", None, "N.C."), ("2", "Red", "1", "A0 PA3", "STATION-0"), ("3", "Orange", "3", "A1 PC0", "STATION-1"),
       ("4", "Yellow", "5", "A2 PC3", "STATION-2"), ("5", "Green", "7", "A3 PF3", "STATION-3"), ("6", "Blue", "(2)", None, "STATION-4"),
       ("7", "Purple", "(4)", None, "STATION-5"), ("8", "Gray", "(6)", None, "STATION-6"), ("9", "White", "(8)", None, "STATION-7"),
       ("10", "Black", "9", "A4 PF5/PB9", "DIG_SW_STATE"), ("11", "Brown2", "11", "A5 PF10/PB8", "R-OUT"), ("12", "Red2", "15", "D71 PA7", "G-OUT"),
       ("13", "Orange2", "17", "D70 PF2", "B-OUT"), ("14", "Yellow2", "19", "D69 PF1", "ADDR_STATE"), ("15", "Green2", "21", "D68 PF0", "RGB_CURRENT_SENSE"),
       ("16", "Blue2", "23", "GND", "GND")]
lab9 = {}
nets9 = {}
for (inp, col, cpin, cdesc, sig) in cn9:
    if sig == "N.C.": continue
    cpin_n = cpin.strip("()")
    lab9[cpin_n] = f"{sig} {cdesc or ''}".strip()
    nets9[cpin_n] = f"CN9_{sig}"
cn9_lab = [(str(i), lab9.get(str(i), "NC")) for i in range(1, 31)]
s.part(sym_conn("Alyn:CN9_2x15", cn9_lab, 2, "Connector_PinHeader_2.54mm:PinHeader_2x15_P2.54mm_Vertical", "Nucleo-144 ZIO CN9 (selected pins)"), "X1", "CN9 (Nucleo ZIO)", 90, 150, nets9)
d16 = [(inp, f"{sig} ({col})") for (inp, col, cpin, cdesc, sig) in cn9]
s.part(sym_conn("Alyn:DrvIn16", d16, 1, "Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical", "driver INPUT-1..16"), "X2", "Driver INPUT-1..16", 290, 150,
       {inp: f"CN9_{sig}" for (inp, col, cpin, cdesc, sig) in cn9 if sig != "N.C."})

P.write()
import csv as _csv
with open(os.path.join(CAD, "cables.csv"), "w", newline="") as f:
    w = _csv.writer(f)
    w.writerow(["cable", "conductor", "wire_colour", "cpu_pin", "cpu_signal", "far_end_pin", "far_end_signal", "note"])
    for i, (sig, col, pin, desc) in enumerate(hub):
        w.writerow(["CN7->LED panel", i + 1, col, f"CN7.{pin}" if pin else "TBD", desc, f"PUT_IN/PUT_OUT.{i+1}", sig, "PUT_OUT wired 1:1 in parallel; L1=300mm L2=200mm TBD"])
    for (inp, col, cpin, cdesc, sg) in cn9:
        w.writerow(["CN9->driver INPUT", inp, col, f"CN9.{cpin}" if cdesc or cpin.startswith('(') else "-", cdesc or "", f"INPUT-{inp}", sg, "older revision; even pins tentative" if cpin.startswith('(') else ""])

# =====================================================================================
#  PROJECT 2 : legacy Arduino Mega 2560 shield (Feb 2025 drawings)
# =====================================================================================
L = Project("alyn_legacy_mega_shield", os.path.join(CAD, "legacy_mega_shield"))
s = L.sheet("up_interface.kicad_sch", "3-uP-IF: Arduino Mega interface", "A3", "A", "2025-02-27",
            ["Source: uP-Interface.pdf p.1 'ALYN WATER GAME 3-uP-IF'. Legacy (Arduino Mega 2560 Rev3) - superseded by the Nucleo-F429ZI design.",
             "STATION-n = PAn, R/G/B-OUT = PC0/PC1/PC2 (amplifier board = rgb driver, see ../underwater_driver). D4 direction assumed 12V -> VIN (11.3V).",
             "J1 pin 2 (IOREF) is crossed out in the drawing."])
s.part(conn("Alyn:Mega_PWR8", ["NC", "IOREF(x)", "RESET", "+3V3", "+5V", "GND", "GND", "VIN_11.3V"], 1, "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "Arduino power header"),
       "J1", "J1 power (to Mega)", 60, 60, {"3": "RESET", "4": "+3V3", "5": "+5V", "6": "GND", "7": "GND", "8": "VIN_11.3V"})
x18 = {1: "+5V", 2: "+5V", 3: "PA0", 4: "PA1", 5: "PA2", 6: "PA3", 7: "PA4", 8: "PA5", 9: "PA6", 10: "PA7", 11: "PC7", 12: "PC6", 13: "PC5", 14: "PC4",
       15: "PC3", 16: "PC2", 17: "PC1", 18: "PC0", 19: "", 20: "", 21: "", 22: "", 23: "PL7", 24: "PL6", 25: "PL5", 26: "PL4", 27: "PL3", 28: "PL2",
       29: "PL1", 30: "PL0", 31: "PB3", 32: "PB2", 33: "PB1", 34: "PB0", 35: "GND", 36: "GND"}
x18[2] = "+5V"
sig = {"PA%d" % i: f"STATION-{i}" for i in range(8)}
sig.update({"PC0": "R-OUT", "PC1": "G-OUT", "PC2": "B-OUT"})
lab = [(str(i), x18[i] or "NC") for i in range(1, 37)]
nets = {str(i): sig.get(x18[i], x18[i]) for i in range(1, 37) if x18[i]}
s.part(sym_conn("Alyn:XIO_18x2", lab, 2, "Connector_PinHeader_2.54mm:PinHeader_2x18_P2.54mm_Vertical", "Mega XIO digital"), "J2", "J2 XIO (digital)", 190, 110, nets)
s.part(conn("Alyn:Keypad8", [f"PL{i}" for i in range(8)], 1, "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "to keypad"), "J5", "J5 to keypad", 330, 60, {str(i + 1): f"PL{i}" for i in range(8)})
s.part(conn("Alyn:Pwr2", ["12V_EXT", "GND"], 1, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "12V PS in (12V/3A)"), "J4", "J4 12V PS IN", 330, 110, {"1": "12V_EXT", "2": "GND"})
s.part(DIODE, "D4", "DIODE", 330, 150, led("12V_EXT", "VIN_11.3V"))
s.part(conn("Alyn:Analog24", [f"A{i+1}" if i not in (7, 8, 9, 10) else f"ADC{i-7}" for i in range(24)], 1, "Connector_PinHeader_2.54mm:PinHeader_1x24_P2.54mm_Vertical", "Mega analog"),
       "J8", "J8 analog in (1x24)", 60, 190, {"8": "RGB_SENSE_ADC", "9": "COMM_SWITCH_ADC"})
s.part(R0805, "R6", "0R", 150, 250, res("RGB_SENSE_ADC", "RGB_CURRENT_SENSE"), rot=90)
s.part(R0805, "R9", "0R", 150, 275, res("COMM_SWITCH_ADC", "SW_STATE_DIV"), rot=90)
s.part(R0805, "R5", "12k", 210, 275, res("SW_STATE_DIV", "SW_STATE"), rot=90)
s.part(R0805, "R4", "12k", 250, 295, res("SW_STATE_DIV", "GND"))
s.part(ZEN, "D5", "Zener 5V", 280, 295, clamp("SW_STATE_DIV"))
s.part(conn("Alyn:J9_Amp16", ["NC"] + [f"STATION-{i}" for i in range(8)] + ["SW_STATE", "R-OUT", "G-OUT", "B-OUT", "NC", "RGB_CURRENT_SENSE", "GND"], 1,
            "Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical", "to RGB amplifier board (3-RGB Amplifier J9)"), "J9", "J9 to RGB amplifier board", 420, 230,
       {**{str(i + 2): f"STATION-{i}" for i in range(8)}, "10": "SW_STATE", "11": "R-OUT", "12": "G-OUT", "13": "B-OUT", "15": "RGB_CURRENT_SENSE", "16": "GND"})
s.text("SWITCH status: 1 = station ON, switch released; 0 = station ON, switch pressed, or station OFF.", 150, 320)
s.text("V = 0.1 V/A on RGB-SENSE (ADC0).", 150, 326)

s = L.sheet("uc_interface.kicad_sch", "4-uC-Interface_A: LCD 2x16 + 2-digit 7-segment drive", "A3", "A", "2025-02-27",
            ["Source: uP-Interface.pdf p.2. 7-seg 12V: 7x 60mA@8.15V + 1x30mA@4.1V (SA40-18CGKWA). Segment resistors 63R 1206 (2.5V/20mA).",
             "Digit anodes: P-MOS Q5/Q14 'MOSFET P' (part not given in the PDF) driven by DMG3414 Q6/Q15 from PB5/PB4 via 0R.",
             "J11 (12V) is crossed out. PB7=LED. PWM jumper JP6 = PB6, PB5, PB4 (as drawn)."])
Q_P = sym_fet("Alyn:MOSFET_P_generic", "P", "Package_TO_SOT_SMD:SOT-23", "P-MOSFET (part number missing in source)", {"G": "1", "S": "2", "D": "3"})
s.part(conn("Alyn:Hdr26", ["NC", "NC", "5V", "NC", "PB7_LED", "PB6", "PB5", "PB4", "PH6", "PH5", "PH4", "PH3", "PE3", "NC", "PE5", "PE4", "PE1", "PE0", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC"],
               1, "Connector_PinHeader_2.54mm:PinHeader_1x26_P2.54mm_Vertical", "from Mega"), "J7", "J7 from Mega (1x26)", 50, 120,
       {"3": "+5V", "5": "PB7_LED", "6": "PB6", "7": "PB5", "8": "PB4", "9": "PH6", "10": "PH5", "11": "PH4", "12": "PH3", "13": "PE3", "15": "PE5", "16": "PE4", "17": "PE1", "18": "PE0"})
for k, (qp, qn, rt, rb, rg, pb, an) in enumerate([("Q5", "Q6", 2, 11, 14, "PB5", "7SEG_ANOD_1"), ("Q14", "Q15", 10, 12, 15, "PB4", "7SEG_ANOD_2")]):
    x = 170 + k * 70
    s.part(R0805, f"R{rt}", "10k", x, 40, res("DISP_PWR", f"PGD{k}"))
    s.part(Q_P, qp, "MOSFET P", x + 20, 60, pm(f"PGD{k}", "DISP_PWR", f"SEG_ANODE_{k+1}"))
    s.part(R0805, f"R{rb}", "10k", x, 75, res(f"PGD{k}", f"GD{k}"))
    s.part(NMOS, qn, "DMG3414UQ-7", x, 100, nm(f"GATE{k}", f"GD{k}", "GND"))
    s.part(R0805, f"R{rg}", "0R", x - 30, 100, res(pb, f"GATE{k}"), rot=90)
s.part(R0805, "R76", "0R", 120, 40, res("+5V", "DISP_PWR"), rot=90)
seg = ["DP", "a", "b", "c", "d", "e", "f", "g"]
pe = ["PE0", "PE1", "PE3", "PE4", "PE5", "PH3", "PH4", "PH5"]
for i, (sg, pn) in enumerate(zip(seg, pe)):
    x = 60 + i * 40
    rr = (20 + i) if i == 0 else (20 + i)
    s.part(R0805, f"R{20+i}", "0R" if i == 0 else "1k", x, 190, res(pn, f"GS_{sg}"))
    s.part(NMOS, ["Q13", "Q12", "Q4", "Q7", "Q8", "Q9", "Q10", "Q11"][i], "DMG3414UQ-7", x, 225, nm(f"GS_{sg}", f"SEGK_{sg}", "GND"))
    s.part(R1206, f"R{30+i}", "63R", x, 260, res(f"SEG_{sg}", f"SEGK_{sg}"))
s.text("LCD 2x16 char: socket requested ('please put socket for LCD'). 7-segment common-anode nets SEG_ANODE_1/2 and segment nets SEG_a..g/DP go to the display module.", 40, 290)
s.text("Segment nets SEG_<x> are left open here: the 7-segment/LCD module pinout is not in the sources.", 40, 296)

s = L.sheet("power_on.kicad_sch", "Power-on switch (legacy, 2023-07-09 sheet)", "A4", "A", "2023-07-09",
            ["Source: uP-Interface.pdf p.8. 12V_EXT switched to 12V by P-MOSFET Q26, controlled by Q27 (DMG3414) from PB6 (POWER_ON)."])
s.part(R0805, "R73", "10k", 60, 50, res("12V_EXT", "PGP"))
s.part(Q_P, "Q26", "MOSFET P", 100, 60, pm("PGP", "12V_EXT", "12V"))
s.part(R0805, "R74", "10k", 60, 85, res("PGP", "GP"))
s.part(NMOS, "Q27", "DMG3414UQ-7", 60, 110, nm("GQ27", "GP", "GND"))
s.part(R0805, "R75", "0R", 30, 110, res("PB6", "GQ27"), rot=90)
s.text("POWER_ON = PB6 high turns the 12V rail on.", 30, 140)

L.write()
print("done")
for pj in (P, L):
    print(pj.name, "sheets:", len(pj.sheets), "parts:", len(pj.parts), "nets:", len(pj.netlist))
