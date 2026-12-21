"""Tiny KiCad 8 (.kicad_sch) writer used by gen_kicad.py.

Every pin of every part gets a short wire stub and a net label (or a power
symbol), so connectivity is explicit and does not depend on drawing geometry.
"""
import math, uuid, os, csv, collections

NS = uuid.UUID("6f1c2a2e-5b1d-4f58-9d0a-a1b2c3d4e5f6")
_ctr = collections.Counter()
def uid(key):
    _ctr[key] += 1
    return str(uuid.uuid5(NS, f"{key}#{_ctr[key]}"))

def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'

F = "(effects (font (size 1.27 1.27)))"
FH = "(effects (font (size 1.27 1.27)) hide)"

# ---------------------------------------------------------------- symbols
class Sym:
    def __init__(self, name, refp, pins, body, hw, hh, fp="", desc="", power=False, hide_names=False, hide_nums=False, in_bom=True):
        self.name, self.refp, self.pins, self.body = name, refp, pins, body
        self.hw, self.hh, self.fp, self.desc = hw, hh, fp, desc
        self.power, self.hide_names, self.hide_nums, self.in_bom = power, hide_names, hide_nums, in_bom
        self.pinmap = {p[0]: p for p in pins}   # num -> (num,name,type,x,y,ang,len)

    def lib_sexp(self):
        short = self.name.split(":")[1]
        o = [f'(symbol {q(self.name)}']
        if self.power: o.append("(power)")
        o.append("(pin_numbers hide)" if self.hide_nums else "")
        o.append("(pin_names (offset 0) hide)" if self.hide_names else "(pin_names (offset 1.016))")
        o.append(f"(exclude_from_sim no) (in_bom {'yes' if self.in_bom else 'no'}) (on_board yes)")
        o.append(f'(property "Reference" {q(self.refp)} (at 0 0 0) {F})')
        o.append(f'(property "Value" {q(short)} (at 0 0 0) {F})')
        o.append(f'(property "Footprint" {q(self.fp)} (at 0 0 0) {FH})')
        o.append(f'(property "Datasheet" "~" (at 0 0 0) {FH})')
        o.append(f'(property "Description" {q(self.desc)} (at 0 0 0) {FH})')
        o.append(f'(symbol {q(short + "_0_1")} {self.body})')
        pins = []
        for (num, name, et, x, y, ang, ln) in self.pins:
            hide = " hide" if self.power else ""
            pins.append(f'(pin {et} line (at {x:g} {y:g} {ang}) (length {ln:g}){hide} (name {q(name)} {F}) (number {q(num)} {F}))')
        o.append(f'(symbol {q(short + "_1_1")} ' + " ".join(pins) + ")")
        o.append(")")
        return " ".join(x for x in o if x)

def rect(x0, y0, x1, y1, fill="background"):
    return f"(rectangle (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) (stroke (width 0.254) (type default)) (fill (type {fill})))"
def poly(pts, fill="none"):
    return "(polyline (pts " + " ".join(f"(xy {x:g} {y:g})" for x, y in pts) + f") (stroke (width 0.254) (type default)) (fill (type {fill})))"

def sym_res(name="Alyn:R", fp="Resistor_SMD:R_0805_2012Metric"):
    return Sym(name, "R", [("1", "~", "passive", 0, 3.81, 270, 1.27), ("2", "~", "passive", 0, -3.81, 90, 1.27)],
               rect(-1.016, -2.54, 1.016, 2.54, "none"), 1.0, 3.8, fp, "Resistor", hide_names=True, hide_nums=True)
def sym_diode(name, refp="D", fp="", desc="Diode", zener=False):
    body = poly([(-1.27, 1.27), (1.27, 1.27), (0, -1.27), (-1.27, 1.27)], "outline") + " " + poly(
        [(-1.27, -1.27), (1.27, -1.27)] if not zener else [(-1.27, -0.6), (-1.27, -1.27), (1.27, -1.27), (1.27, -1.9)])
    return Sym(name, refp, [("1", "A", "passive", 0, 3.81, 270, 2.54), ("2", "K", "passive", 0, -3.81, 90, 2.54)],
               body, 1.3, 3.8, fp, desc, hide_names=True, hide_nums=True)
