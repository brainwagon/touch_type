#!/usr/bin/env python3
"""Generate a standard 101-key PC keyboard with forma.

Single source of truth for the layout: writes
  - keyboard.forma          (forma program, mm, Z-up)
  - web/keyboard_layout.json (consumed by the Three.js typing animation)
and exports web/keyboard.glb + a preview render via the `forma` CLI.

Layout: classic 101-key ANSI (IBM Model M style: no Win/Menu keys),
main block (15u) + nav cluster (3u) + numpad (4u), 19.05mm pitch.
Coordinates in the JSON are forma coords: x right, y towards the back
of the keyboard, both centred on the key field, units mm.
In Three.js (Y-up, GLB loaded):  world = (x, z_form_height, -y).
"""
import json, math, os, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 19.05                      # key pitch, mm
NAV_X = 15.5                   # u: main 15u + 0.5u gap
NUM_X = 19.0                   # u: + nav 3u + 0.5u gap
TOTAL_W_U = 23.0
FRONT_MARGIN, BACK_MARGIN = 14.0, 18.0
KEY_H = 11.0                   # keycap height above case plate, mm
CASE_TOP = 13.5                # keys sit with base sunk slightly into case
CASE_H = 15.0
KEY_TOP_Z = CASE_TOP + KEY_H   # forma z of keycap top surface

# finger ids: L0=pinky..L3=index, thumb L4 ; R0=index..R3=pinky, thumb R4
FINGERS = {}
def finger(keys, f):
    for k in keys: FINGERS[k] = f

finger(["Backquote","Digit1","KeyQ","KeyA","KeyZ","Tab","CapsLock","ShiftLeft",
        "ControlLeft","AltLeft"], "L0")
finger(["Digit2","KeyW","KeyS","KeyX"], "L1")
finger(["Digit3","KeyE","KeyD","KeyC"], "L2")
finger(["Digit4","Digit5","KeyR","KeyT","KeyF","KeyG","KeyV","KeyB"], "L3")
finger(["Space"], "L4")  # alternates with R4 in the animation
finger(["Digit6","Digit7","KeyY","KeyU","KeyH","KeyJ","KeyN","KeyM"], "R0")
finger(["Digit8","KeyI","KeyK","Comma"], "R1")
finger(["Digit9","KeyO","KeyL","Period"], "R2")
finger(["Digit0","Minus","Equal","KeyP","BracketLeft","BracketRight","Backslash",
        "Semicolon","Quote","Slash","ShiftRight","ControlRight","AltRight",
        "Enter","Backspace"], "R3")
HOME = {"KeyA":"L0","KeyS":"L1","KeyD":"L2","KeyF":"L3",
        "KeyJ":"R0","KeyK":"R1","KeyL":"R2","Semicolon":"R3"}

keys = []  # dicts: id,label,sub,xu,yu (bottom-left, in u, from keys-field origin),wu,hu,cls
def add(id, label, xu, yu, wu=1.0, hu=1.0, cls="alpha", sub=""):
    keys.append(dict(id=id, label=label, sub=sub, xu=float(xu), yu=float(yu),
                     wu=float(wu), hu=float(hu), cls=cls))

FY = 5.55   # function row (u from front)
# --- function row -------------------------------------------------------
add("Escape","Esc",0,FY,cls="esc")
for i,x in enumerate([2,3,4,5, 6.5,7.5,8.5,9.5, 11,12,13,14]):
    add(f"F{i+1}",f"F{i+1}",x,FY,cls="mod")
for i,name in enumerate(["Print\nScreen","Scroll\nLock","Pause"]):
    add(["PrintScreen","ScrollLock","Pause"][i],name,NAV_X+i,FY,cls="mod")
# --- number row ---------------------------------------------------------
for i,(id,lab,sub) in enumerate([
    ("Backquote","`","~"),("Digit1","1","!"),("Digit2","2","@"),("Digit3","3","#"),
    ("Digit4","4","$"),("Digit5","5","%"),("Digit6","6","^"),("Digit7","7","&"),
    ("Digit8","8","*"),("Digit9","9","("),("Digit0","0",")"),("Minus","-","_"),
    ("Equal","=","+")]):
    add(id,lab,i,4,sub=sub)
add("Backspace","Backspace",13,4,wu=2,cls="mod")
for i,id in enumerate(["Insert","Home","PageUp"]): add(id,id.replace("Page","Pg"),NAV_X+i,4,cls="mod")
for i,(id,lab) in enumerate([("NumLock","Num Lock"),("NumpadDivide","/"),("NumpadMultiply","*"),("NumpadSubtract","-")]):
    add(id,lab,NUM_X+i,4,cls="mod")
