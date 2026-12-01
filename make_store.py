#!/usr/bin/env python3
"""Genere un metre Gazebo (SDF) : SmartCart DZ - magasin algerien.
Usage: python3 make_store.py [harmonic|fortress]   ->  algerian_store.sdf + products.csv
Lancer: gz sim algerian_store.sdf   (fortress: ign gazebo algerian_store.sdf)
"""
import sys, re

GZ = sys.argv[1] if len(sys.argv) > 1 else "harmonic"

# nom, prix (DA, exemples a ajuster), forme, dimensions (m), couleur RGB
PRODUCTS = [
    ("Lait Candia 1L",        120, "box", (0.07, 0.07, 0.22), (0.95, 0.95, 1.00)),
    ("Yaourt Soummam",         60, "cyl", (0.04, 0.08),       (0.95, 0.30, 0.35)),
    ("Hamoud Boualem Selecto", 100, "cyl", (0.04, 0.26),       (0.85, 0.10, 0.10)),
    ("Eau Ifri 1.5L",          40, "cyl", (0.045, 0.30),      (0.30, 0.60, 0.95)),
    ("Eau Safia 1.5L",         40, "cyl", (0.045, 0.30),      (0.20, 0.80, 0.85)),
    ("Jus Rouiba",             90, "box", (0.07, 0.07, 0.22), (1.00, 0.60, 0.10)),
    ("Huile Elio 1L",         250, "cyl", (0.045, 0.26),      (0.95, 0.85, 0.15)),
    ("Sucre Cevital 1kg",     130, "box", (0.10, 0.07, 0.15), (0.97, 0.97, 0.97)),
    ("Couscous 1kg",          110, "box", (0.12, 0.07, 0.22), (0.90, 0.70, 0.25)),
    ("Pain",                   80, "box", (0.30, 0.10, 0.10), (0.65, 0.42, 0.20)),
    ("Pates Spaghetti",        90, "box", (0.10, 0.05, 0.25), (0.90, 0.20, 0.20)),
    ("Tomate concentree",      70, "cyl", (0.04, 0.07),       (0.80, 0.15, 0.10)),
]

def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")

def pose(x, y, z, yaw=0):
    return f"<pose>{x:.3f} {y:.3f} {z:.3f} 0 0 {yaw:.3f}</pose>"

def visual(shape, size, rgb, collide=True, name="v"):
    if shape == "box":
        g = f"<box><size>{size[0]} {size[1]} {size[2]}</size></box>"
    else:
        g = f"<cylinder><radius>{size[0]}</radius><length>{size[1]}</length></cylinder>"
    r, gg, b = rgb
    col = f"<collision name='c_{name}'><geometry>{g}</geometry></collision>" if collide else ""
    return (f"{col}<visual name='{name}'><geometry>{g}</geometry>"
            f"<material><ambient>{r} {gg} {b} 1</ambient><diffuse>{r} {gg} {b} 1</diffuse></material></visual>")

def static_model(name, p, body):
    return f"<model name='{name}'><static>true</static>{p}<link name='l'>{body}</link></model>\n"


import os, math
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)

def texture_for(name, price, rgb):
    """Utilise textures/<slug>.png (ou .jpg) si l'image existe (photo/logo reel),
    sinon genere une etiquette simple avec le nom du produit."""
    base = slug(name)
    for ext in ("png", "jpg", "jpeg"):
        if os.path.exists(os.path.join(TEX_DIR, f"{base}.{ext}")):
            return f"textures/{base}.{ext}"
    img = Image.new("RGB", (512, 512), tuple(int(c * 255) for c in rgb))
    d = ImageDraw.Draw(img)
    lum = 0.3 * rgb[0] + 0.6 * rgb[1] + 0.1 * rgb[2]
    fg = (20, 20, 20) if lum > 0.55 else (255, 255, 255)
    try:
        f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
        f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 70)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.rectangle([20, 20, 492, 492], outline=fg, width=8)
    words, lines, cur = name.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f1) < 440: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    y = 120
    for ln in lines:
        d.text((256, y), ln, fill=fg, font=f1, anchor="mm"); y += 70
    d.text((256, 420), f"{price} DA", fill=fg, font=f2, anchor="mm")
    img.save(os.path.join(TEX_DIR, f"{base}.png"))
    return f"textures/{base}.png"