def sym_fet(name, pol, fp, desc, nums):
    # N: D top, S bottom.  P: S top, D bottom.  nums: pad number of G/D/S for the real package
    top, bot = ("D", "S") if pol == "N" else ("S", "D")
    body = rect(-2.54, -2.54, 2.54, 2.54) + " " + poly([(-2.54, 0), (-0.5, 0)]) + " " + poly([(-0.5, -1.5), (-0.5, 1.5)]) + " " + \
        poly([(0.5, 1.8), (0.5, 0.9)]) + poly([(0.5, 0.3), (0.5, -0.3)]) + poly([(0.5, -0.9), (0.5, -1.8)]) + poly([(0.5, 1.4), (2.54, 1.4)]) + poly([(0.5, -1.4), (2.54, -1.4)])
    body = rect(-2.54, -2.54, 2.54, 2.54, "background") + " " + poly([(-0.6, -1.3), (-0.6, 1.3)]) + " " + poly([(0.3, 1.3), (0.3, -1.3)]) + \
        " " + poly([(0.3, 0), (1.6, 0)])
    return Sym(name, "Q", [(nums["G"], "G", "input", -5.08, 0, 0, 2.54), (nums[top], top, "passive", 0, 5.08, 270, 2.54), (nums[bot], bot, "passive", 0, -5.08, 90, 2.54)],
               body, 5.0, 5.1, fp, desc, hide_nums=True)
def sym_conn(name, pins, cols=1, fp="", desc="Connector", refp="J"):
    """pins: list of (num, label).  cols=2 -> odd pins left, even pins right."""
    n = len(pins)
    maxlen = max(len(p[1]) for p in pins)
    cw = max(6, math.ceil((maxlen * 1.27 + 2) / 2.54) * 2.54)
    if cols == 1:
        rows = n; W = cw
        h = rows * 2.54
        top = (rows - 1) / 2 * 2.54
        xs = -(W / 2 + 2.54)
        pl = [(num, nm, "passive", xs, top - i * 2.54, 0, 2.54) for i, (num, nm) in enumerate(pins)]
        hw = W / 2 + 2.54
    else:
        rows = (n + 1) // 2; W = 2 * cw if cw * 2 >= 10 else 10
        h = rows * 2.54
        top = (rows - 1) / 2 * 2.54
        xl = -(W / 2 + 2.54); xr = W / 2 + 2.54
        pl = []
        for i, (num, nm) in enumerate(pins):
            r = i // 2
            if i % 2 == 0: pl.append((num, nm, "passive", xl, top - r * 2.54, 0, 2.54))
            else: pl.append((num, nm, "passive", xr, top - r * 2.54, 180, 2.54))
        hw = W / 2 + 2.54
    body = rect(-W / 2, -h / 2 - 0.0, W / 2, h / 2)
    # make sure body spans pins
    return Sym(name, refp, pl, body, hw, h / 2 + 1.3, fp, desc)

def sym_block(name, left, right, w=40.64, desc="Block", refp="U"):
    """Generic module box. left/right: list of (num,label)."""
    rows = max(len(left), len(right))
    h = max(rows, 2) * 2.54 + 2.54
    top = (rows - 1) / 2 * 2.54
    pl = []
    xl = -(w / 2 + 2.54)
    for i, (num, nm) in enumerate(left): pl.append((num, nm, "passive", xl, top - i * 2.54, 0, 2.54))
    for i, (num, nm) in enumerate(right): pl.append((num, nm, "passive", -xl, top - i * 2.54, 180, 2.54))
    return Sym(name, refp, pl, rect(-w / 2, -h / 2, w / 2, h / 2), w / 2 + 2.54, h / 2 + 1.3, "", desc)

def sym_power(name, up=True):
    short = name.split(":")[1]
    if short == "GND":
        body = poly([(0, 0), (0, -1.27), (1.27, -1.27), (0, -2.54), (-1.27, -1.27), (0, -1.27)])
        pins = [("1", short, "power_in", 0, 0, 270, 0)]
    else:
        body = poly([(-0.762, 1.27), (0, 2.54), (0.762, 1.27)]) + " " + poly([(0, 0), (0, 2.54)])
        pins = [("1", short, "power_in", 0, 0, 90, 0)]
    return Sym(name, "#PWR", pins, body, 1.3, 2.6, "", "Power symbol", power=True, hide_names=True, hide_nums=True, in_bom=False)

# ---------------------------------------------------------------- sheet
DIRS = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}   # outward direction in schematic coords
def rot_pt(x, y, rot):
    t = math.radians(rot)
    return (x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t))

POWER = {"GND": "power:GND", "+12V": "power:+12V", "+5V": "power:+5V", "+3V3": "power:+3V3"}