# --- QWERTY row ---------------------------------------------------------
add("Tab","Tab",0,3,wu=1.5,cls="mod")
for i,c in enumerate("QWERTYUIOP"): add("Key"+c,c,1.5+i,3)
add("BracketLeft","[",11.5,3,sub="{"); add("BracketRight","]",12.5,3,sub="}")
add("Backslash","\\",13.5,3,wu=1.5,sub="|")
for i,id in enumerate(["Delete","End","PageDown"]): add(id,id.replace("Page","Pg"),NAV_X+i,3,cls="mod")
for i,d in enumerate("789"): add("Numpad"+d,d,NUM_X+i,3)
add("NumpadAdd","+",NUM_X+3,2,hu=2,cls="mod")
# --- home row -----------------------------------------------------------
add("CapsLock","Caps Lock",0,2,wu=1.75,cls="mod")
for i,c in enumerate("ASDFGHJKL"): add("Key"+c,c,1.75+i,2)
add("Semicolon",";",10.75,2,sub=":"); add("Quote","'",11.75,2,sub='"')
add("Enter","Enter",12.75,2,wu=2.25,cls="enter")
for i,d in enumerate("456"): add("Numpad"+d,d,NUM_X+i,2)
# --- Z row --------------------------------------------------------------
add("ShiftLeft","Shift",0,1,wu=2.25,cls="mod")
for i,c in enumerate("ZXCVBNM"): add("Key"+c,c,2.25+i,1)
add("Comma",",",9.25,1,sub="<"); add("Period",".",10.25,1,sub=">"); add("Slash","/",11.25,1,sub="?")
add("ShiftRight","Shift",12.25,1,wu=2.75,cls="mod")
add("ArrowUp","↑",NAV_X+1,1,cls="mod")
for i,d in enumerate("123"): add("Numpad"+d,d,NUM_X+i,1)
add("NumpadEnter","Enter",NUM_X+3,0,hu=2,cls="mod")
# --- bottom row (101-key: 2u Ctrl/Alt either side of a 7u spacebar) -----
add("ControlLeft","Ctrl",0,0,wu=2,cls="mod"); add("AltLeft","Alt",2,0,wu=2,cls="mod")
add("Space","",4,0,wu=7,cls="space")
add("AltRight","Alt",11,0,wu=2,cls="mod"); add("ControlRight","Ctrl",13,0,wu=2,cls="mod")
add("ArrowLeft","←",NAV_X+0,0,cls="mod"); add("ArrowDown","↓",NAV_X+1,0,cls="mod"); add("ArrowRight","→",NAV_X+2,0,cls="mod")
add("Numpad0","0",NUM_X+0,0,wu=2); add("NumpadDecimal",".",NUM_X+2,0)

assert len(keys) == 101, f"layout has {len(keys)} keys, expected 101"
ids = [k["id"] for k in keys]; assert len(set(ids)) == 101, "duplicate key ids"

# ---- geometry / coordinate transforms ----------------------------------
keys_w_mm, keys_d_mm = TOTAL_W_U*U, (FY+1.0)*U
case_w = keys_w_mm + 24.0
case_d = keys_d_mm + FRONT_MARGIN + BACK_MARGIN
for k in keys:
    k["cx"] = (k["xu"] + k["wu"]/2)*U - keys_w_mm/2          # forma x, centred
    k["cy"] = (k["yu"] + k["hu"]/2)*U - keys_d_mm/2 + (FRONT_MARGIN-BACK_MARGIN)/2
    k["w_mm"] = k["wu"]*U - 1.0; k["d_mm"] = k["hu"]*U - 1.0
    k["finger"] = FINGERS.get(k["id"], "R0" if k["cx"] > 0 else "L3")
    k["home"] = k["id"] in HOME

# ---- forma program ------------------------------------------------------
MAT = {  # cls -> (name, rgb, opts)
 "alpha":("(0.83,0.83,0.80)",{}), "mod":("(0.33,0.35,0.40)",{}),
 "space":("(0.28,0.29,0.33)",{}), "esc":("(0.60,0.15,0.11)",{}),
 "enter":("(0.15,0.30,0.54)",{}),
}
lines = ['units("mm")  # standard 101-key PC keyboard, generated by scripts/generate_keyboard.py']
protos = {}
for k in keys:
    key = (round(k["wu"],2), round(k["hu"],2), k["cls"])
    if key not in protos:
        pname = f"_cap_{len(protos)}"
        protos[key] = pname
        rgb,_ = MAT[k["cls"]]
        lines.append(
          f'{pname} = box({k["w_mm"]:.2f},{k["d_mm"]:.2f},{KEY_H},z0=0) '
          f'| bevel(all,1.6,segs=2) | mat("Cap_{k["cls"]}",{rgb},roughness=0.55)')