def product_visual(size3, tex, pos=None, n=0):
    x, y, z = size3
    pz = f"<pose>{pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f} 0 0 0</pose>" if pos else ""
    return (f"<visual name='p{n}'>{pz}<geometry><box><size>{x} {y} {z}</size></box></geometry>"
            f"<material><diffuse>1 1 1 1</diffuse><pbr><metal><albedo_map>{tex}</albedo_map>"
            f"<metalness>0.0</metalness><roughness>0.8</roughness></metal></pbr></material></visual>")

def wrap_texture(name, price, rgb, body_r, body_h):
    """Texture pour envelopper un corps de bouteille (cylindre): l'image du produit
    (photo dans textures/ ou etiquette auto) est recadree et repetee 2 fois autour."""
    base = slug(name)
    src_path = texture_for(name, price, rgb)           # photo reelle si presente
    src = Image.open(os.path.join(os.path.dirname(TEX_DIR), src_path)).convert("RGB")
    mask = src.convert("L").point(lambda p: 255 if p < 235 else 0)
    bbox = mask.getbbox()
    if bbox:
        src = src.crop(bbox)
    H = 512
    W = max(256, int(H * (2 * math.pi * body_r) / body_h))
    tint = tuple(int(245 * 0.65 + c * 255 * 0.35) for c in rgb)
    canvas = Image.new("RGB", (W, H), tint)
    half = W // 2
    k = min(0.92 * half / src.width, 0.92 * H / src.height)
    img = src.resize((max(1, int(src.width * k)), max(1, int(src.height * k))))
    for i in range(2):
        canvas.paste(img, (i * half + (half - img.width) // 2, (H - img.height) // 2))
    p = os.path.join(TEX_DIR, f"wrap_{base}.png")
    canvas.save(p)
    return f"textures/wrap_{base}.png"

def cutout_texture(name, price, rgb, pad=6):
    """Recadre la photo du produit au plus pres de la bouteille. Retourne (chemin, largeur/hauteur)."""
    base = slug(name)
    src_path = texture_for(name, price, rgb)
    src = Image.open(os.path.join(os.path.dirname(TEX_DIR), src_path)).convert("RGB")
    mask = src.convert("L").point(lambda p: 255 if p < 235 else 0)
    bbox = mask.getbbox()
    if bbox:
        l, t, r, b = bbox
        src = src.crop((max(0, l - pad), max(0, t - pad), min(src.width, r + pad), min(src.height, b + pad)))
    p = os.path.join(TEX_DIR, f"cut_{base}.png")
    src.save(p)
    return f"textures/cut_{base}.png", src.width / src.height

def cyl_visual(r, h, pos, n, tex=None, rgb=(0.8, 0.8, 0.8)):
    geo = f"<geometry><cylinder><radius>{r:.4f}</radius><length>{h:.4f}</length></cylinder></geometry>"
    ps = f"<pose>{pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f} 0 0 0</pose>"
    if tex:
        mat = (f"<material><diffuse>1 1 1 1</diffuse><pbr><metal><albedo_map>{tex}</albedo_map>"
               f"<metalness>0.0</metalness><roughness>0.6</roughness></metal></pbr></material>")
    else:
        mat = f"<material><ambient>{rgb[0]} {rgb[1]} {rgb[2]} 1</ambient><diffuse>{rgb[0]} {rgb[1]} {rgb[2]} 1</diffuse></material>"
    return f"<visual name='c{n}'>{ps}{geo}{mat}</visual>"

out = []
# ---------- sol + murs ----------
W, D, H = 20.0, 12.0, 3.0
out.append(static_model("sol", pose(0, 0, -0.025),
    visual("box", (W, D, 0.05), (0.80, 0.80, 0.78), name="floor")))
t = 0.2
out.append(static_model("mur_nord", pose(0, D/2, H/2), visual("box", (W, t, H), (0.92, 0.92, 0.9), name="w")))
out.append(static_model("mur_est", pose(W/2, 0, H/2), visual("box", (t, D, H), (0.92, 0.92, 0.9), name="w")))
out.append(static_model("mur_ouest", pose(-W/2, 0, H/2), visual("box", (t, D, H), (0.92, 0.92, 0.9), name="w")))
# mur sud avec entree (ouverture de 3 m entre x=-9.5 et x=-6.5)
out.append(static_model("mur_sud_a", pose((-6.5 + W/2)/2, -D/2, H/2),
    visual("box", (W/2 + 6.5, t, H), (0.92, 0.92, 0.9), name="w")))
out.append(static_model("mur_sud_b", pose((-W/2 - 0.0 + -9.5)/2 , -D/2, H/2),
    visual("box", (0.5, t, H), (0.92, 0.92, 0.9), name="w")))
out.append(static_model("enseigne_SmartCartDZ", pose(-8, -D/2 + 0.2, 2.6),
    visual("box", (3.0, 0.05, 0.4), (0.05, 0.25, 0.55), collide=False, name="sign")))

# ---------- rayons + produits ----------
SHELF_LEN, SHELF_DEPTH = 10.0, 0.5
levels_z = [0.20, 0.75, 1.30]
shelf_y = [-4.0, -1.5, 1.0, 3.5]
csv = ["id,nom,prix_DA,rayon,niveau"]
pid = 0
row = 0
for si, sy in enumerate(shelf_y):
    # structure du rayon
    body = visual("box", (SHELF_LEN, 0.04, 1.7), (0.55, 0.55, 0.60), name="back")
    out.append(static_model(f"rayon_{si+1}_dos", pose(0, sy - SHELF_DEPTH/2, 0.85), body))
    for ux in (-SHELF_LEN/2, 0, SHELF_LEN/2):
        out.append(static_model(f"rayon_{si+1}_montant_{int(ux)}", pose(ux, sy, 0.85),
            visual("box", (0.05, SHELF_DEPTH, 1.7), (0.45, 0.45, 0.5), name="up")))
    for li, lz in enumerate(levels_z):
        out.append(static_model(f"rayon_{si+1}_niveau_{li+1}", pose(0, sy, lz - 0.02),
            visual("box", (SHELF_LEN - 0.1, SHELF_DEPTH, 0.04), (0.65, 0.65, 0.7), name="b")))
        # produits de ce niveau
        name, price, shape, size, rgb = PRODUCTS[row % len(PRODUCTS)]
        row += 1
        if shape == "cyl":
            r, hh = size
            tex, aspect = cutout_texture(name, price, rgb)
            wd = min(max(hh * aspect, 0.05), 0.14)      # largeur selon la photo
            size3 = (wd, 0.02, hh)                       # carte fine, face vers l'allee (+y)
            step = wd + 0.03
            x = -SHELF_LEN/2 + 0.4
            vis, n = [], 0
            while x < SHELF_LEN/2 - 0.4:
                n += 1; pid += 1
                vis.append(product_visual(size3, tex, (x, sy, lz + hh/2), n))
                x += step
        else:
            size3 = size
            tex = texture_for(name, price, rgb)
            h, w = size3[2], size3[0]
            step = w + 0.03
            x = -SHELF_LEN/2 + 0.4
            vis, n = [], 0
            while x < SHELF_LEN/2 - 0.4:
                n += 1; pid += 1
                vis.append(product_visual(size3, tex, (x, sy, lz + h/2), n))
                x += step
        out.append(static_model(f"rangee_{si+1}_{li+1}_{slug(name)}", pose(0, 0, 0), "".join(vis)))
        csv.append(f"{si+1}{li+1},{name},{price},{si+1},{li+1}")

# ---------- caisse ----------
out.append(static_model("caisse_comptoir", pose(7.5, -4.5, 0.5),
    visual("box", (2.0, 0.8, 1.0), (0.45, 0.30, 0.18), name="counter")))
out.append(static_model("caisse_ecran", pose(7.5, -4.5, 1.2),
    visual("box", (0.5, 0.05, 0.35), (0.05, 0.25, 0.55), name="screen")))
out.append(static_model("zone_arrivee_caisse", pose(7.5, -3.0, 0.005),
    visual("box", (1.5, 1.2, 0.01), (0.1, 0.7, 0.2), collide=False, name="goal")))
# ---------- obstacle (client / panier abandonne) ----------
out.append(static_model("obstacle_panier", pose(2.0, -2.75, 0.2),
    visual("box", (0.45, 0.35, 0.4), (0.8, 0.1, 0.1), name="o")))
out.append(static_model("obstacle_test", pose(-5.75, -5.0, 0.25),
    visual("box", (0.5, 0.5, 0.5), (1.0, 0.45, 0.0), name="o")))
out.append(static_model("obstacle_client", pose(-3.0, 0.0, 0.85),
    visual("cyl", (0.25, 1.7), (0.2, 0.2, 0.7), name="o")))

# ---------- plugins ----------
if GZ == "fortress":
    pre, ns, pf = "ignition-gazebo", "ignition::gazebo::systems", "ign"
else:
    pre, ns, pf = "gz-sim", "gz::sim::systems", "gz"
plugins = f"""
<plugin filename='{pre}-physics-system' name='{ns}::Physics'/>
<plugin filename='{pre}-user-commands-system' name='{ns}::UserCommands'/>
<plugin filename='{pre}-scene-broadcaster-system' name='{ns}::SceneBroadcaster'/>
<plugin filename='{pre}-sensors-system' name='{ns}::Sensors'><render_engine>ogre</render_engine></plugin>
"""

# ---------- ROBOT SmartCart (differentiel) ----------
def wheel(name, y):
    return f"""
<link name="{name}"><pose relative_to="chassis">0 {y} 0 -1.5707 0 0</pose>
<inertial><mass>1.0</mass><inertia><ixx>0.0054</ixx><iyy>0.0054</iyy><izz>0.005</izz></inertia></inertial>
<collision name="c"><geometry><cylinder><radius>0.1</radius><length>0.05</length></cylinder></geometry>
<surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface></collision>
<visual name="v"><geometry><cylinder><radius>0.1</radius><length>0.05</length></cylinder></geometry>
<material><ambient>0.05 0.05 0.05 1</ambient><diffuse>0.05 0.05 0.05 1</diffuse></material></visual></link>
<joint name="{name}_joint" type="revolute"><parent>chassis</parent><child>{name}</child>
<axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit></axis></joint>"""

def caster(name, x):
    return f"""<link name="{name}"><pose relative_to="chassis">{x} 0 -0.05 0 0 0</pose>
<inertial><mass>0.3</mass><inertia><ixx>0.0001</ixx><iyy>0.0001</iyy><izz>0.0001</izz></inertia></inertial>
<collision name="c"><geometry><sphere><radius>0.05</radius></sphere></geometry>
<surface><friction><ode><mu>0</mu><mu2>0</mu2></ode></friction></surface></collision>
<visual name="v"><geometry><sphere><radius>0.05</radius></sphere></geometry>
<material><ambient>0.3 0.3 0.3 1</ambient><diffuse>0.3 0.3 0.3 1</diffuse></material></visual></link>
<joint name="{name}_joint" type="ball"><parent>chassis</parent><child>{name}</child></joint>"""

robot = f"""
<model name="smartcart">
<pose>-8 -5 0.1 0 0 0</pose>
<link name="chassis"><pose>0 0 0.1 0 0 0</pose>
<inertial><mass>8.0</mass><inertia><ixx>0.2</ixx><iyy>0.4</iyy><izz>0.5</izz></inertia></inertial>
<collision name="c"><geometry><box><size>0.7 0.4 0.12</size></box></geometry></collision>
<visual name="base"><geometry><box><size>0.7 0.4 0.12</size></box></geometry>
<material><ambient>0.1 0.1 0.15 1</ambient><diffuse>0.1 0.1 0.15 1</diffuse></material></visual>
<visual name="panier"><pose>0 0 0.2 0 0 0</pose><geometry><box><size>0.6 0.38 0.25</size></box></geometry>
<material><ambient>0.1 0.3 0.8 1</ambient><diffuse>0.1 0.3 0.8 1</diffuse></material></visual>
<visual name="mat"><pose>-0.3 0 0.5 0 0 0</pose><geometry><box><size>0.04 0.04 0.5</size></box></geometry>
<material><ambient>0.1 0.1 0.1 1</ambient><diffuse>0.1 0.1 0.1 1</diffuse></material></visual>
<visual name="ecran"><pose>-0.3 0 0.72 0 0.2 0</pose><geometry><box><size>0.03 0.28 0.2</size></box></geometry>
<material><ambient>0.0 0.5 0.4 1</ambient><diffuse>0.0 0.5 0.4 1</diffuse></material></visual>

</link>
{wheel("roue_gauche", 0.245)}
{wheel("roue_droite", -0.245)}
{caster("roulette_av", 0.28)}
{caster("roulette_ar", -0.28)}
<plugin filename="{pre}-diff-drive-system" name="{ns}::DiffDrive">
<left_joint>roue_gauche_joint</left_joint><right_joint>roue_droite_joint</right_joint>
<wheel_separation>0.49</wheel_separation><wheel_radius>0.1</wheel_radius>
<max_linear_acceleration>1.0</max_linear_acceleration>
<topic>cmd_vel</topic><odom_topic>odom</odom_topic>
<frame_id>odom</frame_id><child_frame_id>chassis</child_frame_id>
<odom_publisher_frequency>30</odom_publisher_frequency>
</plugin>
</model>
"""
out.append(robot)

sdf = f"""<?xml version="1.0" ?>
<sdf version="1.8">
<world name="smartcart_dz_store">
<physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>1.0</real_time_factor></physics>
{plugins}
<light type="directional" name="sun"><cast_shadows>false</cast_shadows><pose>0 0 8 0 0 0</pose>
<diffuse>0.9 0.9 0.9 1</diffuse><specular>0.2 0.2 0.2 1</specular><direction>-0.3 0.2 -1</direction></light>
<light type="point" name="lampe_centre"><pose>0 0 2.8 0 0 0</pose><diffuse>1 1 1 1</diffuse>
<attenuation><range>25</range><constant>0.6</constant><linear>0.02</linear><quadratic>0.001</quadratic></attenuation></light>
{''.join(out)}
</world>
</sdf>
"""
open("algerian_store.sdf", "w").write(sdf)
open("products.csv", "w").write("\n".join(csv) + "\n")
print(f"OK: algerian_store.sdf ({pid} produits), products.csv  -> {pf} sim --render-engine ogre algerian_store.sdf")


# ---- export des obstacles (capteur de distance virtuel) ----
import json, xml.etree.ElementTree as ET
_boxes = []
for _m in ET.parse("algerian_store.sdf").getroot().iter("model"):
    _n = _m.get("name", "")
    if not _n.startswith(("mur_", "obstacle_", "caisse_comptoir", "rayon_")):
        continue
    _p = _m.find("pose").text.split()
    _bx = _m.find(".//box/size")
    if _bx is not None:
        _sx, _sy = [float(v) for v in _bx.text.split()[:2]]
    else:
        _sx = _sy = 2 * float(_m.find(".//cylinder/radius").text)
    _boxes.append([float(_p[0]), float(_p[1]), _sx, _sy])
json.dump(_boxes, open("obstacles.json", "w"))
print(f"obstacles.json: {len(_boxes)} obstacles")