class Project:
    def __init__(self, name, outdir):
        self.name, self.outdir = name, outdir
        self.root_uuid = uid("root:" + name)
        self.sheets = []
        self.syms = {}
        self.pwr_count = 0
        self.netlist = collections.defaultdict(list)   # net -> [(sheet,ref,pin)]
        self.parts = []                                 # (sheet,ref,value,fp,sym)
        for k, v in POWER.items(): self.syms[v] = sym_power(v)

    def sheet(self, fname, title, paper="A3", rev="A", date="2025-05-05", notes=()):
        s = Sheet(self, fname, title, paper, rev, date, list(notes)); self.sheets.append(s); return s

    def write(self):
        os.makedirs(self.outdir, exist_ok=True)
        for s in self.sheets:
            open(os.path.join(self.outdir, s.fname), "w").write(s.emit())
        open(os.path.join(self.outdir, self.name + ".kicad_sch"), "w").write(self.emit_root())
        open(os.path.join(self.outdir, self.name + ".kicad_pro"), "w").write(
            '{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 1\n  },\n  "sheets": [],\n  "text_variables": {}\n}\n' % self.name)
        with open(os.path.join(self.outdir, "netlist.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["net", "pin_count", "connections (sheet:ref.pin)"])
            for net in sorted(self.netlist):
                c = self.netlist[net]
                w.writerow([net, len(c), " ".join(f"{a}:{b}.{p}" for a, b, p in c)])
        grp = collections.OrderedDict()
        for (sh, ref, val, fp, sym) in self.parts:
            grp.setdefault((val, fp), []).append(ref)
        with open(os.path.join(self.outdir, "bom.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["qty", "value", "footprint", "references"])
            for (val, fp), refs in grp.items():
                w.writerow([len(refs), val, fp, " ".join(sorted(refs))])

    def emit_root(self):
        o = [f'(kicad_sch (version 20231120) (generator "alyn_gen") (generator_version "8.0") (uuid {q(self.root_uuid)}) (paper "A3")',
             f'(title_block (title {q(self.name + " - overview")}) (company "ALYN pool game") (comment 1 "Reconstructed from docs/alyn_docs + game-controller"))',
             "(lib_symbols)"]
        x, y = 25.4, 38.1
        for i, s in enumerate(self.sheets):
            w, h = 66.04, 15.24
            sid = s.sheet_uuid
            o.append(f'(sheet (at {x:g} {y:g}) (size {w:g} {h:g}) (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0))'
                     f' (uuid {q(sid)}) (property "Sheetname" {q(s.title)} (at {x:g} {y-0.7:g} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))'
                     f' (property "Sheetfile" {q(s.fname)} (at {x:g} {y+h+0.6:g} 0) (effects (font (size 1.27 1.27)) (justify left top)))'
                     f' (instances (project {q(self.name)} (path {q("/" + self.root_uuid)} (page {q(str(i+2))})))))')
            y += 30.48
            if y > 250: y = 38.1; x += 100
        o.append('(sheet_instances (path "/" (page "1")))')
        o.append(")")
        return "\n".join(o) + "\n"

class Sheet:
    def __init__(self, proj, fname, title, paper, rev, date, notes):
        self.p, self.fname, self.title, self.paper, self.rev, self.date = proj, fname, title, paper, rev, date
        self.sheet_uuid = uid("sheet:" + fname)
        self.items, self.used, self.refs = [], {}, set()
        self.notes = notes
        self.pn = 0

    def _use(self, sym):
        self.used[sym.name] = sym; self.p.syms[sym.name] = sym

    def text(self, s, x, y, size=1.27):
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {x:g} {y:g} 0) (effects (font (size {size:g} {size:g})) (justify left top)) (uuid {q(uid("t"))}))')

    def _label(self, net, x, y, dirv, shape="bidirectional"):
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[dirv]
        just = "left" if ang in (0, 90) else "right"
        self.items.append(f'(global_label {q(net)} (shape {shape}) (at {x:g} {y:g} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid("gl"))}) '
                          f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) {FH}))')

    def _wire(self, x0, y0, x1, y1):
        self.items.append(f'(wire (pts (xy {x0:g} {y0:g}) (xy {x1:g} {y1:g})) (stroke (width 0) (type default)) (uuid {q(uid("w"))}))')

    def _power(self, net, x, y):
        sym = self.p.syms[POWER[net]]; self._use(sym)
        self.p.pwr_count += 1
        ref = f"#PWR{self.p.pwr_count:03d}"
        self.items.append(f'(symbol (lib_id {q(sym.name)}) (at {x:g} {y:g} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board yes) (dnp no) (uuid {q(uid("pw"))}) '
                          f'(property "Reference" {q(ref)} (at {x:g} {y+4:g} 0) {FH}) (property "Value" {q(net)} (at {x:g} {y-4:g} 0) {F}) '
                          f'(property "Footprint" "" (at 0 0 0) {FH}) (property "Datasheet" "" (at 0 0 0) {FH}) (pin "1" (uuid {q(uid("pwp"))})) '
                          f'(instances (project {q(self.p.name)} (path {q("/" + self.p.root_uuid + "/" + self.sheet_uuid)} (reference {q(ref)}) (unit 1)))))')

    def part(self, sym, ref, value, x, y, nets, rot=0, fp=None, props=None):
        assert ref not in self.refs, f"duplicate ref {ref}"
        self.refs.add(ref)
        self._use(sym)
        fp = sym.fp if fp is None else fp
        x, y = round(x / 1.27) * 1.27, round(y / 1.27) * 1.27
        for (num, name, et, px, py, pa, ln) in sym.pins:
            net = nets.get(num)
            if net is None or net == "":
                continue            # no-connect: leave unlabelled
            rx, ry = rot_pt(px, py, rot)
            sx, sy = x + rx, y - ry
            ox, oy = rot_pt(*(-math.cos(math.radians(pa)), -math.sin(math.radians(pa))), rot)
            d = (round(ox), -round(oy))
            L = 5.08
            ex, ey = sx + d[0] * L, sy + d[1] * L
            if net in POWER:
                self._wire(sx, sy, ex, ey); self._power(net, ex, ey)
            else:
                self._wire(sx, sy, ex, ey); self._label(net, ex, ey, d)
            self.p.netlist[net].append((self.fname.replace(".kicad_sch", ""), ref, num))
        # text placement
        rhw, rhh = (sym.hw, sym.hh) if rot in (0, 180) else (sym.hh, sym.hw)
        if rhh > rhw * 1.2:
            rp = (x + rhw + 1.0, y - 1.27, "left"); vp = (x + rhw + 1.0, y + 1.27, "left")
        else:
            rp = (x, y - rhh - 1.5, "center"); vp = (x, y + rhh + 1.5, "center")
        j = lambda s: "" if s == "center" else f" (justify {s})"
        self.items.append(
            f'(symbol (lib_id {q(sym.name)}) (at {x:g} {y:g} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"yes" if sym.in_bom else "no"}) (on_board yes) (dnp no) (uuid {q(uid("sym"))}) '
            f'(property "Reference" {q(ref)} (at {rp[0]:g} {rp[1]:g} 0) (effects (font (size 1.27 1.27)){j(rp[2])})) '
            f'(property "Value" {q(value)} (at {vp[0]:g} {vp[1]:g} 0) (effects (font (size 1.27 1.27)){j(vp[2])})) '
            f'(property "Footprint" {q(fp)} (at 0 0 0) {FH}) (property "Datasheet" "~" (at 0 0 0) {FH}) '
            + "".join(f'(property {q(k)} {q(v)} (at 0 0 0) {FH}) ' for k, v in (props or {}).items())
            + " ".join(f'(pin {q(pp[0])} (uuid {q(uid("pin"))}))' for pp in sym.pins)
            + f' (instances (project {q(self.p.name)} (path {q("/" + self.p.root_uuid + "/" + self.sheet_uuid)} (reference {q(ref)}) (unit 1)))))')
        self.p.parts.append((self.fname.replace(".kicad_sch", ""), ref, value, fp, sym.name))

    def emit(self):
        o = [f'(kicad_sch (version 20231120) (generator "alyn_gen") (generator_version "8.0") (uuid {q(uid("file:" + self.fname))}) (paper {q(self.paper)})',
             f'(title_block (title {q(self.title)}) (date {q(self.date)}) (rev {q(self.rev)}) (company "ALYN pool game")'
             + "".join(f" (comment {i+1} {q(n)})" for i, n in enumerate(self.notes[:9])) + ")",
             "(lib_symbols " + " ".join(s.lib_sexp() for s in self.used.values()) + ")"]
        o += self.items
        o.append('(sheet_instances (path "/" (page "1")))')
        o.append(")")
        return "\n".join(o) + "\n"