by_proto = {}
for k in keys: by_proto.setdefault(protos[(round(k["wu"],2),round(k["hu"],2),k["cls"])], []).append(k)
for pname, ks in by_proto.items():
    ats = ",".join(f"[{k['cx']:.2f},{k['cy']:.2f},{CASE_TOP}]" for k in ks)
    for k in ks:  # one inst() call per key -> node named "<Id>_0"
        lines.append(f'inst({pname}, at=[[{k["cx"]:.2f},{k["cy"]:.2f},{CASE_TOP}]], '
                     f'group="keys", name="{k["id"]}")')
lines.append(f'case = box({case_w:.1f},{case_d:.1f},{CASE_H},z0=0) | bevel(all,3,segs=2) '
             f'| mat("Case",(0.11,0.11,0.13),roughness=0.45,metallic=0.25)')
lines.append(f'_plate = box({case_w-14:.1f},{case_d-14:.1f},3,z0={CASE_H-2}) | bevel(all,1.5) '
             f'| mat("Plate",(0.18,0.18,0.21),roughness=0.5,metallic=0.4)')
lines.append(f'plate = _plate | move(0,0,0)')
# status LEDs above numpad + a short cable stub out of the back
lx = (NUM_X+3.2)*U - keys_w_mm/2
for i in range(3):
    lines.append(f'led{i} = cyl(1.7,1.2,z0={CASE_H}) | move({lx+i*7:.1f},{case_d/2-7:.1f},0) '
                 f'| mat("LED",(0.1,0.8,0.25),emissive=(0.1,0.7,0.2))')
lines.append(f'cable = tube([(0,{case_d/2-2:.1f},8),(0,{case_d/2+28:.1f},5),'
             f'(30,{case_d/2+52:.1f},3.5),(85,{case_d/2+60:.1f},3.5)],r=3.2) '
             f'| mat("Cable",(0.08,0.08,0.09),roughness=0.7)')
forma_src = "\n".join(lines) + "\n"

os.makedirs(os.path.join(ROOT,"web"), exist_ok=True)
with open(os.path.join(ROOT,"keyboard.forma"),"w") as f: f.write(forma_src)
layout = dict(meta=dict(unit_u_mm=U, keys_w_mm=keys_w_mm, keys_d_mm=keys_d_mm,
                        case_w_mm=case_w, case_d_mm=case_d, case_h_mm=CASE_H,
                        key_top_z_mm=KEY_TOP_Z, key_count=len(keys)),
              keys=[{kk: keys[i][kk] for kk in
                    ("id","label","sub","cx","cy","w_mm","d_mm","wu","hu","cls","finger","home")}
                   for i in range(len(keys))])
with open(os.path.join(ROOT,"web","keyboard_layout.json"),"w") as f:
    json.dump(layout,f,indent=1)

glb = os.path.join(ROOT,"web","keyboard.glb")
png = os.path.join(ROOT,"work","keyboard_preview.png")
os.makedirs(os.path.join(ROOT,"work"), exist_ok=True)
r = subprocess.run(["forma","eval","--scene","--out",glb,"--render",png,
                    "--view","iso","--size","900",os.path.join(ROOT,"keyboard.forma")],
                   capture_output=True, text=True)
print(r.stdout[-2500:] if r.stdout else "", r.stderr[-1000:] if r.stderr else "")
if r.returncode != 0: sys.exit(f"forma failed ({r.returncode})")

# verify: 101 individually-named key nodes in the GLB
d = open(glb,"rb").read(); ln = struct.unpack("<I", d[12:16])[0]
j = json.loads(d[20:20+ln])
names = [n.get("name","") for n in j["nodes"]]
keynodes = [n for n in names if n in ids or any(n.startswith(i+"_") for i in ids)]
print(f"GLB nodes={len(names)} key nodes={len(keynodes)}/101")
assert len(keynodes) == 101, "GLB does not contain 101 keycap nodes"
print(f"OK  keys=101  case={case_w:.0f}x{case_d:.0f}mm  -> web/keyboard.glb, web/keyboard_layout.json, keyboard.forma")
