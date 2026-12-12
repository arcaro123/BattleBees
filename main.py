"""
THE BATTLEBEES - Joc estil "Battle Cats" amb abelles (Pygame): 24 nivells fins a la Vespa Reina.

TOT en un sol fitxer: els sprites (pixel art amb llum i ombres) i el so/música es generen per codi
la primera vegada i es guarden en memòria cau (carpeta ~/.bee_battle) per arrencar de pressa.

Instal·lació:   pip install pygame pillow   (Pillow només cal per generar els sprites)
Execució:       python main.py
Exportar PNG:   python main.py --export        (guarda tots els sprites a ./sprites/)
Equilibrar:     python main.py --simulate      (sense gràfics: % de victòries i temps per nivell)
                  opcions: --runs N  --stage S  --lv L  --legends

Menú: Comença, Millora, Equipa, Missions, Boles d'ambre, Bestiari, Estadístiques i Opcions.
La partida es desa sola a ~/.bee_battle/savegame.json (amb còpia de seguretat).

A la batalla:
  1-5 (o clic als botons) -> generar abelles de l'equip
  W (o clic)              -> millorar el rusc (més diners)
  ESPAI (o clic)          -> trompa de pol·len (quan estigui carregat)
  Q / E                   -> habilitats: Eixam (abelles gratis) / Cura
  TAB                     -> velocitat x1 / x2 (x4 en supervivència)
  ESC o P                 -> pausa (Continua / Abandona)
  F11                     -> pantalla completa
"""
import array
import colorsys
import hashlib
import math
import os
import pickle
import random
import sys
import zlib

import pygame
import asyncio
import traceback
import importlib

WEB = sys.platform == "emscripten"
Image = ImageDraw = None
HAS_PIL = False
if not WEB:                            # al navegador no es fa servir Pillow: els sprites arriben ja generats
    try:                               # (importació dinàmica perquè pygbag no intenti baixar Pillow)
        Image = importlib.import_module("PIL.Image")        # pip install pillow (per generar els sprites)
        ImageDraw = importlib.import_module("PIL.ImageDraw")
        HAS_PIL = True
    except ImportError:
        Image = ImageDraw = None



def data_dir():
    """Carpeta d'usuari per al desat i les memòries cau (si no es pot, la de l'script)."""
    d = os.path.join(os.path.expanduser("~"), ".bee_battle")
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except OSError:
        return os.path.dirname(os.path.abspath(__file__))


# =====================================================================
#  MOTOR DE PIXEL ART (generat per codi)
# =====================================================================
# >>> ART_START
F = 0.5       # resolució: cada píxel del sprite = PIX x PIX píxels a pantalla
PIX = 2
DITH = 0.55       # intensitat del tramat (menys = ombres més suaus)
RAMP_N = 5        # nombre de tons per rampa
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
LIGHT = (-0.52, -0.68, 0.52)          # la llum ve de dalt a l'esquerra
_ln = math.sqrt(sum(v * v for v in LIGHT))
LIGHT = tuple(v / _ln for v in LIGHT)

# ---- animació: cicle de NF fotogrames + 2 poses d'atac (preparar / colpejar)
NF = 6


def _fi(frame):
    return frame if frame < NF else 0


def cyc(frame):
    return 2 * math.pi * _fi(frame) / NF


def wv(frame, amp=1.0, shift=0.0):
    return amp * math.sin(cyc(frame) + shift)


def wt(frame):
    """1 = ales amunt ... 0 = ales avall."""
    if frame == NF:
        return 1.0
    if frame == NF + 1:
        return 0.3
    return 0.5 + 0.5 * math.cos(cyc(frame))


def lerp_pts(a, b, t):
    return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]


def h2(x, y, s=0):
    n = (int(x) * 374761393 + int(y) * 668265263 + s * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFF) / 65535.0


def vnoise(x, y, s=0):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi
    xf, yf = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = h2(xi, yi, s), h2(xi + 1, yi, s), h2(xi, yi + 1, s), h2(xi + 1, yi + 1, s)
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf


def fbm(x, y, s=0, octaves=3):
    tot, amp, fr, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        tot += vnoise(x * fr, y * fr, s + o * 17) * amp
        norm += amp
        amp *= 0.5
        fr *= 2.0
    return tot / norm


def _hmix(h, target, a):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * a) % 1.0


def make_ramp(base, n=None):
    n = RAMP_N if n is None else n
    """Rampa de to amb 'hue shifting': ombres fredes i foscos, llums càlides."""
    r, g, b = [v / 255 for v in base[:3]]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(n):
        t = i / (n - 1)
        if t < 0.5:
            k = (0.5 - t) / 0.5
            vv, hh, ss = v * (1 - 0.62 * k), _hmix(h, 0.70, 0.10 * k), max(min(1, s * (1 + 0.12 * k)), 0.07 * k)
        else:
            k = (t - 0.5) / 0.5
            vv, hh, ss = min(1, v * (1 + 0.26 * k) + 0.11 * k), _hmix(h, 0.12, 0.12 * k), s * (1 - 0.28 * k)
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


def OLC(ramp, k=0.5):
    return tuple(int(c * k) for c in ramp[0][:3]) + (255,)


def lite(c, f):
    return tuple(int(v + (255 - v) * f) for v in c[:3]) + (255,)


def dark(c, f):
    return tuple(int(v * (1 - f)) for v in c[:3]) + (255,)


def _ri(ramp, i):
    """Índex d'una rampa de 5 tons escalat a la longitud real."""
    return int(round(i * (len(ramp) - 1) / 4.0))


def pick(ramp, t, px, py, dith=None):
    dith = DITH if dith is None else dith
    n = len(ramp)
    f = t * (n - 1) + ((BAYER[py & 3][px & 3] + 0.5) / 16 - 0.5) * dith
    i = int(f + 0.5)
    return ramp[0 if i < 0 else (n - 1 if i >= n else i)]


def ell_pts(cx, cy, rx, ry, ang=0.0, n=44):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def rot(pts, px, py, a):
    ca, sa = math.cos(a), math.sin(a)
    return [(px + (x - px) * ca - (y - py) * sa, py + (x - px) * sa + (y - py) * ca) for x, y in pts]


class Canvas:
    """Llenç en 'unitats' (p.ex. 100x80). Cada unitat = F*scale píxels."""

    def __init__(self, w, h, scale=1.0, f=None):
        f = F if f is None else f
        self.k = scale * f
        self.w = max(1, round(w * self.k))
        self.h = max(1, round(h * self.k))
        self.im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def poly(self, pts, col):
        self.d.polygon(self.P(pts), fill=tuple(col))

    def line(self, pts, col, wpx=1):
        self.d.line(self.P(pts), fill=tuple(col), width=wpx)

    def put(self, x, y, col):
        px, py = int(x * self.k), int(y * self.k)
        if 0 <= px < self.w and 0 <= py < self.h:
            self.im.putpixel((px, py), tuple(col))

    def layer(self):
        return Image.new("RGBA", self.im.size, (0, 0, 0, 0))

    def comp(self, layer):
        self.im.alpha_composite(layer)

    def paint(self, pts, fn, ol=None):
        P = self.P(pts)
        if ol is not None:
            self.d.line(P + [P[0]], fill=tuple(ol), width=3, joint="curve")
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).polygon(P, fill=255)
        box = m.getbbox()
        if not box:
            return
        mp, pix, k = m.load(), self.im.load(), self.k
        for py in range(box[1], box[3]):
            for px in range(box[0], box[2]):
                if mp[px, py]:
                    col = fn((px + 0.5) / k, (py + 0.5) / k, px, py)
                    if col is not None:
                        pix[px, py] = col

    def result(self):
        return self.im


def sh_ell(cx, cy, rx, ry, ang, ramp, fur=0.0, gloss=False, seed=0, rim=0.3, amb=0.2, tone=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    hi = lite(ramp[-1], 0.7)

    def fn(x, y, px, py):
        dx, dy = x - cx, y - cy
        u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
        r2 = min(1.0, u * u + v * v)
        z = math.sqrt(1 - r2)
        nx, ny = u * ca - v * sa, u * sa + v * ca
        lam = nx * LIGHT[0] + ny * LIGHT[1] + z * LIGHT[2]
        t = amb + (1 - amb) * max(0.0, lam) - rim * r2 ** 4 + tone
        if fur:
            t += (h2(px, py, seed) - 0.5) * fur
        if gloss and lam > 0.9 and r2 < 0.8:
            return hi
        return pick(ramp, t, px, py)
    return fn


def ep(c, cx, cy, rx, ry, base, ang=0.0, fur=0.0, gloss=False, seed=0, ol=True, tone=0.0, rim=0.3):
    ramp = base if isinstance(base, list) else make_ramp(base)
    c.paint(ell_pts(cx, cy, rx, ry, ang), sh_ell(cx, cy, rx, ry, ang, ramp, fur, gloss, seed, rim, 0.2, tone),
            OLC(ramp) if ol else None)


def pp(c, pts, base, ol=True, fur=0.0, seed=0, top=True):
    """Polígon amb degradat vertical suau (banyes, banyes, cossos angulosos)."""
    ramp = base if isinstance(base, list) else make_ramp(base)
    ys = [p[1] for p in pts]
    y0, y1 = min(ys), max(ys)

    def fn(x, y, px, py):
        t = (y - y0) / max(1e-6, y1 - y0)
        t = 0.78 - 0.55 * t if top else 0.5
        if fur:
            t += (h2(px, py, seed) - 0.5) * fur
        return pick(ramp, t, px, py)
    c.paint(pts, fn, OLC(ramp) if ol else None)


def body_pts(x0, x1, cy, hw, peak=0.6, n_tail=1.6, n_head=2.4, steps=30):
    L = x1 - x0
    top = []
    for i in range(steps + 1):
        t = i / steps
        if t < peak:
            u, n = (peak - t) / peak, n_tail
        else:
            u, n = (t - peak) / (1 - peak), n_head
        top.append((x0 + L * t, cy - hw * max(0.0, 1 - u ** n) ** (1 / n)))
    return top + [(x, 2 * cy - y) for x, y in reversed(top)]


def sh_abd(x0, x1, cy, hw, peak, nt, nh, tilt, ramp, bands, fur, gloss, seed, grooves=0):
    ca, sa = math.cos(tilt), math.sin(tilt)
    L, xm = x1 - x0, (x0 + x1) / 2
    hi = lite(ramp[-1], 0.7)

    def prof(xx):
        t = (xx - x0) / L
        if t <= 0 or t >= 1:
            return 0.5
        if t < peak:
            u, n = (peak - t) / peak, nt
        else:
            u, n = (t - peak) / (1 - peak), nh
        return max(0.5, hw * max(0.0, 1 - u ** n) ** (1 / n))

    def fn(x, y, px, py):
        dx, dy = x - x1, y - cy
        xx, yy = x1 + dx * ca + dy * sa, cy - dx * sa + dy * ca
        v = max(-1.0, min(1.0, (yy - cy) / prof(xx)))
        z = math.sqrt(1 - v * v)
        nx = ((xx - xm) / (L / 2)) * 0.4
        lam = nx * LIGHT[0] + v * LIGHT[1] + z * LIGHT[2]
        t = 0.2 + 0.8 * max(0.0, lam) - 0.22 * abs(v) ** 5
        if grooves and ((xx - x0) % grooves) < 0.9 and abs(v) < 0.96:
            t -= 0.13
        if fur:
            t += (h2(px, py, seed) - 0.5) * fur
        r = ramp
        for bx, bw, br in bands:
            if abs(xx - bx) <= bw / 2:
                r = br
                break
        if gloss and lam > 0.9 and abs(v) < 0.7:
            return lite(r[-1], 0.7)
        return pick(r, t, px, py)
    return fn


def lens(px, py, a, L, Wd, steps=16):
    r = math.radians(a)
    dx, dy = math.cos(r), -math.sin(r)
    nx, ny = -dy, dx
    top, bot = [], []
    for i in range(steps + 1):
        t = i / steps
        w = Wd / 2 * (math.sin(math.pi * t ** 0.72)) ** 0.9
        cx, cy = px + dx * L * t, py + dy * L * t
        top.append((cx + nx * w, cy + ny * w))
        bot.append((cx - nx * w, cy - ny * w))
    return top + bot[::-1]


WING_ANGS = ((112, 74), (136, 50), (160, 28))


def wings(c, px, py, frame, L, Wd, fill, edge, angs=WING_ANGS, blur=0):
    layer = c.layer()
    ld = ImageDraw.Draw(layer)
    t_ = wt(frame)
    if blur:       # estela de moviment: dues posicions fantasma de l'ala
        for dt_ in (-0.32, 0.32):
            tt = max(0.0, min(1.0, t_ + dt_))
            for idx in range(2):
                a = angs[2][idx] + (angs[0][idx] - angs[2][idx]) * tt
                l_, w_ = (L, Wd) if idx == 0 else (L * 0.8, Wd * 0.85)
                ld.polygon(c.P(lens(px, py, a, l_, w_)), fill=(fill[0], fill[1], fill[2], 38))
    for idx in range(2):
        a = angs[2][idx] + (angs[0][idx] - angs[2][idx]) * t_
        l_, w_ = (L, Wd) if idx == 0 else (L * 0.8, Wd * 0.85)
        pts = lens(px, py, a, l_, w_)
        P = c.P(pts)
        ld.polygon(P, fill=tuple(fill))
        r = math.radians(a)
        vein = (edge[0], edge[1], edge[2], 130)
        ld.line(c.P([(px, py), (px + math.cos(r) * l_ * 0.9, py - math.sin(r) * l_ * 0.9)]), fill=vein, width=1)
        for fr_, sp_ in ((0.45, 0.28), (0.7, 0.22)):
            mx, my = px + math.cos(r) * l_ * fr_, py - math.sin(r) * l_ * fr_
            nx, ny = -math.sin(r), -math.cos(r)
            ld.line(c.P([(mx, my), (mx + nx * w_ * sp_, my + ny * w_ * sp_)]), fill=vein, width=1)
        ld.line(P + [P[0]], fill=tuple(edge), width=1)
        hx = px + math.cos(r) * l_ * 0.55 - math.sin(r) * w_ * 0.18
        hy = py - math.sin(r) * l_ * 0.55 - math.cos(r) * w_ * 0.18
        ld.point((int(hx * c.k), int(hy * c.k)), fill=(255, 255, 255, 185))
    c.comp(layer)


def eye(c, cx, cy, rx, ry, ang=0.0, tint=(235, 230, 215), base=(30, 25, 30)):
    ramp = make_ramp(base)
    ca, sa = math.cos(ang), math.sin(ang)

    def fn(x, y, px, py):
        dx, dy = x - cx, y - cy
        u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
        r2 = u * u + v * v
        if r2 > 1:
            return None
        return ramp[_ri(ramp, 1)] if ((px + py) & 1) == 0 and r2 < 0.85 else ramp[0]
    c.paint(ell_pts(cx, cy, rx, ry, ang), fn, None)
    c.put(cx - rx * 0.30, cy - ry * 0.42, tint + (255,) if len(tint) == 3 else tint)
    c.put(cx + rx * 0.15, cy + ry * 0.35, lite(ramp[_ri(ramp, 2)], 0.3))


def tufts(c, pts, ramp, n, seed):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = pts[rnd.randrange(len(pts))]
        c.put(x + rnd.uniform(-1.5, 1.5), y + rnd.uniform(-1.5, 1.5), ramp[_ri(ramp, rnd.choice((2, 3, 3, 4)))])


# ---------------------------------------------------------------- ABELLES
def pad(im, n=6):
    out = Image.new("RGBA", (im.width + 2 * n, im.height), (0, 0, 0, 0))
    out.paste(im, (n, 0))
    return out


def lean(im, k):
    """Inclina el sprite fila a fila (k px a dalt): pose de preparar/colpejar."""
    box = im.getchannel("A").getbbox()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if not box:
        return out
    y0, y1 = box[1], box[3]
    for y in range(y0, y1):
        sh = int(round(k * (y1 - 1 - y) / max(1, y1 - y0)))
        out.paste(im.crop((0, y, im.width, y + 1)), (sh, y))
    return out


def bee(sp, frame):
    pose = 0 if frame < NF else frame - NF + 1       # 0 = cicle, 1 = preparar, 2 = picada
    sc = sp.get("scale", 1.0)
    c = Canvas(100, 80, sc)
    ar, tr_, hr = make_ramp(sp["abd_col"]), make_ramp(sp["thx_col"]), make_ramp(sp["head_col"])
    x0, x1, cy, hw = sp["abd"]
    hw = hw * (1 + sp.get("heave", 0.035) * wv(frame, 1, 1.2))
    tilt = sp.get("tilt", -0.14) + (0.3 if pose == 1 else (-0.5 if pose == 2 else sp.get("tilt_amp", 0.04) * wv(frame, 1, 0.6)))
    tx, ty, trx, try_ = sp["thx"]
    hx, hy, hrx, hry = sp["head"]
    ty += wv(frame, sp.get("thx_bob", 0.0), 0.3)
    hy += wv(frame, sp.get("head_bob", 0.0), 0.9)
    dk = sp.get("ol") or OLC(ar)
    legc = OLC(tr_, 0.85)
    pk, nt, nh = sp.get("peak", 0.6), sp.get("n_tail", 1.6), sp.get("n_head", 2.4)
    ABD = rot(body_pts(x0, x1, cy, hw, pk, nt, nh), x1, cy, tilt)
    tail = rot([(x0 + 2, cy)], x1, cy, tilt)[0]
    if sp.get("stinger", True):
        ln = 8 + (4 if pose == 2 else 0)
        c.poly([(tail[0] + 3, tail[1] - 2), (tail[0] - ln + 3, tail[1] + 2.5 + (2 if pose == 2 else 0)),
                (tail[0] + 3, tail[1] + 2)], dk)
    j = wv(frame, sp.get("leg_amp", 2.5))
    leg_w = sp.get("leg_w", 1)
    for i, (lx, dx) in enumerate(((tx - 8, -5), (tx - 1, 0), (tx + 6, 6))):
        jj = j * (1 if i % 2 else -1)
        y0 = ty + try_ - 4
        if pose == 2:
            pts = [(lx, y0), (lx + dx * 0.4, y0 + 4), (lx + dx * 0.5, y0 + 8)]
        else:
            pts = [(lx, y0), (lx + dx * 0.5, y0 + 5), (lx + dx * 0.9 + jj * 0.6, y0 + 9), (lx + dx + jj, y0 + 13)]
        c.line(pts, legc, leg_w)
        c.put(pts[-1][0] + 1.5, pts[-1][1] + 1, legc)
    if sp.get("pollen"):
        ep(c, tx - 7, ty + try_ + 2, 4.6, 3.6, sp["pollen"], seed=9, fur=0.5)
    bands = [(bx, bw, make_ramp(bc)) for bx, bw, bc in sp.get("bands", [])]
    c.paint(ABD, sh_abd(x0, x1, cy, hw, pk, nt, nh, tilt, ar, bands, sp.get("fur_abd", 0.0), sp.get("gloss", False), 2,
                        sp.get("grooves", 7)), dk)
    if sp.get("tufts_abd"):
        tufts(c, [p for p in ABD[::2]], ar, 26, 3)
    if sp.get("tail"):
        sp["tail"](c)
    if sp.get("evolved_shell"):
        sp["evolved_shell"](c, tx, ty, trx, try_, frame)
    else:
        ep(c, tx, ty, trx, try_, tr_, fur=sp.get("fur_thx", 0.55), seed=4, ol=True)
    if sp.get("fuzz_thx"):
        tufts(c, ell_pts(tx, ty, trx, try_, 0, 22), tr_, 22, 5)
    ep(c, hx, hy, hrx, hry, hr, fur=0.2, seed=6)
    sw = wv(frame, 1.6, 0.8) if pose == 0 else (-2.0 if pose == 1 else 3.0)
    for off in (0, 3):
        c.line([(hx + off, hy - hry + 1), (hx + off + 4 + sw * 0.4, hy - hry - 7 + (3 if pose == 2 else 0)),
                (hx + off + 10 + sw, hy - hry - 9 - off * 0.4 + (4 if pose == 2 else 0))], dk)
    if sp.get("petiole"):
        ep(c, x1 + 2.5, cy + 1, 4.0, 3.0, ar, ol=True)
    eye(c, hx + 2.6, hy - 0.8, hrx * 0.66, hry * 0.78, base=sp.get("eye_col", (30, 25, 30)))
    if sp.get("angry"):
        c.line([(hx - 1, hy - hry * 0.9), (hx + hrx + 1, hy - 1.5)], dk, 1)
    op = 4 if pose == 2 else 0
    c.line([(hx + hrx - 1, hy + hry - 2), (hx + hrx + 3 + op, hy + hry + op * 0.8)], dk, 1)
    if pose == 2:
        c.line([(hx + hrx - 2, hy + hry - 1), (hx + hrx + 2, hy + hry + 3)], dk, 1)
    if sp.get("extra"):
        sp["extra"](c, frame)
    f0 = sp.get("wing_fill", (212, 226, 238, 96))
    wings(c, tx - 1, ty - try_ + 3, frame, sp.get("wing_len", 32), sp.get("wing_w", 10),
          (f0[0], f0[1], f0[2], max(40, f0[3] + int(28 * (wt(frame) - 0.5)))), sp.get("wing_edge", (96, 112, 134, 215)),
          blur=sp.get("wing_blur", 0))
    out = c.result()
    dxp = (0, -1, 2)[pose]
    if dxp:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        sh.paste(out, (dxp, 0))
        out = sh
    return out


def _mud_ball(c, frame):
    ep(c, 84, 55 + (1 if wv(frame, 1) > 0.3 else 0), 5.5, 5.5, (116, 82, 56), fur=0.6, seed=11)


def _leaf_piece(c, frame):
    pts = [(74, 58), (84, 51), (94, 54), (92, 62), (82, 64)]
    pp(c, pts, (88, 130, 72), fur=0.3, seed=12)
    c.line([(76, 59), (92, 57)], (42, 78, 40))


def _crown(c, frame):
    pts = [(66, 36), (66, 26), (70, 31), (73, 23), (76, 31), (80, 26), (80, 36)]
    pp(c, pts, (226, 190, 70))
    c.put(73, 25, (255, 244, 190, 255))
    c.put(66, 28, (255, 244, 190, 255))
    c.put(80, 28, (255, 244, 190, 255))


def _mason_tuft(c):
    pp(c, [(8, 46), (18, 44), (18, 54), (8, 53)], (176, 104, 58), fur=0.6, seed=14)


def _halo(c, frame):
    """Abella de la Llum: halo daurat sobre el cap i fibló lluminós."""
    for k in range(16):
        a0 = k * math.pi / 8
        a1 = (k + 1) * math.pi / 8
        c.line([(71 + 10 * math.cos(a0), 29 + 3.2 * math.sin(a0)), (71 + 10 * math.cos(a1), 29 + 3.2 * math.sin(a1))],
               (255, 236, 130, 255), 1)
    c.put(5, 52, (255, 250, 200, 255))
    c.put(4, 52, (255, 230, 120, 255))
    for k in range(5):
        c.put(40 + k * 4, 38 + (k % 2), (255, 244, 180, 255))


BEES = {
    "himalayan": dict(abd=(4, 54, 51, 17), peak=0.56, n_tail=2.0, abd_col=(190, 118, 36), fur_abd=0.5, tufts_abd=1,
                      bands=[(36, 11, (64, 36, 18)), (14, 12, (64, 36, 18))],
                      thx=(60, 43, 13, 12), thx_col=(214, 150, 56), fuzz_thx=1, fur_thx=0.85, pollen=(236, 180, 64),
                      head=(75, 46, 8, 8.5), head_col=(76, 48, 30), scale=1.5, wing_len=36, wing_w=12, tilt=-0.08,
                      wing_fill=(214, 190, 150, 112), wing_edge=(120, 84, 40, 225), heave=0.05, leg_amp=3.2, leg_w=2),
    "light": dict(abd=(8, 52, 48, 10), peak=0.64, n_tail=1.6, abd_col=(250, 240, 200), gloss=True,
                  bands=[(24, 3, (240, 196, 88)), (32, 3, (240, 196, 88)), (40, 3, (240, 196, 88))],
                  thx=(58, 43, 9.5, 9), thx_col=(255, 228, 140), head=(71, 44, 7, 7.5), head_col=(250, 242, 214),
                  scale=1.05, extra=_halo, wing_len=38, wing_w=12, wing_fill=(255, 246, 204, 132),
                  wing_edge=(230, 190, 90, 230), wing_blur=1),
    "honey": dict(abd=(8, 52, 49, 12), peak=0.62, abd_col=(214, 164, 52),
                  bands=[(24, 6, (52, 38, 28)), (34, 6, (52, 38, 28)), (44, 5, (52, 38, 28))],
                  thx=(56, 43, 11, 10), thx_col=(156, 110, 56), fuzz_thx=1, pollen=(222, 182, 62),
                  head=(70, 44, 7.5, 8), head_col=(82, 60, 42), scale=1.0, wing_len=34, wing_w=11),
    "bumble": dict(abd=(4, 54, 51, 19), peak=0.55, n_tail=2.0, abd_col=(40, 36, 36), fur_abd=0.55, tufts_abd=1,
                   bands=[(36, 12, (206, 168, 62)), (12, 14, (216, 212, 202))],
                   thx=(60, 43, 13, 12), thx_col=(208, 172, 66), fuzz_thx=1, fur_thx=0.8, pollen=(186, 124, 58),
                   head=(75, 47, 7.5, 8), head_col=(56, 50, 48), scale=1.25, wing_len=26, wing_w=9, tilt=-0.08),
    "carpenter": dict(abd=(2, 54, 49, 14), peak=0.58, n_tail=1.8, abd_col=(44, 42, 84), gloss=True,
                      thx=(60, 42, 12, 10.5), thx_col=(202, 164, 62), fuzz_thx=1,
                      head=(74, 44, 8, 8.5), head_col=(46, 44, 86), scale=1.3,
                      wing_fill=(120, 100, 160, 120), wing_edge=(66, 50, 106, 225), wing_len=40, wing_w=12),
    "sweat": dict(abd=(10, 52, 47, 7.5), peak=0.68, n_tail=1.5, abd_col=(70, 154, 114), gloss=True,
                  bands=[(24, 2.5, (38, 94, 70)), (31, 2.5, (38, 94, 70)), (38, 2.5, (38, 94, 70)),
                         (45, 2.5, (38, 94, 70))],
                  thx=(57, 43, 8, 7.5), thx_col=(90, 172, 130), head=(68, 44, 6, 6.5), head_col=(76, 158, 118),
                  scale=0.95, wing_len=36, wing_w=8, tilt=-0.06),
    "mason": dict(abd=(12, 50, 48, 12.5), peak=0.5, n_tail=2.0, abd_col=(60, 92, 164), gloss=True,
                  thx=(55, 43, 10, 9.5), thx_col=(172, 102, 56), fuzz_thx=1,
                  head=(68, 44, 7, 7.5), head_col=(42, 66, 126), scale=1.05, tail=_mason_tuft, extra=_mud_ball,
                  wing_len=30, wing_w=10),
    "leafcutter": dict(abd=(6, 50, 47, 10), peak=0.62, abd_col=(122, 96, 80),
                       bands=[(20, 4, (214, 204, 188)), (28, 4, (214, 204, 188)), (36, 4, (214, 204, 188)),
                              (44, 3, (214, 204, 188))],
                       thx=(54, 42, 9, 8.5), thx_col=(146, 112, 84), fuzz_thx=1,
                       head=(66, 44, 6.5, 7.5), head_col=(104, 82, 64), scale=0.95, extra=_leaf_piece,
                       wing_len=30, wing_w=9),
    "stingless": dict(abd=(10, 46, 48, 8), peak=0.6, n_tail=1.8, abd_col=(64, 54, 48),
                      bands=[(28, 3, (124, 104, 74)), (36, 3, (124, 104, 74))], stinger=False,
                      thx=(52, 43, 8, 7.5), thx_col=(98, 74, 54), head=(63, 44, 6, 6.5), head_col=(54, 44, 40),
                      scale=0.85, wing_len=26, wing_w=7),
    "orchid": dict(abd=(8, 52, 49, 10), peak=0.66, n_tail=1.5, abd_col=(44, 156, 156), gloss=True,
                   bands=[(24, 2.5, (22, 92, 114)), (32, 2.5, (22, 92, 114)), (40, 2.5, (22, 92, 114))],
                   thx=(58, 43, 9.5, 9), thx_col=(76, 182, 150), head=(71, 44, 7, 7.5), head_col=(54, 166, 166),
                   scale=1.0, wing_len=34, wing_w=8),
    "killer": dict(abd=(8, 52, 49, 12.5), peak=0.6, abd_col=(156, 114, 46),
                   bands=[(20, 7, (32, 24, 18)), (32, 7, (32, 24, 18)), (44, 6, (32, 24, 18))],
                   thx=(56, 43, 11.5, 10.5), thx_col=(90, 64, 36), fuzz_thx=1,
                   head=(70, 44, 7.5, 8), head_col=(44, 34, 26), scale=1.1, wing_len=34, wing_w=11),
    "cuckoo": dict(abd=(4, 52, 49, 13.5), peak=0.58, n_tail=1.9, abd_col=(156, 48, 42), gloss=True,
                   bands=[(20, 5, (36, 26, 26)), (40, 6, (36, 26, 26))],
                   thx=(57, 43, 11.5, 10.5), thx_col=(44, 40, 40), fuzz_thx=1,
                   head=(71, 44, 7.5, 8), head_col=(40, 36, 36), scale=1.1,
                   wing_fill=(126, 116, 106, 120), wing_edge=(64, 56, 48, 220)),
    "bluebanded": dict(abd=(8, 52, 49, 12), peak=0.6, abd_col=(42, 42, 52),
                       bands=[(22, 4, (116, 154, 194)), (31, 4, (116, 154, 194)), (40, 4, (116, 154, 194))],
                       thx=(56, 43, 10.5, 9.5), thx_col=(118, 122, 126), fuzz_thx=1,
                       head=(69, 44, 7.5, 8), head_col=(50, 50, 56), scale=1.0, wing_len=32, wing_w=10),
    "queen": dict(abd=(0, 56, 49, 14.5), peak=0.64, n_tail=1.5, abd_col=(220, 170, 58), gloss=True,
                  bands=[(18, 6, (64, 44, 28)), (29, 6, (64, 44, 28)), (40, 6, (64, 44, 28)), (50, 5, (64, 44, 28))],
                  thx=(60, 43, 11, 10), thx_col=(160, 112, 58), fuzz_thx=1,
                  head=(73, 44, 7, 7.5), head_col=(86, 64, 44), scale=1.5, wing_len=40, wing_w=12, extra=_crown),
}


# ---------------------------------------------------------------- ENEMICS
def _mandibles(c, frame):
    pp(c, [(79, 46), (96, 47), (92, 58), (83, 54)], (66, 40, 26))
    pp(c, [(84, 49), (89, 49), (87, 57)], (214, 208, 190), ol=False)


WASP = dict(abd=(4, 46, 46, 9.5), peak=0.7, n_tail=1.5, abd_col=(208, 176, 52), gloss=True, petiole=True, angry=True,
            bands=[(14, 5, (40, 34, 30)), (22, 5, (40, 34, 30)), (30, 5, (40, 34, 30)), (38, 4, (40, 34, 30))],
            thx=(57, 42, 8.5, 8.5), thx_col=(44, 40, 38), head=(68, 42, 7, 7.5), head_col=(208, 176, 52),
            eye_col=(70, 22, 18), scale=1.2, wing_len=40, wing_w=9, tilt=-0.1,
            wing_fill=(220, 200, 150, 105), wing_edge=(128, 96, 48, 220))
HORNET = dict(abd=(2, 46, 48, 15), peak=0.62, n_tail=1.6, abd_col=(190, 118, 52), petiole=True, angry=True,
              bands=[(14, 6, (76, 48, 30)), (24, 6, (76, 48, 30)), (34, 6, (76, 48, 30)), (44, 5, (76, 48, 30))],
              thx=(57, 42, 11.5, 11), thx_col=(80, 50, 32), fuzz_thx=1, head=(70, 43, 10, 9.5),
              head_col=(210, 134, 58), eye_col=(52, 20, 16), scale=1.5, wing_len=44, wing_w=13, extra=_mandibles,
              wing_fill=(176, 136, 90, 110), wing_edge=(100, 66, 30, 225))


def wasp(frame):
    return bee(WASP, frame)


def hornet(frame):
    return bee(HORNET, frame)


def ant(frame, body=(134, 60, 40), head=(150, 72, 48), scale=1.3):
    c = Canvas(100, 80, scale)
    br = make_ramp(body)
    lg = OLC(br, 0.9)
    s = wv(frame, 4)
    for i, bx in enumerate((42, 50, 58)):
        sg = s if i % 2 == 0 else -s
        c.line([(bx, 48), (bx + (i - 1) * 8 + sg * 0.5, 55), (bx + (i - 1) * 14 + sg * 1.4, 70)], lg)
    ep(c, 22, 47, 16, 11.5, br, 0.05, fur=0.3, seed=3)
    c.line([(18, 38), (17, 56)], OLC(br))
    c.line([(26, 37), (25, 57)], OLC(br))
    ep(c, 40, 48, 3.4, 3.2, br)
    ep(c, 50, 43, 11, 8, br, -0.1, fur=0.25, seed=4)
    ep(c, 47, 38, 5, 3.2, make_ramp(head), ol=False, rim=0)
    ep(c, 72, 44, 11, 9.5, make_ramp(head), fur=0.15, seed=6)
    mo = 1.5 + 1.5 * wv(frame, 1)
    pp(c, [(80, 46), (95, 47 - mo * 0.3), (90, 55 + mo), (82, 52)], (52, 34, 28))
    pp(c, [(83, 47), (92, 48), (88, 52 + mo * 0.5)], (200, 190, 170), ol=False)
    eye(c, 76, 40, 3.2, 3.8, tint=(230, 200, 170))
    c.line([(70, 35), (78, 38.5)], OLC(br), 1)
    for a in (0, 5):
        c.line([(78, 36), (85 + a + wv(frame, 1.2), 26 - a), (93 + a + wv(frame, 2), 28 - a)], lg)
    return c.result()


def spider(frame, scale=1.15, base=(84, 64, 94), head=(100, 78, 110), mark=(176, 134, 66), fur=0.3):
    c = Canvas(100, 80, scale)
    sr = make_ramp(base)
    leg = OLC(sr, 0.85)
    sw = wv(frame, 3)
    for i, fx in enumerate((-30, -14, 6, 24)):
        hx = 46 + i * 4
        c.line([(hx, 44), (hx + fx * 0.3 - 6, 16), (hx + fx + sw * (1 if i % 2 else -1), 70)], dark(leg, 0.25))
    ep(c, 31, 41, 21, 17, sr, 0.05, fur=fur, seed=5)
    pp(c, [(26, 33), (35, 33), (31, 41), (35, 49), (26, 49), (30, 41)], mark, ol=False)
    for i, fx in enumerate((-26, -10, 10, 28)):
        hx = 50 + i * 4
        c.line([(hx, 46), (hx + fx * 0.3 - 4, 22), (hx + fx - sw * (1 if i % 2 else -1), 70)], leg)
    ep(c, 60, 44, 12, 10, make_ramp(head), fur=0.2, seed=7)
    for ex, ey, r_ in ((66, 39, 2.3), (71, 38, 2.0), (67, 44, 1.8), (71.5, 43, 1.6)):
        ep(c, ex, ey, r_, r_, (176, 52, 46), ol=True, rim=0)
        c.put(ex - 0.5, ey - 0.6, (255, 220, 200, 255))
    pp(c, [(67, 50), (71, 50), (69.5, 58)], (222, 218, 206))
    pp(c, [(73, 49), (77, 48), (75.5, 56)], (222, 218, 206))
    return c.result()


def mantis(frame, scale=1.35, base=(116, 146, 72), crown=False):
    c = Canvas(100, 80, scale)
    gr = make_ramp(base)
    lg = OLC(gr, 0.9)
    for i, (bx, dx) in enumerate(((36, -6), (44, 0), (50, 7))):
        j = wv(frame, 3) * (1 if i % 2 else -1)
        c.line([(bx, 48), (bx + dx * 0.5 - 3, 58), (bx + dx * 1.5 + j, 71)], dark(lg, 0.2))
    ep(c, 22, 51, 20, 7.5, gr, -0.08, fur=0.2, seed=6)
    ep(c, 20, 47, 18, 3.5, make_ramp((170, 196, 110)), -0.08, ol=False, rim=0.1)
    ep(c, 47, 41, 17, 5.2, gr, -0.62, fur=0.15, seed=7)
    asw = wv(frame, 2.5, 0.5)
    c.line([(60, 32), (75 + asw * 0.4, 44)], gr[1], 3)
    c.line([(60, 31), (75 + asw * 0.4, 43)], gr[3], 1)
    c.line([(75 + asw * 0.4, 44), (82 + asw, 31 - asw * 0.5)], gr[1], 2)
    for sx in (66, 70, 74):
        c.poly([(sx - 1, 38 + (sx - 66) * 0.6), (sx + 1.5, 38 + (sx - 66) * 0.6), (sx + 2, 44 + (sx - 66) * 0.6)],
               OLC(gr))
    ep(c, 66, 26, 7.5, 6.5, make_ramp((146, 176, 98)), 0.1, fur=0.1, seed=8)
    ep(c, 70, 24.5, 3.8, 4.6, make_ramp((190, 200, 110)), ol=True)
    c.put(70.5, 24.5, (24, 22, 16, 255))
    c.put(69, 22.5, (255, 250, 220, 255))
    if crown:
        for k in range(4):
            pp(c, [(60 + k * 4, 21), (61.5 + k * 4, 10 - (k % 2) * 3), (63 + k * 4, 21)], make_ramp((226, 188, 70)))
    c.line([(65, 20), (62, 8), (66, 4)], lg)
    c.line([(69, 19), (74, 8), (80, 7)], lg)
    return c.result()


def beetle(frame, scale=1.3, base=(104, 64, 42), frost=False):
    c = Canvas(100, 80, scale)
    br = make_ramp(base)
    s = wv(frame, 3)
    for i, bx in enumerate((26, 38, 50)):
        sg = s if i % 2 == 0 else -s
        c.line([(bx, 58), (bx + 4 + sg * 0.4, 64), (bx + 8 + sg, 72)], OLC(br, 0.8), 2)
    ep(c, 40, 44, 29, 21, br, 0, fur=0.12, gloss=True, seed=7)
    c.line([(40, 24), (40, 65)], OLC(br))
    if frost:
        rnd = random.Random(3)
        for _ in range(40):
            c.put(rnd.uniform(14, 66), rnd.uniform(26, 56), (236, 244, 255, 255))
    c.line([(24, 30), (24, 58)], dark(br[1], 0.2))
    ep(c, 64, 46, 9, 15, make_ramp((80, 50, 34)), fur=0.15, seed=8)
    ep(c, 76, 52, 9, 8, make_ramp((62, 38, 28)))
    pp(c, [(74, 47), (79, 31), (89, 21), (92, 26), (85, 36), (83, 49)], (52, 32, 24))
    c.line([(79, 31), (89, 22)], (120, 80, 54, 255), 1)
    eye(c, 79, 49, 2.8, 3, tint=(220, 170, 130))
    return c.result()


def alien(frame):
    c = Canvas(100, 80, 1.25)
    layer = c.layer()
    ld = ImageDraw.Draw(layer)
    for r, a in ((36, 14), (29, 18), (22, 24)):
        ld.polygon(c.P(ell_pts(56, 38, r, r * 0.95)), fill=(126, 180, 136, a))
    c.comp(layer)
    lr = make_ramp((96, 86, 124))
    for i, bx in enumerate((24, 31, 38, 45)):
        pts = [(bx, 56)]
        for s in range(1, 6):
            pts.append((bx - 3 + math.sin(s * 1.3 + i + cyc(frame)) * 5 + (i - 1.5) * 2, 56 + s * 4.5))
        c.line(pts, OLC(lr, 0.9), 1)
        c.put(pts[-1][0], pts[-1][1], (150, 210, 140, 255))
    ep(c, 36, 51, 14, 9.5, lr, 0.12, fur=0.2, seed=9)
    c.put(36, 50, (176, 236, 160, 255))
    c.put(37, 50, (176, 236, 160, 255))
    ep(c, 48, 42, 5, 8, make_ramp((110, 100, 138)), -0.3)
    ep(c, 60, 33, 13, 19, make_ramp((132, 122, 162)), -0.22, fur=0.2, seed=10)
    ep(c, 53, 34, 2.9, 8.6, make_ramp((16, 14, 22)), 0.6, ol=False, rim=0)
    ep(c, 68, 32, 2.8, 8.4, make_ramp((16, 14, 22)), -0.6, ol=False, rim=0)
    c.put(52, 31, (190, 240, 170, 255))
    c.put(68.5, 29, (190, 240, 170, 255))
    for sx, sgn in ((55, -1), (66, 1)):
        t = wv(frame, 3)
        pts = [(sx, 17), (sx + sgn * 5 + t * 0.3 * sgn, 8), (sx + sgn * 8 + t * sgn, 4)]
        c.line(pts, OLC(lr, 0.9))
        ep(c, pts[-1][0], pts[-1][1], 2.2, 2.2, make_ramp((150, 210, 140)), ol=True, rim=0)
    return c.result()


def fireant(frame):
    return ant(frame, (190, 70, 30), (222, 100, 40), 1.3)


ENEMY_FUNCS = dict(ant=ant, spider=spider, wasp=wasp, mantis=mantis, beetle=beetle, hornet=hornet, alien=alien)


# ----------------------------------------------------------------- TORRES
def shadow_ell(c, cx, cy, rx, ry, a=70):
    layer = c.layer()
    ImageDraw.Draw(layer).polygon(c.P(ell_pts(cx, cy, rx, ry)), fill=(0, 0, 0, a))
    c.comp(layer)


def bark_fn(ramp, cx, hwf, seed, moss=None, moss_ramp=None):
    def fn(x, y, px, py):
        hw = hwf(y)
        u = max(-1.0, min(1.0, (x - cx) / hw))
        z = math.sqrt(1 - u * u)
        lam = u * LIGHT[0] + z * LIGHT[2] * 1.2
        t = 0.2 + 0.8 * max(0.0, lam) - 0.2 * abs(u) ** 4
        t += (fbm(x * 0.9, y * 0.09, seed) - 0.5) * 0.7
        if moss is not None and fbm(x * 0.07, y * 0.07, seed + 5) > moss(y):
            return pick(moss_ramp, t + 0.1, px, py)
        return pick(ramp, t, px, py)
    return fn


def hive():
    c = Canvas(140, 180)
    wood = make_ramp((128, 92, 54))
    shadow_ell(c, 70, 176, 66, 6)
    for lx in (18, 110):
        pp(c, [(lx, 158), (lx + 12, 158), (lx + 10, 178), (lx + 2, 178)], wood)
    plank = [(4, 150), (136, 150), (131, 164), (9, 164)]
    pp(c, plank, wood, fur=0.3, seed=2)
    for gx in range(14, 130, 17):
        c.line([(gx, 152), (gx + 2, 162)], wood[1])
    c.line([(5, 151), (135, 151)], wood[4])
    n = 9
    for i in range(n - 1, -1, -1):
        t = i / n
        rx = 54 * math.sqrt(max(0.0, 1 - t ** 2.0 * 0.92))
        cy = 142 - i * 14.5
        base = (206, 164, 90) if i % 2 == 0 else (182, 140, 72)
        ep(c, 70, cy, rx, 10.5, make_ramp(base), fur=0.55, seed=20 + i, tone=0.04 * i / n, rim=0.12)
        c.line([(70 - rx * 0.8, cy + 2.5), (70 + rx * 0.8, cy + 2.5)], make_ramp(base)[1])
    ep(c, 70, 24, 11, 8, make_ramp((206, 164, 90)), fur=0.5, seed=40)
    ep(c, 70, 15, 4, 5, make_ramp((160, 118, 60)), fur=0.4, seed=41)
    arch = [(53, 150), (53, 136), (58, 124), (70, 118), (82, 124), (87, 136), (87, 150)]
    glow = make_ramp((236, 168, 70))
    dk = make_ramp((54, 34, 20))

    def door(x, y, px, py):
        d = math.hypot((x - 70) / 22, (y - 150) / 34)
        return pick(glow + [], 1.0 - d * 1.1, px, py) if d < 0.5 else pick(dk, 0.9 - d * 0.7, px, py)
    c.paint(arch, door, OLC(make_ramp((130, 92, 40)), 0.6))
    c.line([(100, 108), (100, 32)], wood[1])
    pp(c, [(100, 32), (127, 38), (100, 50)], (178, 142, 62))
    for dx, dy in ((0, 0), (7, -4), (7, 4)):
        pts = [(108 + dx * 0.55 + 3.6 * math.cos(math.radians(60 * k + 30)),
                41 + dy * 0.7 + 3.6 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
        c.poly(pts, (126, 88, 30, 255))
    for fx, col in ((8, (208, 120, 128)), (132, (232, 228, 214))):
        c.line([(fx, 178), (fx, 166)], (62, 110, 56, 255))
        for k in range(5):
            a = math.radians(k * 72)
            ep(c, fx + 3.4 * math.cos(a), 164 + 3.4 * math.sin(a), 2.6, 2.6, col, ol=False, rim=0)
        ep(c, fx, 164, 2.2, 2.2, (232, 190, 70), ol=False, rim=0)
    return c.result()


def anthill():
    c = Canvas(180, 140)
    soil = make_ramp((140, 104, 70))
    shadow_ell(c, 90, 126, 86, 7)
    pts = ell_pts(90, 118, 84, 62)

    def fn(x, y, px, py):
        dx, dy = (x - 90) / 84, (y - 118) / 62
        r2 = min(1.0, dx * dx + dy * dy)
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        t = 0.2 + 0.8 * max(0.0, lam) - 0.25 * r2 ** 3 + (fbm(x * 0.22, y * 0.22, 4) - 0.5) * 0.65
        return pick(soil, t, px, py)
    c.paint(pts, fn, OLC(soil, 0.6))
    c.im.paste((0, 0, 0, 0), (0, int(124 * c.k), c.w, c.h))
    rnd = random.Random(8)
    for _ in range(22):
        x, y = rnd.uniform(24, 156), rnd.uniform(78, 120)
        if ((x - 90) / 82) ** 2 + ((y - 118) / 60) ** 2 < 0.85:
            ep(c, x, y, rnd.uniform(2, 4.2), rnd.uniform(1.6, 2.6), make_ramp((150, 144, 134)), fur=0.3, seed=int(x))
    dkr = make_ramp((44, 30, 22))
    for hx, hy in ((52, 100), (120, 92), (98, 78)):
        ep(c, hx, hy, 8, 4.6, dkr, ol=True, rim=0, tone=-0.1)
    arch = [(68, 124), (68, 110), (76, 102), (90, 99), (104, 102), (112, 110), (112, 124)]

    def door(x, y, px, py):
        return pick(dkr, 0.55 - 0.4 * (124 - y) / 26, px, py)
    c.paint(arch, door, OLC(soil, 0.6))
    c.line([(130, 118), (128, 62)], (96, 72, 46, 255))
    pp(c, [(128, 62), (154, 68), (146, 74), (154, 80), (128, 80)], (140, 58, 48), fur=0.3, seed=3)
    for tx in (14, 34, 146, 168):
        for dx in (-2, 0, 2):
            c.line([(tx + dx, 128), (tx + dx * 2.2, 119)], (82, 128, 62, 255))
    for lx, ly in ((60, 126), (118, 127)):
        pp(c, [(lx, ly), (lx + 8, ly - 2), (lx + 12, ly + 1), (lx + 4, ly + 3)], (92, 130, 68))
    return c.result()


def stump():
    c = Canvas(160, 200)
    bark = make_ramp((104, 76, 50))
    moss = make_ramp((78, 112, 56))
    shadow_ell(c, 82, 192, 62, 6)
    for rx_, flip in ((24, -1), (138, 1)):
        pp(c, [(rx_, 190), (rx_ + flip * 16, 196), (rx_ + flip * 6, 176)], bark)
    trunk = [(22, 190), (40, 128), (38, 68), (50, 52), (112, 52), (124, 68), (122, 128), (140, 190)]
    hwf = lambda y: 40 + 20 * max(0.0, min(1.0, (y - 128) / 62))
    c.paint(trunk, bark_fn(bark, 81, hwf, 3, lambda y: 0.6 if y > 110 else 0.66, moss), OLC(bark, 0.55))
    topc = make_ramp((146, 112, 74))

    def rings(x, y, px, py):
        d = math.hypot((x - 81) / 32, (y - 54) / 10)
        t = 0.55 + 0.25 * math.sin(d * 18) + (fbm(x * 0.5, y * 0.5, 9) - 0.5) * 0.3
        return pick(topc, t - 0.15 * d, px, py)
    c.paint(ell_pts(81, 54, 32, 10), rings, OLC(bark, 0.55))
    # forat fosc amb ulls
    dk = make_ramp((26, 18, 14))
    c.paint(ell_pts(80, 138, 18, 24), lambda x, y, px, py: pick(dk, 0.35 + 0.2 * (y - 114) / 48, px, py), OLC(bark, 0.5))
    layer = c.layer()
    ld = ImageDraw.Draw(layer)
    for ex in (74, 87):
        for r, a in ((6, 40), (4, 90)):
            ld.polygon(c.P(ell_pts(ex, 131, r, r * 0.8)), fill=(214, 70, 52, a))
    c.comp(layer)
    for ex in (74, 87):
        ep(c, ex, 131, 2.6, 2.0, make_ramp((230, 90, 60)), ol=False, rim=0)
        c.put(ex - 0.6, 130.5, (255, 230, 200, 255))
    # xampinyons
    for mx, my in ((34, 178), (122, 182)):
        c.line([(mx, my), (mx, my - 6)], (214, 206, 186, 255), 2)
        ep(c, mx, my - 7, 6, 4, make_ramp((176, 70, 60)), ol=True)
        c.put(mx - 2, my - 8, (240, 230, 214, 255))
        c.put(mx + 2, my - 7, (240, 230, 214, 255))
    # teranyina
    wl = c.layer()
    wd = ImageDraw.Draw(wl)
    cx, cy = 34, 56
    wc = (226, 226, 232, 200)
    for k in range(8):
        a = math.radians(-20 + k * 24)
        wd.line(c.P([(cx, cy), (cx + 62 * math.cos(a), cy + 62 * math.sin(a))]), fill=wc, width=1)
    for rr in (14, 26, 38, 50):
        pts = []
        for k in range(8):
            a = math.radians(-20 + k * 24)
            sag = 0.88 if k else 1
            pts.append((cx + rr * math.cos(a) * sag, cy + rr * math.sin(a) * sag))
        wd.line(c.P(pts), fill=wc, width=1)
    c.comp(wl)
    c.line([(128, 56), (128, 90)], (226, 226, 232, 255))
    ep(c, 128, 94, 4.4, 4.0, make_ramp((84, 64, 94)))
    for sgn in (-1, 1):
        c.line([(128, 94), (128 + sgn * 6, 90), (128 + sgn * 9, 100)], (44, 34, 52, 255))
        c.line([(128, 94), (128 + sgn * 7, 96), (128 + sgn * 10, 106)], (44, 34, 52, 255))
    return c.result()


def nest():
    c = Canvas(190, 230)
    wood = make_ramp((104, 80, 58))
    shadow_ell(c, 164, 226, 30, 4)
    trunk = [(150, 228), (156, 100), (160, 40), (168, 40), (172, 100), (180, 228)]
    c.paint(trunk, bark_fn(wood, 165, lambda y: 12 + 6 * max(0.0, (y - 100) / 128), 11), OLC(wood, 0.55))
    c.line([(160, 60), (120, 28), (60, 22)], wood[1], 3)
    c.line([(160, 59), (120, 27), (60, 21)], wood[3], 1)
    c.line([(146, 40), (130, 14)], wood[1], 2)
    c.line([(170, 80), (186, 62)], wood[1], 2)
    c.line([(76, 24), (76, 42)], wood[1], 2)
    for i in range(10, -1, -1):
        yy = 52 + i * 13.4
        t = (yy - 118) / 74
        rx = 52 * math.sqrt(max(0.05, 1 - t * t))
        base = (190, 178, 152) if i % 2 == 0 else (164, 152, 126)
        ep(c, 76, yy + 4, rx, 9.5, make_ramp(base), fur=0.5, seed=50 + i, tone=0.02 * (10 - i) / 10 - 0.04, rim=0.18)
    dk = make_ramp((30, 22, 18))
    c.paint(ell_pts(76, 186, 15, 11), lambda x, y, px, py: pick(dk, 0.4 - 0.2 * (y - 175) / 22, px, py),
            OLC(make_ramp((130, 118, 96)), 0.5))
    for ex in (71, 82):
        c.put(ex, 186, (214, 70, 52, 255))
    return c.result()


def moon(angry):
    c = Canvas(400, 400)
    cx = cy = 200
    R = 188
    layer = c.layer()
    ld = ImageDraw.Draw(layer)
    for r, a in ((199, 16), (194, 28), (190, 42)):
        ld.polygon(c.P(ell_pts(cx, cy, r, r, 0, 90)), fill=(214, 208, 184, a))
    c.comp(layer)
    ramp = make_ramp((186, 188, 200), 6)
    maria = [(130, 120, 70, 54), (292, 126, 50, 40), (92, 270, 40, 36), (300, 282, 56, 44), (212, 336, 34, 24),
             (338, 196, 28, 34), (210, 70, 40, 24)]
    craters = [(-120, -98, 28), (120, -118, 20), (136, 24, 24), (-142, 78, 18), (46, 146, 28), (-52, -150, 14),
               (150, -52, 12), (-84, 134, 12), (-20, 110, 10), (84, 60, 9), (-150, -20, 10), (60, -170, 12)]
    cr = [(cx + dx, cy + dy, r) for dx, dy, r in craters]

    def fn(x, y, px, py):
        dx, dy = (x - cx) / R, (y - cy) / R
        r2 = dx * dx + dy * dy
        if r2 > 1:
            return None
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        t = 0.2 + 0.8 * max(0.0, lam) - 0.34 * r2 ** 3
        t += (fbm(x * 0.05, y * 0.05, 3) - 0.5) * 0.4 + (fbm(x * 0.2, y * 0.2, 7) - 0.5) * 0.12
        for mx, my, mrx, mry in maria:
            d = ((x - mx) / mrx) ** 2 + ((y - my) / mry) ** 2
            if d < 1:
                t -= 0.26 * (1 - d) ** 0.55
        for ccx, ccy, r in cr:
            d = math.hypot(x - ccx, y - ccy) / r
            if d < 0.88:
                ox, oy = (x - ccx) / r, (y - ccy) / r
                t += -0.1 + (ox + oy) * 0.18
            elif d < 1.1:
                ox, oy = (x - ccx) / r, (y - ccy) / r
                t += 0.16 - (ox + oy) * 0.16
        return pick(ramp, t, px, py)
    c.paint(ell_pts(cx, cy, R, R, 0, 120), fn, (74, 76, 92, 255))
    # --- cara esculpida en la roca
    rk = make_ramp((90, 92, 108))
    glow = (206, 84, 62) if angry else (176, 168, 128)
    bt = 12 if angry else 3
    for sgn, ex in ((-1, 140), (1, 262)):
        brow = [(ex + sgn * 54, 128), (ex - sgn * 50, 150 + bt), (ex - sgn * 50, 174 + bt), (ex + sgn * 54, 152)]
        pp(c, brow, rk, fur=0.2, seed=ex)
        socket = make_ramp((56, 58, 74))
        ep(c, ex, 190, 34, 25, socket, rim=0.1, tone=-0.1, ol=True)
        lay = c.layer()
        ImageDraw.Draw(lay).polygon(c.P(ell_pts(ex, 190, 24, 17)), fill=glow + (60 if angry else 36,))
        c.comp(lay)
        ep(c, ex, 190, 13, 10, make_ramp(glow), ol=False, rim=0.05)
        ep(c, ex + (3 if sgn < 0 else -3), 190, 3.4, 10, make_ramp((22, 20, 26)), ol=False, rim=0)
        c.put(ex - 6, 185, (255, 244, 220, 255))
    ep(c, 200, 238, 12, 16, make_ramp((116, 118, 132)), tone=-0.1)
    mouth = [(112, 302), (156, 312), (200, 316), (244, 312), (288, 302), (274, 324), (240, 338), (200, 342),
             (160, 338), (126, 324)]
    mk = make_ramp((36, 34, 46))
    c.paint(mouth, lambda x, y, px, py: pick(mk, 0.6 - 0.5 * (y - 300) / 44, px, py), (52, 52, 66, 255))
    tr = make_ramp((190, 190, 200))
    for k in range(5):
        tx = 140 + k * 26
        pp(c, [(tx, 308 + abs(k - 2) * 2), (tx + 18, 311 + abs(k - 2) * 2), (tx + 9, 324)], tr)
    for k in range(3):
        tx = 160 + k * 28
        pp(c, [(tx, 340 - abs(k - 1) * 2), (tx + 18, 340 - abs(k - 1) * 2), (tx + 9, 328)], tr)
    if angry:
        lay = c.layer()
        ld = ImageDraw.Draw(lay)
        for pts in ([(140, 214), (128, 250), (110, 282)], [(262, 214), (276, 252), (290, 284)],
                    [(200, 262), (196, 292), (204, 314)], [(120, 160), (96, 130), (80, 110)],
                    [(282, 160), (306, 130), (320, 112)]):
            ld.line(c.P(pts), fill=(226, 96, 66, 210), width=1)
            ld.line(c.P([(x + 1.2, y) for x, y in pts]), fill=(255, 190, 130, 120), width=1)
        c.comp(lay)
    return c.result()


# ----------------------------------------------------------------- NÚVOLS
def cloud_sprite(seed):
    c = Canvas(190, 64)
    rnd = random.Random(seed)
    ramp = [(150, 166, 192, 255), (188, 202, 220, 255), (222, 230, 240, 255), (244, 247, 251, 255), (255, 255, 255, 255)]
    blobs = [(30 + i * 24 + rnd.uniform(-6, 6), 38 + rnd.uniform(-8, 6), rnd.uniform(18, 28), rnd.uniform(12, 20))
             for i in range(6)]
    for x, y, rx, ry in sorted(blobs, key=lambda b: -b[1]):
        ep(c, x, y, rx, ry, ramp, ol=False, rim=0.14, tone=0.22)
    return c.result()


# --------------------------------------------------------------------- UI
def vgrad_dither(c, y0, y1, top, bot, levels=9):
    ys, ye = int(y0 * c.k), min(c.h, int(y1 * c.k))
    pix = c.im.load()
    n = max(1, ye - ys)
    for y in range(n):
        t = y / max(1, n - 1)
        for x in range(c.w):
            q = math.floor(t * (levels - 1) + (BAYER[y & 3][x & 3] + 0.5) / 16) / (levels - 1)
            q = min(1.0, max(0.0, q))
            pix[x, ys + y] = (int(top[0] + (bot[0] - top[0]) * q), int(top[1] + (bot[1] - top[1]) * q),
                              int(top[2] + (bot[2] - top[2]) * q), 255)


def ui_panel():
    c = Canvas(1000, 100)
    vgrad_dither(c, 0, 100, (64, 52, 42), (28, 22, 18), 7)
    r = 16
    for row in range(-1, 8):
        for col in range(-1, 36):
            x = col * r * 1.75 + (r * 0.875 if row % 2 else 0)
            y = row * r * 1.5 + 6
            pts = [(x + r * 0.95 * math.cos(math.radians(60 * k + 30)),
                    y + r * 0.95 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            c.line(pts + [pts[0]], (150, 118, 62, 255))
    # enfosquim les línies perquè el patró sigui subtil
    lay = Image.new("RGBA", c.im.size, (30, 24, 20, 150))
    c.comp(lay)
    c.poly([(0, 0), (1000, 0), (1000, 5), (0, 5)], (176, 140, 70, 255))
    c.poly([(0, 5), (1000, 5), (1000, 8), (0, 8)], (86, 62, 28, 255))
    c.poly([(0, 0), (1000, 0), (1000, 2), (0, 2)], (226, 196, 120, 255))
    return c.result()


def icon_honey():
    c = Canvas(32, 32)
    hr = make_ramp((214, 156, 44))
    drop = [(16, 2)] + [(16 + 9.5 * math.sin(a), 21 - 9.5 * math.cos(a)) for a in
                        [math.radians(d) for d in range(30, 331, 20)]]

    def fn(x, y, px, py):
        dx, dy = (x - 16) / 10, (y - 20) / 11
        r2 = min(1.0, dx * dx + dy * dy)
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        return pick(hr, 0.25 + 0.75 * max(0.0, lam), px, py)
    c.paint(drop, fn, OLC(hr, 0.6))
    c.put(11, 17, (255, 240, 190, 255))
    c.put(11.8, 18.6, (255, 240, 190, 255))
    return c.result()


def icon_cannon():
    c = Canvas(56, 48)
    wr = make_ramp((130, 92, 56))
    ep(c, 14, 36, 9, 9, make_ramp((84, 64, 44)))
    ep(c, 14, 36, 4, 4, wr, ol=False, rim=0)
    pp(c, [(8, 28), (16, 36), (42, 14), (34, 6)], wr)
    ep(c, 42, 12, 8, 6.4, make_ramp((72, 52, 34)), -0.7)
    for (x, y, r) in ((46, 9, 4), (50, 4, 3), (52, 12, 3.4), (47, 15, 2.6)):
        ep(c, x, y, r, r, (226, 190, 80), ol=False, rim=0.1)
    return c.result()


def proj_mud():
    c = Canvas(16, 16)
    ep(c, 8, 8, 6.4, 6.4, (116, 82, 56), fur=0.5, seed=3)
    return c.result()


def proj_orb():
    c = Canvas(24, 24)
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, a in ((11, 50), (8, 110)):
        ld.polygon(c.P(ell_pts(12, 12, r, r)), fill=(140, 204, 130, a))
    c.comp(lay)
    ep(c, 12, 12, 5, 5, (176, 224, 160), ol=True, rim=0.1)
    c.put(10, 10, (255, 255, 240, 255))
    return c.result()


def proj_pollen():
    c = Canvas(16, 16)
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, a in ((7.5, 70), (5.5, 150)):
        ld.polygon(c.P(ell_pts(8, 8, r, r)), fill=(226, 190, 80, a))
    c.comp(lay)
    ep(c, 8, 8, 3.6, 3.6, (232, 198, 84), ol=False, rim=0.1)
    return c.result()


def proj_web():
    c = Canvas(16, 16)
    ep(c, 8, 8, 6, 6, (206, 206, 214), ol=True, rim=0.1)
    for a in range(0, 180, 45):
        r = math.radians(a)
        c.line([(8 - 6 * math.cos(r), 8 - 6 * math.sin(r)), (8 + 6 * math.cos(r), 8 + 6 * math.sin(r))],
               (120, 120, 134, 255))
    return c.result()


# ------------------------------------------------------------------ EFECTES
def _fx(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def fx_burst(col=(255, 240, 190), n=4, size=28):
    out = []
    for i in range(n):
        im, d = _fx(size, size)
        cx = cy = size / 2
        L = 4 + i * size / 9
        a = int(255 * (1 - i * 0.2))
        for k in range(8):
            ang = k * math.pi / 4 + 0.2
            ll = L * (1.0 if k % 2 == 0 else 0.55)
            pts = [(cx + math.cos(ang - 0.17) * 2, cy + math.sin(ang - 0.17) * 2), (cx + math.cos(ang) * ll, cy + math.sin(ang) * ll),
                   (cx + math.cos(ang + 0.17) * 2, cy + math.sin(ang + 0.17) * 2)]
            d.polygon(pts, fill=col + (a,))
        r = max(1.0, 5 - i * 1.3)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 240, a))
        out.append(im)
    return out


def fx_crescent(col=(255, 244, 214), edge=(244, 196, 96), size=44, flip=False):
    out = []
    for i, prog in enumerate((0.35, 0.7, 1.0, 1.0)):
        im, d = _fx(size, size)
        cx, cy, R = size / 2 - 4, size / 2, size * 0.42
        a1 = math.radians(70 * prog)
        fade = 255 if i < 3 else 130
        outer, inner = [], []
        steps = 14
        for s in range(steps + 1):
            th = -a1 + 2 * a1 * s / steps
            outer.append((cx + R * math.cos(th), cy + R * math.sin(th)))
        for s in range(steps, -1, -1):
            th = -a1 + 2 * a1 * s / steps
            inner.append((cx - 7 + (R * 0.92) * math.cos(th), cy + (R * 0.92) * math.sin(th)))
        d.polygon(outer + inner, fill=edge + (fade,))
        inner2 = [(cx - 4 + (R * 0.97) * math.cos(-a1 + 2 * a1 * s / steps), cy + (R * 0.97) * math.sin(-a1 + 2 * a1 * s / steps))
                  for s in range(steps, -1, -1)]
        d.polygon(outer + inner2, fill=col + (fade,))
        out.append(im)
    return out


def fx_ring_frames(col=(240, 214, 140), w=72, h=26, n=5):
    out = []
    for i in range(n):
        im, d = _fx(w, h)
        t = (i + 1) / n
        rx, ry = 6 + t * (w / 2 - 8), 2 + t * (h / 2 - 3)
        a = int(255 * (1 - t * 0.75))
        d.ellipse((w / 2 - rx, h / 2 - ry, w / 2 + rx, h / 2 + ry), outline=col + (a,), width=2)
        d.ellipse((w / 2 - rx + 2, h / 2 - ry + 1, w / 2 + rx - 2, h / 2 + ry - 1), outline=col + (a // 2,), width=1)
        out.append(im)
    return out


def fx_bubbles(col=(150, 202, 100), n=4):
    out = []
    pos = [(6, 0.0), (13, 0.3), (9, 0.6)]
    for i in range(n):
        im, d = _fx(20, 30)
        for bx, ph in pos:
            t = (i / n + ph) % 1.0
            y = 26 - t * 22
            r = 2 + (1 - t) * 1.5
            a = int(230 * (1 - t * 0.6))
            d.ellipse((bx - r, y - r, bx + r, y + r), fill=col + (a,), outline=(70, 120, 50, a))
            d.point((int(bx - r / 2), int(y - r / 2)), fill=(240, 255, 220, a))
        out.append(im)
    return out


def fx_splat(col=(120, 86, 58), n=4):
    out = []
    rnd = random.Random(5)
    drops = [(rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.0)) for _ in range(8)]
    for i in range(n):
        im, d = _fx(30, 26)
        cx, cy = 15, 14
        t = (i + 1) / n
        r = 3 + t * 6
        a = int(255 * (1 - 0.18 * i))
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=col + (a,), outline=(66, 44, 30, a))
        for ang, f in drops:
            rr = r + 2 + t * 7 * f
            x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.7
            d.ellipse((x - 1.2, y - 1.2, x + 1.2, y + 1.2), fill=col + (a,))
        out.append(im)
    return out


def _star4(d, x, y, r, col):
    d.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r),
               (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)], fill=col)


def fx_sparkles(cols=((210, 255, 250), (255, 214, 236), (236, 255, 210)), n=4):
    out = []
    pts = [(8, 9, 0.0), (20, 8, 0.33), (14, 20, 0.66)]
    for i in range(n):
        im, d = _fx(28, 28)
        for (x, y, ph), col in zip(pts, cols):
            t = (i / n + ph) % 1.0
            r = 1 + 5 * math.sin(math.pi * t)
            _star4(d, x, y, r, col + (255,))
        out.append(im)
    return out


def fx_puff(col=(232, 198, 84), n=4):
    out = []
    rnd = random.Random(9)
    dots = [(rnd.uniform(0, 6.28), rnd.uniform(0.3, 1.0)) for _ in range(16)]
    for i in range(n):
        im, d = _fx(44, 36)
        cx, cy = 22, 18
        t = (i + 1) / n
        for ang, f in dots:
            rr = 3 + t * 15 * f
            x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.8
            a = int(240 * (1 - t * 0.6))
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=col + (a,))
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(250, 232, 140, int(160 * (1 - t))))
        out.append(im)
    return out


def fx_critical(n=4):
    out = []
    rnd = random.Random(2)
    chips = [(rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.0)) for _ in range(7)]
    for i in range(n):
        im, d = _fx(44, 44)
        cx = cy = 22
        t = (i + 1) / n
        a = int(255 * (1 - 0.2 * i))
        for k in range(10):
            ang = k * math.pi / 5
            ll = (7 + t * 12) * (1.0 if k % 2 == 0 else 0.6)
            d.polygon([(cx + math.cos(ang - 0.2) * 2, cy + math.sin(ang - 0.2) * 2), (cx + math.cos(ang) * ll, cy + math.sin(ang) * ll),
                       (cx + math.cos(ang + 0.2) * 2, cy + math.sin(ang + 0.2) * 2)], fill=(240, 90, 60, a))
        d.ellipse((cx - 5 + i, cy - 5 + i, cx + 5 - i, cy + 5 - i), fill=(255, 236, 200, a))
        for ang, f in chips:
            rr = 6 + t * 15 * f
            x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
            d.rectangle((x - 1, y - 1, x + 1, y + 0), fill=(176, 126, 74, a))
        out.append(im)
    return out


def fx_claw(n=4):
    out = []
    for i in range(n):
        im, d = _fx(36, 36)
        for s in range(3):
            if i + 1 < s + 1:
                continue
            ox = 6 + s * 8
            prog = min(1.0, (i + 1 - s * 0.5) / 2)
            x0, y0 = ox, 4
            x1, y1 = ox + 14, 4 + 28 * prog
            fade = int(255 * (1 - max(0, i - 1) * 0.3))
            d.polygon([(x0, y0), (x1 + 2, y1), (x1 - 1, y1 + 1), (x0 - 1, y0 + 1)], fill=(255, 226, 214, fade))
            d.line([(x0, y0 + 1), (x1, y1)], fill=(222, 70, 60, fade), width=1)
        out.append(im)
    return out


def fx_web_frames(n=4):
    out = []
    for i in range(n):
        im, d = _fx(32, 32)
        a = int(240 * (1 - i * 0.18))
        cx = cy = 16
        R = 6 + i * 2.5
        for k in range(8):
            ang = k * math.pi / 4
            d.line([(cx, cy), (cx + R * math.cos(ang), cy + R * math.sin(ang))], fill=(226, 226, 234, a), width=1)
        for rr in (R * 0.4, R * 0.7, R):
            pts = [(cx + rr * math.cos(k * math.pi / 4), cy + rr * math.sin(k * math.pi / 4)) for k in range(9)]
            d.line(pts, fill=(226, 226, 234, a), width=1)
        out.append(im)
    return out


def fx_royal_frames(n=6):
    out = []
    for i in range(n):
        im, d = _fx(120, 46)
        t = (i + 1) / n
        rx, ry = 10 + t * 48, 3 + t * 17
        a = int(255 * (1 - t * 0.7))
        d.ellipse((60 - rx, 23 - ry, 60 + rx, 23 + ry), outline=(244, 208, 96, a), width=3)
        d.ellipse((60 - rx + 3, 23 - ry + 2, 60 + rx - 3, 23 + ry - 2), outline=(255, 246, 200, a // 2), width=1)
        for k in range(10):
            ang = k * math.pi / 5 + t
            x, y = 60 + math.cos(ang) * rx, 23 + math.sin(ang) * ry
            _star4(d, x, y, 2.2 + 2 * (1 - t), (255, 244, 190, a))
        out.append(im)
    return out


def fx_plus(n=4):
    out = []
    for i in range(n):
        im, d = _fx(18, 24)
        for bx, ph in ((5, 0.0), (12, 0.5)):
            t = (i / n + ph) % 1.0
            y = 20 - t * 16
            a = int(240 * (1 - t * 0.5))
            d.rectangle((bx - 1, y - 3, bx, y + 3), fill=(150, 226, 140, a))
            d.rectangle((bx - 3, y - 1, bx + 2, y), fill=(150, 226, 140, a))
        out.append(im)
    return out


def build_fx():
    out = {
        "fx_hit": fx_burst((255, 240, 190)),
        "fx_hit_g": fx_burst((190, 236, 140)),
        "fx_hit_r": fx_burst((255, 170, 150)),
        "fx_slash": fx_crescent(),
        "fx_slash_g": fx_crescent((236, 255, 214), (130, 200, 90)),
        "fx_ring": fx_ring_frames(),
        "fx_ring_big": fx_ring_frames((236, 196, 130), 110, 40),
        "fx_poison": fx_bubbles(),
        "fx_mud": fx_splat(),
        "fx_sparkle": fx_sparkles(),
        "fx_pollen": fx_puff(),
        "fx_crit": fx_critical(),
        "fx_claw": fx_claw(),
        "fx_web": fx_web_frames(),
        "fx_royal": fx_royal_frames(),
        "fx_heal": fx_plus(),
    }
    return {k: [up(f) for f in v] for k, v in out.items()}


# ------------------------------------------------------------------ FONS (per capes)
def up(im, pix=None):
    pix = PIX if pix is None else pix
    return im.resize((im.width * pix, im.height * pix), Image.NEAREST)


def hard(im):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: 0 if v < 40 else v))
    return im


def crop_union(frames):
    box = None
    for f in frames:
        b = f.getchannel("A").getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return [f.crop(box) for f in frames]


def ridge(base, parts, seed):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6) for _ in parts]
    return lambda x: base - sum(a * (0.5 + 0.5 * math.sin(f * x + p)) for (a, f), p in zip(parts, ph))


def hills(c, base, parts, ramp, seed, tex=0.3, depth=60, tone=0.0):
    f = ridge(base, parts, seed)
    pts = [(x, f(x)) for x in range(0, 1001, 4)] + [(1000, 440), (0, 440)]

    def fn(x, y, px, py):
        t = 0.74 - 0.42 * min(1.0, (y - f(x)) / depth) + tone + (fbm(x * 0.03, y * 0.06, seed) - 0.5) * tex
        return pick(ramp, t, px, py)
    c.paint(pts, fn, None)
    return f


def glow(c, cx, cy, radii, col, alphas):
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, a in zip(radii, alphas):
        ld.polygon(c.P(ell_pts(cx, cy, r, r, 0, 60)), fill=col + (a,))
    c.comp(lay)


def ground_layer(c, y0, base, seed, tex=0.5, ripple=0.0, tone=0.52, craters=()):
    ramp = make_ramp(base)
    pts = [(0, y0), (1000, y0), (1000, 440), (0, 440)]

    def fn(x, y, px, py):
        t = tone - 0.2 * ((y - y0) / (440 - y0)) + (fbm(x * 0.045, y * 0.14, seed) - 0.5) * tex
        if ripple:
            t += math.sin(x * 0.07 + y * 0.25) * ripple
        for cx, cy, rx, ry in craters:
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d < 1:
                t += -0.14 + (cx - x) / rx * 0.06 - (y - cy) / ry * 0.06
            elif d < 1.4:
                t += 0.13 * (1.4 - d) / 0.4 * (1 if y < cy + ry * 0.2 else 0.5)
        return pick(ramp, t, px, py)
    c.paint(pts, fn, None)
    c.line([(0, y0), (1000, y0)], ramp[4])
    return ramp


def blades(c, y0, ramp, n, seed, hmin=4, hmax=9):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, 1000), rnd.uniform(y0 + 4, 438)
        c.line([(x, y), (x + rnd.uniform(-2, 2), y - rnd.uniform(hmin, hmax))], ramp[rnd.choice((1, 2, 3, 3))])


def flower(c, x, y, s, col):
    c.line([(x, y), (x, y - 10 * s)], (66, 108, 58, 255))
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        c.put(x + dx * s, y - 11 * s + dy * s, col)
    c.put(x, y - 11 * s, (232, 196, 80, 255))


def tree_round(c, x, y, h, leaf, trunk):
    w = h * 0.07
    pp(c, [(x - w, y), (x - w * 0.6, y - h * 0.5), (x + w * 0.6, y - h * 0.5), (x + w, y)], trunk, ol=False)
    for dx, dy, rx, ry in ((0, -.72, .3, .26), (-.2, -.58, .22, .2), (.2, -.6, .23, .2), (0, -.88, .18, .15)):
        ep(c, x + dx * h, y + dy * h, rx * h, ry * h, leaf, fur=0.35, seed=int(x) + int(dy * 10), ol=False, rim=0.2)


def fir(c, x, y, h, ramp, trunk):
    pp(c, [(x - 2, y), (x - 1.5, y - h * 0.3), (x + 1.5, y - h * 0.3), (x + 2, y)], trunk, ol=False)
    for i in range(5):
        yy = y - h * (0.2 + 0.17 * i)
        rx = h * (0.3 - 0.05 * i)
        ep(c, x, yy, rx, rx * 0.55, ramp, fur=0.3, seed=int(x) + i, ol=False, rim=0.15)


def cactus(c, x, y, h, ramp):
    ep(c, x, y - h / 2, 5.5, h / 2, ramp, fur=0.2, seed=int(x), rim=0.25)
    ep(c, x - 11, y - h * 0.55, 3.6, h * 0.22, ramp, 0.0, fur=0.2, seed=int(x) + 1, rim=0.25)
    ep(c, x + 11, y - h * 0.4, 3.6, h * 0.2, ramp, 0.0, fur=0.2, seed=int(x) + 2, rim=0.25)
    c.line([(x - 5, y - h * 0.38), (x - 11, y - h * 0.38)], ramp[1], 1)
    c.line([(x + 5, y - h * 0.28), (x + 11, y - h * 0.28)], ramp[1], 1)
    for k in range(6):
        c.put(x - 2 + (k % 2) * 4, y - h * 0.9 + k * h * 0.14, ramp[4])


def mesa(c, pts, base, seed):
    ramp = make_ramp(base)
    ys, xs = [p[1] for p in pts], [p[0] for p in pts]
    y0, y1, x0, x1 = min(ys), max(ys), min(xs), max(xs)

    def fn(x, y, px, py):
        band = int((y - y0) / 6) % 3
        t = 0.6 - 0.25 * ((y - y0) / (y1 - y0 + 1e-6)) + (band - 1) * 0.08 + 0.18 * (1 - (x - x0) / (x1 - x0 + 1e-6)) - 0.1
        t += (fbm(x * 0.1, y * 0.3, seed) - 0.5) * 0.25
        return pick(ramp, t, px, py)
    c.paint(pts, fn, None)


def bg_meadow():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (112, 156, 198), (212, 228, 226))
    sky.poly([(0, 340), (1000, 340), (1000, 440), (0, 440)], (212, 228, 226, 255))
    glow(sky, 820, 90, (74, 56, 44), (255, 240, 190), (22, 40, 70))
    ep(sky, 820, 90, 36, 36, make_ramp((255, 238, 176)), ol=False, rim=0, tone=0.5)
    mid = Canvas(1000, 440)
    hills(mid, 330, [(40, 0.006), (22, 0.013)], make_ramp((150, 184, 172)), 1, 0.25, 80)
    hills(mid, 362, [(34, 0.008), (16, 0.02)], make_ramp((104, 146, 98)), 2, 0.35, 50)
    lr, tr_ = make_ramp((70, 112, 68)), make_ramp((88, 66, 46))
    for x in range(20, 1000, 66):
        tree_round(mid, x + (x * 7) % 26, 376, 66 + (x * 3) % 28, lr, tr_)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 372, (100, 140, 72), 3, 0.5)
    blades(g, 372, gr, 300, 4)
    rnd = random.Random(7)
    cols = [(206, 130, 138, 255), (226, 222, 208, 255), (214, 178, 90, 255), (156, 130, 190, 255)]
    for _ in range(22):
        y = rnd.uniform(382, 430)
        flower(g, rnd.uniform(0, 1000), y, 0.8 + (y - 380) / 60 * 0.5, rnd.choice(cols))
    fg = Canvas(1000, 440)
    dk = make_ramp((58, 92, 50))
    for x in range(-4, 1000, 7):
        h = random.Random(x).uniform(8, 22)
        fg.line([(x, 440), (x + random.Random(x + 1).uniform(-3, 3), 440 - h)], dk[random.Random(x + 2).choice((1, 2, 2, 3))])
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_forest():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (22, 28, 52), (108, 84, 108))
    sky.poly([(0, 340), (1000, 340), (1000, 440), (0, 440)], (108, 84, 108, 255))
    rnd = random.Random(5)
    for _ in range(70):
        sky.put(rnd.uniform(0, 1000), rnd.uniform(0, 210), (222, 222, 210, 255))
    ep(sky, 120, 80, 34, 34, make_ramp((236, 226, 190)), ol=False, rim=0, tone=0.4)
    sky.poly(ell_pts(138, 72, 32, 32), (40, 46, 74, 255))
    mid = Canvas(1000, 440)
    hills(mid, 340, [(30, 0.01), (14, 0.025)], make_ramp((50, 66, 82)), 3, 0.2, 60)
    far, near, tk = make_ramp((40, 58, 74)), make_ramp((30, 50, 54)), make_ramp((22, 30, 34))
    for x in range(-10, 1010, 46):
        fir(mid, x, 378, 110 + (x * 13) % 60, far, tk)
    lay = mid.layer()
    ld = ImageDraw.Draw(lay)
    for k in range(46):
        a = int(70 * (1 - k / 46))
        ld.rectangle((0, int((330 + k) * mid.k), lay.size[0], int((331 + k) * mid.k)), fill=(170, 176, 196, a))
    mid.comp(lay)
    for x in range(20, 1010, 84):
        fir(mid, x + 20, 394, 150 + (x * 7) % 70, near, tk)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 374, (48, 78, 56), 8, 0.55)
    blades(g, 374, gr, 220, 9)
    rnd = random.Random(8)
    for _ in range(10):
        x, y = rnd.uniform(0, 1000), rnd.uniform(396, 434)
        s = 0.8 + (y - 395) / 40
        g.line([(x, y), (x, y - 6 * s)], (200, 194, 176, 255), 1)
        ep(g, x, y - 7 * s, 5 * s, 3.4 * s, make_ramp((166, 70, 62)), rim=0.1)
        g.put(x - 1.5 * s, y - 8 * s, (240, 232, 214, 255))
    fg = Canvas(1000, 440)
    dk = make_ramp((26, 44, 34))
    for x in range(-6, 1000, 11):
        r_ = random.Random(x)
        h = r_.uniform(10, 26)
        fg.line([(x, 440), (x + r_.uniform(-5, 5), 440 - h)], dk[r_.choice((0, 1, 1, 2))])
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_desert():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (168, 106, 90), (240, 212, 166))
    sky.poly([(0, 340), (1000, 340), (1000, 440), (0, 440)], (240, 212, 166, 255))
    glow(sky, 300, 270, (120, 96, 74), (250, 220, 170), (26, 44, 70))
    ep(sky, 300, 270, 64, 64, make_ramp((240, 128, 72)), ol=False, rim=0, tone=0.45)
    mid = Canvas(1000, 440)
    mesa(mid, [(520, 366), (540, 292), (592, 282), (642, 288), (662, 366)], (170, 98, 74), 1)
    mesa(mid, [(700, 366), (714, 312), (772, 304), (802, 366)], (160, 90, 70), 2)
    mesa(mid, [(30, 366), (58, 318), (132, 308), (164, 366)], (176, 104, 78), 3)
    mesa(mid, [(850, 366), (872, 300), (942, 296), (984, 330), (1000, 366)], (164, 94, 72), 4)
    hills(mid, 384, [(20, 0.008), (10, 0.02)], make_ramp((206, 170, 118)), 9, 0.3, 40)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 376, (210, 176, 122), 2, 0.4, 0.07)
    rnd = random.Random(2)
    cr = make_ramp((84, 124, 78))
    for x in (90, 340, 620, 870):
        cactus(g, x, rnd.uniform(396, 414), rnd.uniform(40, 58), cr)
    for _ in range(18):
        x, y = rnd.uniform(0, 1000), rnd.uniform(386, 436)
        s = rnd.uniform(3, 8)
        ep(g, x, y, s * 1.4, s, make_ramp((150, 120, 92)), fur=0.3, seed=int(x), rim=0.2)
    blades(g, 376, gr, 80, 5, 3, 6)
    fg = Canvas(1000, 440)
    for x, s in ((120, 12), (540, 16), (900, 10)):
        ep(fg, x, 438, s * 1.6, s, make_ramp((120, 92, 72)), fur=0.4, seed=x, rim=0.2)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_moon():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 380, (3, 3, 14), (26, 20, 52))
    sky.poly([(0, 380), (1000, 380), (1000, 440), (0, 440)], (26, 20, 52, 255))
    pix = sky.im.load()
    for y in range(0, min(sky.h, int(300 * sky.k))):
        for x in range(sky.w):
            ux, uy = x / sky.k, y / sky.k
            if abs(ux * 0.35 + uy - 230) < 80:
                n = fbm(ux * 0.012, uy * 0.02, 12)
                a = max(0.0, n - 0.48) * (1 - abs(ux * 0.35 + uy - 230) / 80) * 1.1
                if a > 0:
                    r, g_, b, _ = pix[x, y]
                    pix[x, y] = (min(255, int(r + 70 * a)), min(255, int(g_ + 30 * a)), min(255, int(b + 90 * a)), 255)
    rnd = random.Random(21)
    for _ in range(230):
        v = rnd.choice(((255, 255, 255), (255, 236, 200), (200, 214, 255)))
        sky.put(rnd.uniform(0, 1000), rnd.uniform(0, 360), v + (255,))
    for _ in range(10):
        x, y = rnd.uniform(0, 1000), rnd.uniform(0, 280)
        for dx, dy in ((0, 0), (-3, 0), (3, 0), (0, -3), (0, 3)):
            sky.put(x + dx, y + dy, (255, 255, 255, 255))
    glow(sky, 170, 130, (82, 74, 68), (110, 150, 200), (14, 24, 40))
    er, lr_ = make_ramp((44, 88, 150)), make_ramp((84, 124, 80))
    cx, cy, R = 170, 130, 60

    def earth(x, y, px, py):
        dx, dy = (x - cx) / R, (y - cy) / R
        r2 = min(1.0, dx * dx + dy * dy)
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        t = 0.12 + 0.88 * max(0.0, lam) - 0.2 * r2 ** 3
        land = fbm(x * 0.045, y * 0.045, 31) > 0.55
        cl = fbm(x * 0.06 + 40, y * 0.09, 33) > 0.62
        if cl:
            return pick([(70, 80, 100, 255), (150, 160, 180, 255), (206, 212, 224, 255), (236, 240, 246, 255),
                         (252, 252, 255, 255)], t, px, py)
        return pick(lr_ if land else er, t, px, py)
    sky.paint(ell_pts(cx, cy, R, R, 0, 80), earth, (24, 44, 76, 255))
    mid = Canvas(1000, 440)
    hills(mid, 372, [(36, 0.009), (18, 0.022)], make_ramp((60, 62, 88)), 5, 0.25, 70)
    hills(mid, 392, [(18, 0.012), (8, 0.03)], make_ramp((92, 94, 118)), 6, 0.3, 40)
    g = Canvas(1000, 440)
    craters = [(130, 410, 56, 11), (430, 424, 70, 9), (700, 404, 48, 8), (880, 426, 60, 10), (270, 432, 36, 6)]
    gr = ground_layer(g, 380, (132, 134, 150), 3, 0.5, craters=craters)
    for _ in range(22):
        x, y = rnd.uniform(0, 1000), rnd.uniform(388, 436)
        s = rnd.uniform(2, 6)
        ep(g, x, y, s * 1.4, s, make_ramp((112, 114, 130)), fur=0.3, seed=int(x), rim=0.25)
    fg = Canvas(1000, 440)
    for x, s in ((60, 14), (480, 10), (800, 18), (960, 12)):
        ep(fg, x, 438, s * 1.7, s, make_ramp((70, 72, 90)), fur=0.4, seed=x, rim=0.25)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())




# ============================================================ NOUS ENEMICS
def frog(frame, scale=1.25, base=(104, 150, 78)):
    c = Canvas(100, 80, scale)
    gr, dr, bl = make_ramp(base), make_ramp(tuple(int(v * 0.68) for v in base)), make_ramp((212, 206, 156))
    ep(c, 22, 56, 14, 9, gr, -0.35, fur=0.15, seed=1)
    pp(c, [(6, 64), (30, 66), (36, 71), (4, 71)], gr)
    ep(c, 42, 50, 26, 17, gr, 0.0, fur=0.2, seed=2)
    ep(c, 46, 58, 18, 8, bl, ol=False, rim=0)
    for x, y, r in ((30, 42, 3.2), (42, 37, 2.6), (22, 50, 2.6), (36, 50, 2.2)):
        ep(c, x, y, r, r * 0.8, dr, ol=False, rim=0)
    pp(c, [(54, 56), (61, 56), (63, 70), (53, 70)], gr)
    ep(c, 66, 43, 15, 12, gr, 0.0, fur=0.15, seed=3)
    th = 0.5 + 0.5 * wv(frame, 1)
    ep(c, 70, 53 + th * 0.8, 8, 3.6 + th * 1.5, bl, ol=False, rim=0)
    c.line([(58, 49), (82, 48)], OLC(gr))
    for ex, ey, r in ((61, 32, 6.2), (74, 34, 5.2)):
        ep(c, ex, ey, r, r, gr)
        ep(c, ex + 0.5, ey, r * 0.78, r * 0.78, make_ramp((206, 176, 64)), ol=False, rim=0)
        c.put(ex + 1, ey, (24, 20, 16, 255))
        c.put(ex + 1, ey + 1, (24, 20, 16, 255))
        c.put(ex - 0.5, ey - 1.5, (255, 246, 210, 255))
    return c.result()


def dragonfly(frame):
    c = Canvas(100, 80, 1.25)
    bl = make_ramp((66, 136, 166))
    bands = [(bx, 3, make_ramp((30, 52, 70))) for bx in (10, 19, 28, 37, 46)]
    x0, x1, cy, hw = 0, 56, 47, 4.4
    tilt = -0.06
    ABD = rot(body_pts(x0, x1, cy, hw, 0.8, 1.4, 2.0), x1, cy, tilt)
    c.paint(ABD, sh_abd(x0, x1, cy, hw, 0.8, 1.4, 2.0, tilt, bl, bands, 0.1, True, 3), OLC(bl))
    ep(c, 60, 42, 8, 7.5, make_ramp((92, 158, 120)), fur=0.3, seed=2)
    for lx in (56, 61, 66):
        c.line([(lx, 47), (lx + 1, 53), (lx + 2 + (1 if wv(frame, 1) > 0.3 else 0), 59)], OLC(bl, 0.7))
    ep(c, 71, 41, 7, 6.5, make_ramp((70, 150, 150)))
    ep(c, 72.5, 39, 5.6, 5.6, make_ramp((52, 164, 176)), gloss=True)
    c.put(70.5, 37.5, (240, 255, 250, 255))
    fill, edge = (206, 228, 234, 86), (86, 120, 134, 210)
    wings(c, 59, 36, frame, 44, 7.5, fill, edge, ((100, 78), (126, 54), (150, 32)))
    wings(c, 64, 37, frame, 38, 6.5, fill, edge, ((88, 64), (112, 44), (136, 24)))
    return c.result()


def scorpion(frame, scale=1.0, base=(176, 128, 70), king=False):
    c = Canvas(100, 80, scale)
    r = make_ramp(base)
    dr = make_ramp(tuple(int(v * 0.6) for v in base))
    s = wv(frame, 3)
    for i, bx in enumerate((38, 46, 54, 62)):
        sg = s if i % 2 == 0 else -s
        c.line([(bx, 52), (bx + (i - 1.5) * 3 + sg * 0.4, 58), (bx + (i - 1.5) * 6 + sg, 69)], OLC(r, 0.8))
    path = [(24, 50), (13, 44), (8, 32), (12, 20), (22, 12), (34, 10), (44, 14)]
    for i in range(len(path) - 1, -1, -1):
        x, y = path[i]
        y += s * 0.5 * (i / 6)
        rad = 6.2 - i * 0.4
        ep(c, x, y, rad, rad * 0.9, r, fur=0.2, seed=20 + i, rim=0.2)
        if king and i % 2 == 1:
            pp(c, [(x - 2, y - rad), (x, y - rad - 5), (x + 2, y - rad)], dr, ol=True)
    sx, sy = path[-1][0] + s * 0.5, path[-1][1] + s * 0.5
    pp(c, [(sx + 2, sy + 1), (sx + 11, sy + 5), (sx + 3, sy + 8)], make_ramp((40, 30, 26)))
    ep(c, 48, 50, 20, 10, r, 0.0, fur=0.25, seed=4)
    for lx in (38, 46, 54):
        c.line([(lx, 42), (lx - 1, 59)], OLC(r))
    ep(c, 67, 48, 9, 8, r, fur=0.2, seed=5)
    eye(c, 70, 44, 1.8, 2.2, tint=(230, 200, 150))
    eye(c, 64, 43, 1.6, 2.0, tint=(230, 200, 150))
    for yy in (47, 53):
        c.line([(72, yy), (80, yy - 3 + s * 0.3), (86, yy - 6)], r[1], 2)
    op = s * 0.6
    pp(c, [(84, 38), (97, 36 + op), (92, 44), (87, 47)], dr)
    pp(c, [(84, 49), (96, 51 - op), (92, 46), (87, 45)], dr)
    if king:
        for k in range(4):
            pp(c, [(30 + k * 9, 41), (32 + k * 9, 33), (35 + k * 9, 41)], dr)
    return c.result()


def scorpion_king(frame):
    return scorpion(frame, 1.7, (112, 52, 44), True)


def centipede(frame):
    c = Canvas(100, 80, 1.3)
    r = make_ramp((158, 62, 46))
    leg = (214, 170, 72, 255)
    segs = 10
    pts = []
    for i in range(segs):
        x = 6 + i * 8.6
        y = 50 + math.sin(i * 0.75 + cyc(frame)) * 3
        pts.append((x, y))
    for x, y in pts:
        ph = x * 0.4 + cyc(frame) * 2
        c.line([(x, y + 4), (x - 2 + math.sin(ph) * 2.5, y + 11)], leg)
        c.line([(x + 2, y + 4), (x + 1 + math.sin(ph + 1.5) * 2.5, y + 11)], leg)
    for i, (x, y) in enumerate(pts):
        ep(c, x, y, 5.6, 5.8, r, fur=0.25, seed=30 + i, tone=0.03 * (i % 2), rim=0.2)
    hx, hy = pts[-1][0] + 7, pts[-1][1]
    ep(c, hx, hy, 7, 6.2, make_ramp((196, 88, 56)), fur=0.15, seed=40)
    pp(c, [(hx + 5, hy + 1), (hx + 12, hy + 5), (hx + 6, hy + 5)], make_ramp((140, 90, 40)))
    eye(c, hx + 3, hy - 1.5, 1.8, 2.0)
    for off in (0, 3):
        c.line([(hx + 2 + off, hy - 5), (hx + 8 + off, hy - 12), (hx + 15 + off, hy - 13)], OLC(r))
    return c.result()


def swallow(frame):
    c = Canvas(100, 80, 1.8)
    bl = make_ramp((46, 60, 108))
    cr = make_ramp((224, 210, 180))
    rd = make_ramp((184, 72, 52))
    pp(c, [(2, 40), (22, 42), (20, 46), (4, 52)], bl)
    pp(c, [(2, 56), (22, 48), (20, 52), (6, 62)], bl)
    tips = ((26, 4), (14, 24), (20, 66))
    tp = (tips[2][0] + (tips[0][0] - tips[2][0]) * wt(frame), tips[2][1] + (tips[0][1] - tips[2][1]) * wt(frame))
    up_ = wt(frame) > 0.4
    pp(c, [(54, 42), (36, 40), (tp[0] - 4, tp[1] + 4 if up_ else tp[1] - 6), tp,
           (tp[0] + 14, tp[1] + (12 if up_ else -10)), (60, 44)], bl)
    ep(c, 40, 47, 24, 10, bl, 0.0, fur=0.12, seed=3)
    ep(c, 42, 52, 18, 5.6, cr, ol=False, rim=0)
    ep(c, 64, 43, 9.5, 8.5, bl, fur=0.1, seed=4)
    ep(c, 66, 48, 5.5, 3.2, rd, ol=False, rim=0)
    pp(c, [(72, 42), (84, 44.5), (72, 47)], make_ramp((206, 170, 70)))
    eye(c, 66, 40.5, 2.3, 2.6)
    return c.result()


def hornet_guard(frame):
    return bee(HORNET, frame)


# ================================================================ TORRES NOVES
def swamp_base():
    c = Canvas(180, 150)
    mud = make_ramp((92, 98, 62))
    shadow_ell(c, 90, 138, 86, 7)
    wr = make_ramp((70, 110, 118))

    def water(x, y, px, py):
        t = 0.55 + math.sin(x * 0.4 + y * 0.9) * 0.12 - 0.2 * (y - 128) / 12
        return pick(wr, t, px, py)
    c.paint(ell_pts(120, 134, 50, 9), water, OLC(mud, 0.6))
    pts = ell_pts(70, 120, 66, 58)

    def fn(x, y, px, py):
        dx, dy = (x - 70) / 66, (y - 120) / 58
        r2 = min(1.0, dx * dx + dy * dy)
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        t = 0.2 + 0.8 * max(0.0, lam) - 0.25 * r2 ** 3 + (fbm(x * 0.2, y * 0.2, 6) - 0.5) * 0.6
        if fbm(x * 0.06, y * 0.06, 9) > 0.58:
            return pick(make_ramp((78, 120, 56)), t + 0.05, px, py)
        return pick(mud, t, px, py)
    c.paint(pts, fn, OLC(mud, 0.6))
    c.im.paste((0, 0, 0, 0), (0, int(134 * c.k), c.w, c.h))
    dk = make_ramp((30, 28, 20))
    arch = [(46, 134), (46, 118), (54, 108), (70, 104), (86, 108), (94, 118), (94, 134)]
    c.paint(arch, lambda x, y, px, py: pick(dk, 0.45 - 0.25 * (134 - y) / 30, px, py), OLC(mud, 0.6))
    for ex in (62, 78):
        c.put(ex, 118, (232, 200, 80, 255))
    for rx_, h in ((132, 56), (142, 44), (152, 62), (162, 40), (26, 50), (14, 38)):
        c.line([(rx_, 134), (rx_ - 1, 134 - h)], (86, 116, 62, 255))
        ep(c, rx_ - 1, 134 - h - 3, 2.4, 6, make_ramp((104, 70, 46)), rim=0.2)
    for lx, ly in ((120, 132), (140, 133)):
        ep(c, lx, ly, 8, 2.6, make_ramp((74, 124, 66)), ol=False, rim=0)
    return c.result()


def crystal(c, x, y, h, w, tilt, base, seed=1):
    r = make_ramp(base)
    tx = x + tilt
    pts = [(x - w / 2, y), (x - w / 2 + tilt * 0.25, y - h * 0.78), (tx, y - h), (x + w / 2 + tilt * 0.25, y - h * 0.78),
           (x + w / 2, y)]

    def fn(xx, yy, px, py):
        cx = x + tilt * ((y - yy) / h)
        u = (xx - cx) / (w / 2)
        t = 0.34 if u > 0.1 else (0.8 - 0.1 * abs(u) if u < -0.1 else 0.58)
        t += 0.18 * ((y - yy) / h) + (h2(px, py, seed) - 0.5) * 0.08
        return pick(r, t, px, py)
    c.paint(pts, fn, OLC(r, 0.55))
    c.line([(x - w / 2 + 1, y - 2), (x - w / 2 + tilt * 0.25 + 1, y - h * 0.76)], r[4])


def crystal_base():
    c = Canvas(170, 160)
    shadow_ell(c, 85, 150, 78, 6)
    glow_l = c.layer()
    gd = ImageDraw.Draw(glow_l)
    for rr, a in ((70, 22), (54, 30), (38, 40)):
        gd.polygon(c.P(ell_pts(85, 96, rr, rr * 0.9)), fill=(160, 110, 230, a))
    c.comp(glow_l)
    rock = make_ramp((70, 62, 84))
    c.paint(ell_pts(85, 142, 70, 14), lambda x, y, px, py: pick(rock, 0.5 + (fbm(x * .2, y * .2, 2) - 0.5) * .6 - 0.2 * (y - 130) / 24, px, py),
            OLC(rock, 0.6))
    for (x, h, w, tl, col) in ((30, 52, 18, -8, (96, 130, 214)), (140, 60, 20, 9, (196, 100, 190)),
                               (58, 80, 24, -6, (140, 96, 214)), (112, 92, 26, 8, (110, 120, 220)),
                               (84, 124, 34, 2, (170, 110, 232)), (46, 38, 14, -12, (200, 110, 200)),
                               (126, 40, 14, 10, (96, 150, 220))):
        crystal(c, x, 142 + (3 if h < 60 else 0), h, w, tl, col, int(x))
    return c.result()


def volcano_base():
    c = Canvas(180, 190)
    shadow_ell(c, 90, 184, 84, 6)
    rock = make_ramp((70, 60, 66))
    lava = [(120, 28, 14, 255), (190, 56, 20, 255), (244, 120, 36, 255), (255, 190, 80, 255), (255, 236, 160, 255)]
    pts = [(14, 184), (52, 110), (66, 58), (84, 30), (100, 30), (116, 58), (130, 110), (166, 184)]

    def fn(x, y, px, py):
        u = (x - 90) / 76
        z = math.sqrt(max(0.0, 1 - u * u))
        lam = u * LIGHT[0] * 1.1 + z * LIGHT[2] * 1.3
        t = 0.2 + 0.8 * max(0.0, lam) + (fbm(x * 0.12, y * 0.09, 5) - 0.5) * 0.7 - 0.2 * abs(u) ** 3
        ridge = abs(fbm(x * 0.05 + 3, y * 0.07, 8) - 0.5)
        if ridge < 0.022 and y > 44:
            return pick(lava, 0.55 + (0.022 - ridge) * 18, px, py)
        return pick(rock, t, px, py)
    c.paint(pts, fn, OLC(rock, 0.5))
    c.paint(ell_pts(92, 30, 17, 6), lambda x, y, px, py: pick(lava, 0.6 + (30 - y) * 0.05 + (h2(px, py, 2) - 0.5) * 0.3, px, py),
            (60, 24, 14, 255))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for i in range(6):
        ld.polygon(c.P(ell_pts(88 + i * 4 + (i % 2) * 3, 22 - i * 4.5, 6 + i * 1.8, 5 + i * 1.3)), fill=(70, 66, 74, 110 - i * 14))
    c.comp(lay)
    return c.result()


def tower_base():
    c = Canvas(170, 210)
    shadow_ell(c, 85, 204, 70, 5)
    st = make_ramp((126, 128, 142))
    body = [(48, 204), (52, 70), (122, 70), (126, 204)]

    def brick(x, y, px, py):
        row = int((y - 70) / 9)
        off = 7 if row % 2 else 0
        col = int((x + off) / 14)
        u = (x - 87) / 40
        z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
        lam = u * LIGHT[0] * 1.2 + z * LIGHT[2] * 1.2
        t = 0.2 + 0.8 * max(0.0, lam) - 0.15 * abs(u) ** 3
        t += (h2(col, row, 4) - 0.5) * 0.22 + (fbm(x * 0.3, y * 0.3, 3) - 0.5) * 0.25
        if (y - 70) % 9 < 1.2 or (x + off) % 14 < 1.2:
            t -= 0.28
        return pick(st, t, px, py)
    c.paint(body, brick, OLC(st, 0.5))
    for i in range(5):
        x = 48 + i * 17
        pp(c, [(x, 70), (x, 56), (x + 11, 56), (x + 11, 70)], st)
    for wy, glow_ in ((98, True), (140, False)):
        arch = [(78, wy + 22), (78, wy + 8), (82, wy), (92, wy), (96, wy + 8), (96, wy + 22)]
        wr = make_ramp((236, 190, 80)) if glow_ else make_ramp((40, 36, 48))
        c.paint(arch, lambda x, y, px, py, wr=wr: pick(wr, 0.7 - 0.3 * (y - 98) / 26, px, py), OLC(st, 0.4))
    c.line([(87, 56), (87, 18)], (60, 62, 74, 255))
    c.poly([(84, 18), (87, 8), (90, 18)], (60, 62, 74, 255))
    lay = c.layer()
    ImageDraw.Draw(lay).polygon(c.P(ell_pts(87, 10, 8, 8)), fill=(190, 210, 255, 90))
    c.comp(lay)
    for lx, ly, rr in ((30, 200, 8), (140, 198, 10), (22, 204, 5)):
        ep(c, lx, ly, rr * 1.4, rr * 0.8, st, fur=0.3, seed=lx)
    for x in (54, 70, 106, 118):
        c.line([(x, 80), (x + 1, 120)], (74, 110, 62, 255))
    return c.result()


# ============================================================ JEFE FINAL: VESPA REINA
QUEEN = dict(HORNET, abd_col=(184, 70, 40), bands=[(14, 6, (54, 28, 22)), (24, 6, (54, 28, 22)),
                                                    (34, 6, (54, 28, 22)), (44, 5, (54, 28, 22))],
             thx_col=(58, 30, 24), head_col=(204, 96, 44), eye_col=(110, 14, 10), scale=3.5,
             wing_fill=(150, 100, 70, 118), wing_edge=(80, 44, 24, 230), wing_len=46, wing_w=14)


def queen_lair(phase, frame):
    c = Canvas(420, 400)
    paper = (156, 132, 100)
    # niu enorme de fons
    for i in range(12, -1, -1):
        yy = 150 + i * 18
        t = (yy - 262) / 130
        rx = 170 * math.sqrt(max(0.05, 1 - t * t))
        base = (150, 126, 96) if i % 2 == 0 else (126, 104, 78)
        ep(c, 262, yy + 8, rx, 17, make_ramp(base), fur=0.55, seed=70 + i, tone=-0.05 + 0.02 * (12 - i) / 12, rim=0.15)
    dk = make_ramp((26, 18, 14))
    c.paint(ell_pts(300, 330, 42, 36), lambda x, y, px, py: pick(dk, 0.4 - 0.2 * (y - 300) / 60, px, py),
            OLC(make_ramp(paper), 0.4))
    # esquerdes segons la fase
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    cracks = [[(250, 170), (262, 200), (254, 230), (270, 262)], [(330, 190), (318, 224), (336, 252)],
              [(210, 280), (232, 296), (226, 320)], [(300, 150), (292, 176), (306, 196)]]
    if phase >= 1:
        for pts in cracks[:2 + (phase - 1) * 2]:
            ld.line(c.P(pts), fill=(36, 22, 16, 255), width=2)
            if phase == 2:
                ld.line(c.P([(x + 1.5, y) for x, y in pts]), fill=(238, 120, 48, 220), width=1)
    c.comp(lay)
    # reina
    if phase == 2:
        aura = c.layer()
        ad = ImageDraw.Draw(aura)
        for rr, a in ((120, 26), (100, 34), (80, 44)):
            ad.polygon(c.P(ell_pts(118, 150, rr, rr * 0.8)), fill=(230, 70, 40, a))
        c.comp(aura)
    q = bee(dict(QUEEN, eye_col=(150, 18, 12) if phase else (84, 20, 16)), frame)
    q = q.transpose(Image.FLIP_LEFT_RIGHT)
    qx, qy = 0, int(58)
    c.im.alpha_composite(q, (qx, qy))
    # corona i ulls brillants
    hx = qx + q.width - (70 + 2.6) * QUEEN["scale"] * F
    hy = qy + (43 - 0.8) * QUEEN["scale"] * F
    gold = make_ramp((226, 188, 70))
    for k in range(5):
        bx = hx - 15 + k * 7
        h_ = 20 if k % 2 == 0 else 12
        pp(c, [(bx / c.k, (hy - 14) / c.k), ((bx + 3.5) / c.k, (hy - 14 - h_) / c.k), ((bx + 7) / c.k, (hy - 14) / c.k)], gold)
    if phase:
        glow = c.layer()
        gd = ImageDraw.Draw(glow)
        for rr, a in ((12, 70), (8, 130)):
            gd.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), fill=(255, 60, 40, a))
        c.comp(glow)
    return c.result()


# ================================================================ PROJECTIL I EFECTES NOUS
def proj_tongue():
    c = Canvas(16, 16)
    ep(c, 8, 8, 5.4, 4.2, make_ramp((214, 110, 120)), ol=True, rim=0.1)
    return c.result()


def fx_lava_frames(n=5):
    out = []
    for i in range(n):
        im, d = _fx(44, 84)
        t = (i + 1) / n
        h = int(10 + t * 64 * (1 if i < 4 else 0.7))
        a = 255 if i < 4 else 120
        w = 9 + (1 - abs(0.5 - t) * 1.4) * 8
        d.polygon([(22 - w, 84), (22 - w * 0.5, 84 - h), (22 + w * 0.5, 84 - h), (22 + w, 84)], fill=(230, 90, 30, a))
        d.polygon([(22 - w * 0.55, 84), (22 - w * 0.25, 84 - h * 0.9), (22 + w * 0.25, 84 - h * 0.9), (22 + w * 0.55, 84)],
                  fill=(255, 190, 80, a))
        d.ellipse((22 - w, 78, 22 + w, 86), fill=(255, 220, 130, a))
        rnd = random.Random(i)
        for _ in range(7):
            x, y = 22 + rnd.uniform(-w, w) * 1.4, 84 - rnd.uniform(0.3, 1.1) * h
            d.rectangle((x, y, x + 1, y + 1), fill=(255, 210, 110, a))
        out.append(im)
    return out


def fx_bolt_frames(n=4):
    out = []
    rnd = random.Random(7)
    pts = [(15, 0)]
    for k in range(1, 9):
        pts.append((15 + rnd.uniform(-9, 9), k * 13.5))
    for i in range(n):
        im, d = _fx(34, 120)
        a = 255 if i < 3 else 110
        d.line([(x + 2, y) for x, y in pts], fill=(150, 170, 255, a // 2), width=5)
        d.line(pts, fill=(236, 244, 255, a), width=2)
        d.ellipse((6, 108, 28, 120), fill=(230, 240, 255, a // 2))
        if i == 1:
            d.line([pts[4], (pts[4][0] + 9, pts[4][1] + 22)], fill=(236, 244, 255, a), width=1)
        out.append(im)
    return out


def fx_flames(n=4):
    out = []
    for i in range(n):
        im, d = _fx(20, 30)
        for bx, ph in ((6, 0.0), (13, 0.4)):
            t = (i / n + ph) % 1.0
            y = 26 - t * 18
            r = 3.4 * (1 - t * 0.6)
            d.ellipse((bx - r, y - r * 1.4, bx + r, y + r), fill=(246, 130, 40, 230))
            d.ellipse((bx - r * 0.5, y - r * 0.6, bx + r * 0.5, y + r * 0.6), fill=(255, 220, 120, 240))
        out.append(im)
    return out


def fx_sting_rain(n=5):
    out = []
    for i in range(n):
        im, d = _fx(34, 96)
        if i < 3:
            y = 10 + i * 30
            d.polygon([(17, y + 24), (13, y), (21, y)], fill=(48, 30, 24, 255))
            d.line([(17, y - 10), (17, y)], fill=(230, 100, 60, 180), width=1)
        else:
            a = 255 - (i - 3) * 110
            d.polygon([(17, 92), (12, 70), (22, 70)], fill=(48, 30, 24, a))
            for k in range(8):
                ang = k * math.pi / 4
                d.line([(17, 88), (17 + math.cos(ang) * (10 + i * 3), 88 + math.sin(ang) * (6 + i * 2))],
                       fill=(240, 120, 70, a), width=1)
        out.append(im)
    return out


def build_fx2():
    out = {"fx_lava": fx_lava_frames(), "fx_bolt": fx_bolt_frames(), "fx_burn": fx_flames(),
           "fx_stinger": fx_sting_rain()}
    return {k: [up(f) for f in v] for k, v in out.items()}


ENEMY_FUNCS.update(dict(frog=frog, dragonfly=dragonfly, scorpion=scorpion, scorpion_king=scorpion_king,
                        centipede=centipede, swallow=swallow, fireant=fireant))


# ================================================================ FONS NOUS
def fill_rect(c, y0, y1, col):
    c.poly([(0, y0), (1000, y0), (1000, y1), (0, y1)], col + (255,))


def bg_swamp():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (84, 108, 102), (178, 192, 152))
    fill_rect(sky, 340, 440, (178, 192, 152))
    glow(sky, 760, 110, (74, 54, 38), (240, 236, 190), (16, 28, 48))
    ep(sky, 760, 110, 26, 26, make_ramp((244, 238, 196)), ol=False, rim=0, tone=0.5)
    mid = Canvas(1000, 440)
    hills(mid, 352, [(16, 0.01), (8, 0.03)], make_ramp((86, 108, 94)), 1, 0.2, 40)
    trunk, leaf = make_ramp((62, 58, 44)), make_ramp((50, 82, 60))
    rnd = random.Random(3)
    for x in range(30, 1000, 120):
        x += rnd.randint(-20, 20)
        top = rnd.randint(190, 250)
        pp(mid, [(x - 9, 384), (x - 4, top), (x + 4, top), (x + 9, 384)], trunk, ol=False, fur=0.3, seed=x)
        for dx, dy, rx, ry in ((0, 0, 34, 16), (-24, 8, 22, 12), (24, 10, 24, 12)):
            ep(mid, x + dx, top + dy, rx, ry, leaf, fur=0.4, seed=x + dx, ol=False, rim=0.2)
        for k in range(9):
            mx = x - 30 + k * 7
            mid.line([(mx, top + 8), (mx + rnd.uniform(-1, 1), top + 8 + rnd.uniform(14, 40))], (116, 136, 98, 255))
    lay = mid.layer()
    ld = ImageDraw.Draw(lay)
    for k in range(60):
        ld.rectangle((0, int((330 + k) * mid.k), lay.size[0], int((331 + k) * mid.k)), fill=(190, 204, 180, int(78 * (1 - abs(k - 30) / 30))))
    mid.comp(lay)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 374, (86, 90, 58), 4, 0.6)
    wr = make_ramp((74, 112, 116))
    for x, y, rx in ((120, 410, 70), (400, 424, 90), (700, 408, 60), (900, 428, 80)):
        g.paint(ell_pts(x, y, rx, 9), lambda xx, yy, px, py: pick(wr, 0.55 + math.sin(xx * 0.5 + yy) * 0.1 - 0.2 * (yy - y) / 9, px, py), OLC(gr, 0.7))
    blades(g, 374, gr, 160, 6)
    fg = Canvas(1000, 440)
    for x in range(10, 1000, 34):
        r_ = random.Random(x)
        h = r_.uniform(36, 70)
        fg.line([(x, 440), (x + r_.uniform(-3, 3), 440 - h)], (50, 76, 44, 255))
        if r_.random() < 0.5:
            ep(fg, x, 440 - h - 4, 2.2, 7, make_ramp((104, 70, 46)), rim=0.2)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_cave():
    sky = Canvas(1000, 440)
    wall = make_ramp((70, 58, 88))
    sky.paint([(0, 0), (1000, 0), (1000, 440), (0, 440)],
              lambda x, y, px, py: pick(wall, 0.42 - 0.22 * y / 440 + (fbm(x * 0.02, y * 0.03, 1) - 0.5) * 0.7 + (fbm(x * 0.12, y * 0.12, 4) - 0.5) * 0.2, px, py), None)
    rnd = random.Random(8)
    for _ in range(14):
        x = rnd.uniform(0, 1000)
        h = rnd.uniform(40, 110)
        w = rnd.uniform(14, 30)
        pp(sky, [(x - w, 0), (x, h), (x + w, 0)], make_ramp((52, 42, 68)), ol=False, fur=0.3, seed=int(x))
    for x, y, col in ((200, 150, (170, 110, 230)), (700, 120, (110, 150, 230)), (480, 190, (220, 120, 200))):
        glow(sky, x, y, (50, 36, 24), col, (14, 22, 34))
        crystal(sky, x, y + 10, 30, 10, -4, col, int(x))
        crystal(sky, x + 14, y + 12, 22, 8, 5, col, int(x) + 1)
    mid = Canvas(1000, 440)
    hills(mid, 378, [(40, 0.012), (24, 0.03)], make_ramp((52, 44, 70)), 2, 0.3, 60)
    for x, col in ((140, (150, 100, 230)), (420, (110, 140, 226)), (610, (210, 110, 200)), (860, (150, 100, 230))):
        glow(mid, x, 360, (60, 44, 28), col, (12, 20, 30))
        for dx, h, w, tl in ((-14, 34, 11, -5), (0, 52, 14, 2), (14, 30, 10, 6)):
            crystal(mid, x + dx, 384, h, w, tl, col, x + dx)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (76, 68, 94), 5, 0.6)
    rr = make_ramp((92, 84, 112))
    for _ in range(20):
        x, y = rnd.uniform(0, 1000), rnd.uniform(388, 436)
        s = rnd.uniform(2, 6)
        ep(g, x, y, s * 1.5, s, rr, fur=0.3, seed=int(x), rim=0.25)
    for x, col in ((70, (170, 110, 230)), (520, (110, 150, 230)), (930, (220, 120, 200))):
        crystal(g, x, 432, 22, 8, 3, col, x)
    fg = Canvas(1000, 440)
    st = make_ramp((36, 30, 50))
    for x in range(20, 1000, 110):
        w = random.Random(x).uniform(10, 22)
        pp(fg, [(x - w, 440), (x, 440 - random.Random(x + 1).uniform(24, 56)), (x + w, 440)], st, ol=False, fur=0.3, seed=x)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_volcano():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 380, (26, 12, 16), (200, 88, 38))
    fill_rect(sky, 380, 440, (200, 88, 38))
    pix = sky.im.load()
    for y in range(0, int(300 * sky.k)):
        for x in range(sky.w):
            n = fbm(x / sky.k * 0.01, y / sky.k * 0.02, 12)
            if n > 0.5:
                a = (n - 0.5) * 1.6 * (1 - y / (300 * sky.k) * 0.6)
                r, g_, b, _ = pix[x, y]
                pix[x, y] = (int(r * (1 - a * 0.55)), int(g_ * (1 - a * 0.6)), int(b * (1 - a * 0.5)), 255)
    mid = Canvas(1000, 440)
    rock = make_ramp((54, 42, 50))
    lava = [(120, 28, 14, 255), (190, 56, 20, 255), (244, 120, 36, 255), (255, 190, 80, 255), (255, 236, 160, 255)]
    for (x0, apex, x1, ap_y) in ((60, 220, 480, 170), (520, 800, 1020, 200)):
        pts = [(x0, 392), (apex - 70, 260), (apex - 14, ap_y), (apex + 14, ap_y), (apex + 70, 262), (x1, 392)]

        def fn(x, y, px, py, apex=apex):
            u = (x - apex) / 220
            t = 0.5 - 0.26 * abs(u) - 0.1 * (y - 170) / 220 + (fbm(x * 0.05, y * 0.06, 5) - 0.5) * 0.45
            if abs(fbm(x * 0.03 + 3, y * 0.05, 8) - 0.5) < 0.016 and y > ap_y + 12:
                return pick(lava, 0.55, px, py)
            return pick(rock, t, px, py)
        mid.paint(pts, fn, None)
        glow(mid, apex, ap_y + 4, (46, 32, 20), (255, 140, 50), (30, 46, 70))
    hills(mid, 396, [(16, 0.012), (8, 0.03)], make_ramp((42, 34, 42)), 6, 0.3, 40)
    g = Canvas(1000, 440)
    ramp = make_ramp((58, 50, 58))

    def gfn(x, y, px, py):
        t = 0.5 - 0.2 * (y - 378) / 62 + (fbm(x * 0.05, y * 0.14, 3) - 0.5) * 0.55
        crack = abs(fbm(x * 0.035 + 9, y * 0.1, 11) - 0.5)
        if crack < 0.018:
            return pick(lava, 0.4 + (0.018 - crack) * 30, px, py)
        return pick(ramp, t, px, py)
    g.paint([(0, 378), (1000, 378), (1000, 440), (0, 440)], gfn, None)
    g.line([(0, 378), (1000, 378)], ramp[4])
    rnd = random.Random(9)
    for _ in range(16):
        x, y = rnd.uniform(0, 1000), rnd.uniform(388, 436)
        s = rnd.uniform(2, 6)
        ep(g, x, y, s * 1.5, s, make_ramp((74, 62, 70)), fur=0.3, seed=int(x), rim=0.25)
    fg = Canvas(1000, 440)
    for x, s in ((90, 16), (520, 12), (860, 18)):
        ep(fg, x, 438, s * 1.8, s, make_ramp((38, 30, 38)), fur=0.4, seed=x, rim=0.25)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def bg_storm():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 380, (24, 28, 42), (98, 106, 126))
    fill_rect(sky, 380, 440, (98, 106, 126))
    pix = sky.im.load()
    for y in range(0, int(300 * sky.k)):
        for x in range(sky.w):
            n = fbm(x / sky.k * 0.008, y / sky.k * 0.018, 21)
            a = max(0.0, n - 0.44) * 1.5
            if a > 0:
                r, g_, b, _ = pix[x, y]
                v = int(40 * a)
                pix[x, y] = (min(255, r + v), min(255, g_ + v), min(255, b + int(v * 1.2)), 255)
    mid = Canvas(1000, 440)
    hills(mid, 342, [(46, 0.008), (22, 0.02)], make_ramp((50, 56, 72)), 3, 0.3, 80)
    cliff = make_ramp((44, 48, 62))
    rnd = random.Random(5)
    for x in range(40, 1000, 190):
        w = rnd.uniform(50, 80)
        h = rnd.uniform(70, 140)
        pts = [(x - w, 392), (x - w * 0.7, 392 - h * 0.6), (x - w * 0.3, 392 - h), (x + w * 0.2, 392 - h * 0.85),
               (x + w * 0.6, 392 - h * 0.4), (x + w, 392)]
        pp(mid, pts, cliff, ol=False, fur=0.4, seed=x)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 376, (60, 72, 64), 7, 0.55)
    wr = make_ramp((86, 100, 122))
    for x, y, rx in ((160, 414, 60), (480, 424, 80), (820, 410, 70)):
        g.paint(ell_pts(x, y, rx, 7), lambda xx, yy, px, py: pick(wr, 0.6 + math.sin(xx * 0.6) * 0.08, px, py), OLC(gr, 0.7))
    blades(g, 376, gr, 200, 8, 4, 9)
    fg = Canvas(1000, 440)
    for x in range(-4, 1000, 9):
        r_ = random.Random(x)
        h = r_.uniform(8, 20)
        fg.line([(x, 440), (x + r_.uniform(-3, 3), 440 - h)], (30, 42, 38, 255))
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def hex_edge(x, y, s):
    q = (x * 0.5773502692 - y / 3) / s
    r = (y * 2 / 3) / s
    cx_, cz = q, r
    cy_ = -cx_ - cz
    rx, ry, rz = round(cx_), round(cy_), round(cz)
    dx, dy, dz = abs(rx - cx_), abs(ry - cy_), abs(rz - cz)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    d = max(abs(cx_ - rx), abs(cy_ - ry), abs(cz - rz))
    return min(1.0, d * 2.0), (rx, rz)


def bg_lair():
    sky = Canvas(1000, 440)
    paper = make_ramp((124, 98, 70))

    def wall(x, y, px, py):
        e, cell = hex_edge(x, y, 30)
        t = 0.62 - 0.4 * e ** 2 + (h2(cell[0], cell[1], 3) - 0.5) * 0.18 - 0.22 * y / 440
        t += (fbm(x * 0.1, y * 0.1, 2) - 0.5) * 0.18
        if e < 0.34:
            t -= 0.22
        return pick(paper, t, px, py)
    sky.paint([(0, 0), (1000, 0), (1000, 440), (0, 440)], wall, None)
    lay = sky.layer()
    ImageDraw.Draw(lay).rectangle((0, 0, lay.size[0], lay.size[1]), fill=(20, 12, 8, 120))
    sky.comp(lay)
    mid = Canvas(1000, 440)
    pr = make_ramp((106, 84, 60))
    for x, w in ((60, 46), (330, 38), (610, 50), (900, 40)):
        pts = [(x - w, 392), (x - w * 0.8, 40), (x + w * 0.8, 40), (x + w, 392)]

        def fn(xx, yy, px, py, x=x, w=w):
            u = (xx - x) / w
            z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
            t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] + z * LIGHT[2]) + (fbm(xx * 0.4, yy * 0.04, 7) - 0.5) * 0.45
            return pick(pr, t - 0.1, px, py)
        mid.paint(pts, fn, None)
        for k in range(5):
            yy = 80 + k * 60
            mid.paint(ell_pts(x, yy, w * 0.4, 7), lambda xx, yy_, px, py: pick(make_ramp((24, 16, 12)), 0.4, px, py), (60, 44, 30, 255))
    g = Canvas(1000, 440)
    gr = ground_layer(g, 380, (116, 94, 68), 11, 0.5)
    dk = make_ramp((30, 20, 16))
    for x, y in ((100, 410), (260, 424), (440, 412), (620, 428), (790, 410), (930, 426)):
        g.paint(ell_pts(x, y, 20, 5), lambda xx, yy, px, py: pick(dk, 0.45, px, py), (74, 54, 38, 255))
    fg = Canvas(1000, 440)
    for x in range(30, 1000, 130):
        r_ = random.Random(x)
        fg.line([(x, 0), (x + r_.uniform(-4, 4), r_.uniform(40, 90))], (60, 42, 30, 255), 2)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


# ============================================================ MÉS ENEMICS
def snail(frame):
    c = Canvas(100, 80, 1.3)
    br, sh = make_ramp((124, 134, 98)), make_ramp((178, 120, 74))
    st = 1.5 + 1.5 * wv(frame, 1)
    ep(c, 40, 61, 30 + st, 8, br, fur=0.2, seed=1)
    ep(c, 70 + st, 52, 9, 8, br)
    for dx in (2, 8):
        x0 = 70 + st + dx
        c.line([(x0, 46), (x0 + 2, 36 + wv(frame, 1.2))], OLC(br))
        ep(c, x0 + 2, 35 + wv(frame, 1.2), 2.0, 2.0, make_ramp((30, 28, 24)), ol=False, rim=0)
    ep(c, 34, 40, 22, 20, sh, 0.0, fur=0.12, gloss=True, seed=2)
    pts = [(34 + math.cos(t * 0.35) * (1.5 + t * 0.32) * 0.9, 40 + math.sin(t * 0.35) * (1.5 + t * 0.32) * 0.9)
           for t in range(60)]
    c.line(pts, OLC(sh, 0.9))
    return c.result()


def crab(frame, scale=1.2, base=(206, 96, 64)):
    c = Canvas(100, 80, scale)
    r = make_ramp(base)
    s = wv(frame, 3)
    for i, bx in enumerate((32, 40, 48, 56)):
        sg = s * (1 if i % 2 else -1)
        c.line([(bx, 56), (bx - 3 + sg * 0.4, 62), (bx - 7 + sg, 70)], OLC(r, 0.8))
    ep(c, 48, 52, 24, 13, r, 0.0, fur=0.2, seed=3)
    c.line([(60, 43), (60, 36)], OLC(r))
    c.line([(67, 43), (68, 36)], OLC(r))
    for ex in (60, 68):
        ep(c, ex, 34, 2.4, 2.4, make_ramp((240, 236, 220)), ol=True, rim=0)
        c.put(ex + 0.5, 34, (20, 18, 18, 255))
    op = 2 + 2 * wv(frame, 1)
    c.line([(70, 52), (80, 44), (86, 38)], r[1], 3)
    pp(c, [(84, 30), (97, 28 + op), (93, 37), (86, 39)], r)
    pp(c, [(84, 41), (97, 43 - op), (93, 37), (86, 36)], r)
    c.line([(68, 58), (76, 56), (80, 52)], r[1], 2)
    pp(c, [(78, 47), (88, 46 + op * 0.5), (84, 52)], make_ramp(tuple(int(v * 0.85) for v in base)))
    return c.result()


def mosquito(frame):
    c = Canvas(100, 80, 1.1)
    gr = make_ramp((116, 106, 96))
    x0, x1, cy, hw = 4, 48, 47, 4.2
    bands = [(bx, 2.5, make_ramp((226, 222, 214))) for bx in (14, 22, 30, 38)]
    ABD = rot(body_pts(x0, x1, cy, hw, 0.7, 1.4, 2.0), x1, cy, -0.12)
    c.paint(ABD, sh_abd(x0, x1, cy, hw, 0.7, 1.4, 2.0, -0.12, gr, bands, 0.15, False, 3), OLC(gr))
    for lx in (50, 55, 60):
        jj = wv(frame, 3) * (1 if lx % 2 else -1)
        c.line([(lx, 47), (lx - 6, 58), (lx - 8 + jj, 74)], OLC(gr, 0.7))
    ep(c, 54, 42, 6.5, 6, gr, fur=0.3, seed=2)
    ep(c, 64, 42, 5, 4.8, gr)
    eye(c, 65, 41, 2.4, 2.8, tint=(230, 200, 190))
    c.line([(68, 44), (88, 51)], OLC(gr), 1)
    wings(c, 53, 36, frame, 34, 6, (206, 214, 222, 90), (100, 108, 120, 210), ((100, 76), (124, 52), (150, 30)))
    return c.result()


def bat(frame):
    c = Canvas(100, 80, 1.25)
    br, mem = make_ramp((92, 78, 104)), make_ramp((62, 50, 76))
    states = (
        [(52, 44), (44, 40), (28, 6), (38, 16), (46, 8), (54, 22), (60, 36)],
        [(52, 44), (40, 42), (6, 26), (20, 36), (14, 46), (32, 48), (48, 50)],
        [(52, 46), (40, 48), (10, 70), (24, 62), (24, 74), (38, 64), (50, 54)])
    wings_ = lerp_pts(states[2], states[0], wt(frame))
    for off in (7, 0):
        poly = [(x + off * (0.6 if y < 60 else 0.3), y) for x, y in wings_]
        pp(c, poly, mem, fur=0.1, seed=off)
        c.line([poly[0], poly[2]], OLC(mem, 0.9))
        c.line([poly[0], poly[4]], OLC(mem, 0.9))
    ep(c, 52, 46, 9, 7.5, br, fur=0.3, seed=3)
    ep(c, 64, 43, 7, 6.5, br)
    for ex in (62, 67):
        pp(c, [(ex - 2, 38), (ex, 31), (ex + 2, 38)], br)
    c.put(66, 42, (222, 70, 60, 255))
    pp(c, [(66, 47), (68, 47), (67, 50)], make_ramp((236, 232, 220)), ol=False)
    c.line([(50, 52), (49, 58)], OLC(br))
    c.line([(55, 52), (56, 58)], OLC(br))
    return c.result()


def termite(frame):
    c = Canvas(100, 80, 1.0)
    tr = make_ramp((228, 208, 164))
    s = wv(frame, 3)
    for i, bx in enumerate((38, 46, 54)):
        sg = s if i % 2 == 0 else -s
        c.line([(bx, 54), (bx + (i - 1) * 3 + sg * 0.4, 60), (bx + (i - 1) * 6 + sg, 69)], OLC(tr, 0.85))
    ep(c, 24, 50, 17, 10.5, tr, 0.05, fur=0.3, seed=1)
    c.line([(18, 41), (17, 59)], OLC(tr))
    c.line([(26, 41), (25, 59)], OLC(tr))
    ep(c, 49, 48, 9, 7, tr, fur=0.2, seed=2)
    ep(c, 66, 47, 8, 7.2, make_ramp((196, 152, 100)), fur=0.15, seed=3)
    pp(c, [(72, 49), (82, 50), (78, 55)], make_ramp((92, 60, 40)))
    eye(c, 68, 44, 2.0, 2.4)
    c.line([(70, 41), (78, 34), (84, 35)], OLC(tr))
    return c.result()


def locust(frame, base=(124, 142, 66), long_ant=False):
    c = Canvas(100, 80, 1.25)
    gr = make_ramp(base)
    ext = 5 + 5 * wv(frame, 1)
    ep(c, 28, 52, 15, 6.5, gr, -0.55, fur=0.2, seed=2)
    c.line([(18, 44), (8 - ext * 0.3, 56), (4 - ext * 0.5, 68)], OLC(gr, 0.85), 2)
    x0, x1, cy, hw = 12, 54, 46, 7.5
    ABD = rot(body_pts(x0, x1, cy, hw, 0.62, 1.7, 2.2), x1, cy, -0.1)
    c.paint(ABD, sh_abd(x0, x1, cy, hw, 0.62, 1.7, 2.2, -0.1, gr, [], 0.2, False, 4), OLC(gr))
    ep(c, 38, 41, 20, 3.6, make_ramp((168, 150, 86)), -0.06, ol=False, rim=0.1)
    for lx in (50, 56):
        c.line([(lx, 52), (lx + 3, 60), (lx + 5 + ext * 0.2, 70)], OLC(gr, 0.85), 1)
    ep(c, 60, 44, 8.5, 8, gr, fur=0.15, seed=5)
    ep(c, 70, 44, 7.5, 9.5, make_ramp((136, 150, 74)), fur=0.15, seed=6)
    eye(c, 72, 41, 3.2, 4.0, tint=(220, 210, 160))
    al = 1.6 if long_ant else 1.0
    c.line([(72, 36), (72 + 8 * al, 28 - 4 * (al - 1) - wv(frame, 1.2)), (72 + 18 * al, 26 - 8 * (al - 1) + wv(frame, 2))], OLC(gr))
    c.line([(68, 36), (68 + 6 * al, 26), (68 + 14 * al, 22 - 4 * (al - 1) + wv(frame, 1.5, 1.0))], OLC(gr))
    return c.result()


def moth(frame):
    c = Canvas(100, 80, 1.3)
    mr, wr = make_ramp((152, 124, 94)), make_ramp((196, 166, 124))
    states = (
        [(52, 46), (42, 42), (24, 6), (40, 8), (56, 18), (64, 34)],
        [(52, 46), (40, 46), (8, 30), (12, 46), (24, 52), (50, 54)],
        [(52, 48), (40, 50), (12, 74), (28, 76), (44, 68), (56, 56)])
    polys = lerp_pts(states[2], states[0], wt(frame))
    for off in (6, 0):
        poly = [(x + off * 0.5, y) for x, y in polys]
        pp(c, poly, wr, fur=0.35, seed=off + 3)
        mx = sum(p[0] for p in poly[2:5]) / 3
        my = sum(p[1] for p in poly[2:5]) / 3
        ep(c, mx + 4, my + 4, 3.6, 3.6, make_ramp((236, 200, 84)), ol=True, rim=0)
        c.put(mx + 4, my + 4, (30, 24, 20, 255))
    ep(c, 52, 51, 10, 6.4, mr, fur=0.7, seed=4)
    ep(c, 63, 49, 6, 5.5, mr, fur=0.5, seed=5)
    eye(c, 65, 48, 2.2, 2.6, tint=(230, 210, 180))
    for off in (0, 4):
        c.line([(64 + off, 45), (68 + off, 36), (74 + off, 32)], OLC(mr))
    return c.result()


def stag(frame):
    c = Canvas(100, 80, 1.4)
    br = make_ramp((74, 44, 34))
    s = wv(frame, 3)
    for i, bx in enumerate((24, 36, 48)):
        sg = s if i % 2 == 0 else -s
        c.line([(bx, 58), (bx + 4 + sg * 0.4, 64), (bx + 8 + sg, 72)], OLC(br, 0.8), 2)
    ep(c, 38, 46, 26, 15, br, 0, fur=0.12, gloss=True, seed=7)
    c.line([(38, 32), (38, 60)], OLC(br))
    ep(c, 63, 47, 9, 12, make_ramp((58, 36, 28)), fur=0.15, seed=8)
    ep(c, 75, 51, 8, 8, make_ramp((52, 32, 26)))
    op = 2 + 2 * wv(frame, 1)
    pp(c, [(78, 46), (88, 36 - op), (98, 31), (99, 36), (92, 43), (84, 50)], make_ramp((66, 38, 28)))
    pp(c, [(78, 56), (88, 58 + op), (98, 53), (97, 58), (86, 62)], make_ramp((66, 38, 28)))
    pp(c, [(88, 38 - op), (90, 33 - op), (92, 40 - op)], make_ramp((96, 60, 44)), ol=False)
    eye(c, 77, 49, 2.4, 2.8, tint=(230, 190, 140))
    return c.result()


def tarantula(frame):
    return spider(frame, 2.0, (96, 70, 52), (110, 80, 60), (150, 110, 70), 0.7)


def widow(frame):
    return spider(frame, 1.2, (36, 32, 40), (52, 46, 58), (206, 52, 44), 0.25)


def frostbeetle(frame):
    return beetle(frame, 1.35, (86, 126, 168), True)


def mantis_king(frame):
    return mantis(frame, 1.9, (62, 96, 58), True)


def crab_king(frame):
    return crab(frame, 1.9, (150, 54, 44))


# ============================================================ MÉS ABELLES
def _cross(c, frame):
    for dx, dy, w, h in ((30, 41, 8, 3), (32.5, 38.5, 3, 8)):
        pp(c, [(dx, dy), (dx + w, dy), (dx + w, dy + h), (dx, dy + h)], (196, 60, 52), ol=False)


def _giant_mand(c, frame):
    """Mandíbules enormes: s'obren i es tanquen amb el vol i es claven en atacar."""
    pose = 0 if frame < NF else frame - NF + 1
    op = 0.5 + 0.5 * wv(frame, 1, 0.4) if pose == 0 else (1.4 if pose == 1 else -0.2)
    u = 6.5 * op
    col = (40, 34, 36)
    pp(c, [(80, 44 - u * 0.3), (96, 40 - u), (99, 47 - u * 0.7), (93, 52 - u * 0.3), (84, 51)], col)
    pp(c, [(80, 52 + u * 0.3), (95, 55 + u), (97, 61 + u), (86, 59 + u * 0.4)], col)
    c.put(90, 46 - u * 0.5, (150, 142, 130, 255))
    c.put(91, 56 + u * 0.6, (150, 142, 130, 255))


BEES.update({
    "miner": dict(abd=(8, 50, 49, 11), peak=0.6, abd_col=(130, 90, 58),
                  bands=[(22, 4, (200, 164, 112)), (32, 4, (200, 164, 112)), (42, 3.5, (200, 164, 112))],
                  thx=(55, 43, 11, 10), thx_col=(200, 114, 52), fuzz_thx=1, head=(69, 44, 7.5, 8),
                  head_col=(90, 64, 46), scale=1.0, wing_len=32, wing_w=10),
    "woolcarder": dict(abd=(6, 50, 49, 12.5), peak=0.56, n_tail=1.9, abd_col=(40, 38, 38), gloss=True,
                       bands=[(16, 3, (232, 198, 62)), (26, 3, (232, 198, 62)), (36, 3, (232, 198, 62)),
                              (45, 2.5, (232, 198, 62))],
                       thx=(55, 43, 11, 10), thx_col=(218, 182, 66), fuzz_thx=1, head=(69, 44, 7.5, 8),
                       head_col=(52, 48, 42), scale=1.05, wing_len=34, wing_w=11),
    "arctic": dict(abd=(2, 54, 50, 17), peak=0.55, n_tail=2.0, abd_col=(214, 224, 234), fur_abd=0.45, tufts_abd=1,
                   bands=[(34, 12, (112, 150, 196)), (14, 13, (236, 240, 246))],
                   thx=(60, 43, 13, 12), thx_col=(240, 244, 250), fuzz_thx=1, fur_thx=0.7,
                   head=(75, 46, 7.5, 8), head_col=(92, 114, 142), scale=1.25, wing_len=26, wing_w=9, tilt=-0.08,
                   wing_fill=(214, 232, 248, 112), wing_edge=(110, 140, 182, 225)),
    "nurse": dict(abd=(8, 52, 48, 11.5), peak=0.62, abd_col=(236, 224, 172),
                  bands=[(20, 4, (152, 192, 132)), (40, 4, (152, 192, 132))],
                  thx=(56, 43, 10.5, 9.5), thx_col=(216, 198, 142), fuzz_thx=1, head=(70, 44, 7.5, 8),
                  head_col=(164, 144, 104), scale=1.0, extra=_cross, wing_len=33, wing_w=11),
    "giant": dict(abd=(0, 56, 49, 15.5), peak=0.6, n_tail=1.8, abd_col=(42, 40, 48), gloss=True,
                  thx=(60, 43, 13, 12), thx_col=(70, 60, 56), fuzz_thx=1, head=(75, 44, 10, 10),
                  head_col=(46, 42, 46), scale=1.8, extra=_giant_mand, wing_len=42, wing_w=13,
                  heave=0.07, tilt_amp=0.09, leg_amp=4.0, leg_w=2, thx_bob=1.4, head_bob=1.0, wing_blur=1,
                  wing_fill=(124, 114, 134, 118), wing_edge=(66, 58, 72, 225)),
    "guard": dict(abd=(8, 52, 49, 13), peak=0.58, n_tail=1.8, abd_col=(132, 92, 40), gloss=True,
                  bands=[(18, 6, (44, 32, 24)), (30, 6, (44, 32, 24)), (42, 6, (44, 32, 24))],
                  thx=(56, 43, 12, 11), thx_col=(78, 58, 42), fuzz_thx=1, head=(71, 44, 8, 8.5),
                  head_col=(54, 42, 34), scale=1.2, wing_len=32, wing_w=10),
})

ENEMY_FUNCS.update(dict(snail=snail, crab=crab, mosquito=mosquito, bat=bat, termite=termite, locust=locust, moth=moth,
                        stag=stag, tarantula=tarantula, widow=widow, frostbeetle=frostbeetle,
                        mantis_king=mantis_king, crab_king=crab_king))


# ============================================================ MÉS EFECTES
def proj_dust():
    c = Canvas(16, 16)
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, a in ((7.5, 60), (5.5, 130)):
        ld.polygon(c.P(ell_pts(8, 8, r, r)), fill=(214, 190, 130, a))
    c.comp(lay)
    ep(c, 8, 8, 3.4, 3.4, (224, 204, 150), ol=False, rim=0.1)
    return c.result()


def fx_frost_frames(n=4):
    out = []
    for i in range(n):
        im, d = _fx(40, 40)
        cx = cy = 20
        t = (i + 1) / n
        a = int(255 * (1 - 0.18 * i))
        for k in range(6):
            ang = k * math.pi / 3
            L = 6 + t * 12
            x1, y1 = cx + math.cos(ang) * L, cy + math.sin(ang) * L
            d.line([(cx, cy), (x1, y1)], fill=(206, 236, 255, a), width=1)
            mx, my = cx + math.cos(ang) * L * 0.6, cy + math.sin(ang) * L * 0.6
            for sg in (-1, 1):
                d.line([(mx, my), (mx + math.cos(ang + sg * 0.9) * 4, my + math.sin(ang + sg * 0.9) * 4)],
                       fill=(226, 244, 255, a), width=1)
        d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(236, 248, 255, a))
        out.append(im)
    return out


def fx_rock_frames(n=5):
    out = []
    for i in range(n):
        im, d = _fx(40, 96)
        if i < 3:
            y = 6 + i * 26
            d.polygon([(10, y + 18), (14, y + 6), (24, y + 2), (32, y + 10), (30, y + 20), (18, y + 24)], fill=(112, 104, 100, 255),
                      outline=(54, 48, 46, 255))
            d.polygon([(14, y + 8), (22, y + 4), (24, y + 12), (16, y + 14)], fill=(150, 142, 134, 255))
        else:
            a = 255 - (i - 3) * 120
            rnd = random.Random(i)
            for _ in range(10):
                x, y = 20 + rnd.uniform(-14, 14) * (i - 1.5), 84 - rnd.uniform(0, 16) * (i - 1.5)
                d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(176, 164, 150, a))
            d.polygon([(8, 92), (14, 80), (22, 76), (30, 82), (32, 92)], fill=(112, 104, 100, a))
        out.append(im)
    return out


def fx_ice_frames(n=5):
    out = []
    for i in range(n):
        im, d = _fx(46, 70)
        t = (i + 1) / n
        a = 255 if i < 4 else 120
        for x, h, w in ((12, 40, 7), (23, 62, 9), (34, 34, 6)):
            hh = h * min(1.0, t * 1.3)
            d.polygon([(x - w, 68), (x, 68 - hh), (x + w, 68)], fill=(168, 212, 244, a), outline=(90, 140, 190, a))
            d.polygon([(x - w + 2, 68), (x - 1, 68 - hh * 0.9), (x, 68)], fill=(226, 244, 255, a))
        out.append(im)
    return out


def build_fx3():
    out = {"fx_frost": fx_frost_frames(), "fx_rock": fx_rock_frames(), "fx_ice": fx_ice_frames(),
           "fx_muzzle": fx_muzzle_frames()}
    return {k: [up(f) for f in v] for k, v in out.items()}


# ============================================================ NOUS FONS I TORRES (v4)
def palm(c, x, y, h, lean=10):
    tr = make_ramp((112, 84, 56))
    pp(c, [(x - 3, y), (x + lean - 2, y - h), (x + lean + 2, y - h), (x + 3, y)], tr, ol=False, fur=0.3, seed=int(x))
    leaf = make_ramp((64, 124, 70))
    px, py = x + lean, y - h
    for ang in (170, 140, 110, 70, 40, 10):
        pp(c, lens(px, py, ang, 36, 9), leaf, ol=False, fur=0.3, seed=ang)


def bg_beach():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 330, (80, 166, 206), (214, 232, 230))
    fill_rect(sky, 330, 440, (214, 232, 230))
    glow(sky, 200, 90, (70, 52, 40), (255, 244, 196), (20, 34, 60))
    ep(sky, 200, 90, 34, 34, make_ramp((255, 240, 190)), ol=False, rim=0, tone=0.5)
    mid = Canvas(1000, 440)
    hills(mid, 332, [(26, 0.006), (12, 0.02)], make_ramp((124, 154, 154)), 2, 0.25, 40)
    sea = make_ramp((54, 130, 176))

    def seafn(x, y, px, py):
        t = 0.66 - 0.42 * (y - 318) / 58 + math.sin(x * 0.09 + y * 0.7) * 0.06 + (fbm(x * 0.05, y * 0.4, 3) - 0.5) * 0.25
        if fbm(x * 0.12, y * 0.8, 9) > 0.72:
            return (232, 246, 255, 255)
        return pick(sea, t, px, py)
    mid.paint([(0, 318), (1000, 318), (1000, 380), (0, 380)], seafn, None)
    mid.line([(0, 318), (1000, 318)], sea[4])
    for x, h, ln in ((60, 90, 14), (300, 70, -10), (760, 96, 12), (930, 76, -12)):
        palm(mid, x, 384, h, ln)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (226, 204, 156), 5, 0.35, 0.05)
    foam = g.layer()
    ImageDraw.Draw(foam).rectangle((0, int(378 * g.k), foam.size[0], int(381 * g.k)), fill=(244, 252, 255, 200))
    g.comp(foam)
    rnd = random.Random(4)
    for _ in range(18):
        x, y = rnd.uniform(0, 1000), rnd.uniform(388, 436)
        s = rnd.uniform(2, 5)
        ep(g, x, y, s * 1.4, s, make_ramp(rnd.choice(((236, 196, 176), (230, 222, 206), (190, 150, 120)))), fur=0.3,
           seed=int(x), rim=0.2)
    for x, y in ((140, 420), (620, 428), (880, 414)):
        for k in range(5):
            a = math.radians(k * 72 - 90)
            g.line([(x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9)], (216, 120, 84, 255), 2)
    fg = Canvas(1000, 440)
    for x in range(-4, 1000, 26):
        r_ = random.Random(x)
        for k in range(4):
            fg.line([(x + k * 2, 440), (x + k * 3 + r_.uniform(-4, 4), 440 - r_.uniform(14, 30))], (150, 160, 84, 255))
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def mountain(c, x, w, h, seed, ramp):
    pts = [(x - w, 392), (x - w * 0.4, 392 - h * 0.7), (x - w * 0.08, 392 - h * 0.93), (x, 392 - h),
           (x + w * 0.3, 392 - h * 0.66), (x + w * 0.62, 392 - h * 0.7), (x + w, 392)]
    snow = make_ramp((236, 242, 250))

    def fn(xx, yy, px, py):
        n = (fbm(xx * 0.06, yy * 0.06, seed) - 0.5) * 0.4
        side = 0.2 if xx < x else -0.15
        capline = 392 - h * 0.55 + n * 40
        if yy < capline:
            return pick(snow, 0.66 + side + n * 0.5, px, py)
        return pick(ramp, 0.5 + side + n - 0.15 * (yy - capline) / (h * 0.5), px, py)
    c.paint(pts, fn, None)


def bg_snow():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 330, (112, 134, 168), (214, 226, 238))
    fill_rect(sky, 330, 440, (214, 226, 238))
    glow(sky, 720, 120, (64, 48, 36), (250, 246, 230), (16, 30, 50))
    ep(sky, 720, 120, 26, 26, make_ramp((252, 248, 236)), ol=False, rim=0, tone=0.5)
    mid = Canvas(1000, 440)
    for x, w, h, ramp in ((160, 220, 190, make_ramp((120, 134, 164))), (520, 260, 230, make_ramp((116, 130, 160))),
                          (880, 230, 180, make_ramp((122, 138, 168)))):
        mountain(mid, x, w, h, int(x), ramp)
    for x, w, h in ((60, 150, 110), (340, 170, 130), (700, 190, 120), (960, 130, 100)):
        mountain(mid, x, w, h, int(x) + 3, make_ramp((86, 102, 132)))
    fr = make_ramp((52, 86, 84))
    for x in range(10, 1000, 70):
        h = 60 + (x * 7) % 40
        fir(mid, x, 388, h, fr, make_ramp((60, 46, 40)))
        for i in range(5):
            yy = 388 - h * (0.2 + 0.17 * i)
            rx = h * (0.3 - 0.05 * i)
            ep(mid, x, yy - rx * 0.28, rx * 0.8, rx * 0.26, make_ramp((236, 244, 252)), ol=False, rim=0.1)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 376, (222, 232, 244), 6, 0.4)
    ice = make_ramp((168, 208, 236))
    for x, y, rx in ((200, 414, 60), (560, 424, 80), (860, 410, 54)):
        g.paint(ell_pts(x, y, rx, 7), lambda xx, yy, px, py: pick(ice, 0.6 + math.sin(xx * 0.5) * 0.08, px, py), OLC(gr, 0.7))
    rnd = random.Random(8)
    for _ in range(16):
        x, y = rnd.uniform(0, 1000), rnd.uniform(386, 436)
        ep(g, x, y, rnd.uniform(5, 12), rnd.uniform(2, 4), make_ramp((244, 248, 254)), ol=False, rim=0.15)
    fg = Canvas(1000, 440)
    for x, s in ((40, 22), (400, 16), (760, 24), (980, 18)):
        ep(fg, x, 444, s * 2.4, s, make_ramp((240, 246, 252)), ol=False, rim=0.2)
    for x in (220, 640):
        fg.line([(x, 440), (x + 4, 420), (x - 2, 408)], (74, 58, 50, 255))
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def column(c, x, y, h, w, broken, seed):
    st = make_ramp((158, 144, 128))
    top = y - h
    pts = [(x - w, y), (x - w, top + (6 if broken else 0)), (x - w * 0.3, top - (5 if broken else 0)),
           (x + w * 0.2, top + (8 if broken else 0)), (x + w, top + (2 if broken else 0)), (x + w, y)]

    def fn(xx, yy, px, py):
        u = (xx - x) / w
        z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
        t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] + z * LIGHT[2]) + 0.06 * math.sin(u * 14) + (fbm(xx * 0.3, yy * 0.15, seed) - 0.5) * 0.4
        return pick(st, t - 0.08 * (yy - top) / h, px, py)
    c.paint(pts, fn, OLC(st, 0.5))
    pp(c, [(x - w - 3, y), (x - w - 3, y - 6), (x + w + 3, y - 6), (x + w + 3, y)], st)
    if not broken:
        pp(c, [(x - w - 3, top), (x - w - 3, top - 7), (x + w + 3, top - 7), (x + w + 3, top)], st)


def bg_ruins():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (186, 140, 116), (110, 94, 106))
    fill_rect(sky, 340, 440, (110, 94, 106))
    glow(sky, 760, 250, (90, 66, 48), (255, 190, 120), (22, 36, 56))
    ep(sky, 760, 250, 34, 34, make_ramp((255, 200, 130)), ol=False, rim=0, tone=0.4)
    mid = Canvas(1000, 440)
    hills(mid, 352, [(30, 0.007), (14, 0.02)], make_ramp((104, 92, 100)), 2, 0.3, 50)
    for x, h, br in ((80, 120, False), (220, 80, True), (400, 140, False), (590, 70, True), (800, 130, False), (940, 90, True)):
        column(mid, x, 388, h, 11, br, int(x))
    arch = make_ramp((140, 126, 112))
    for x0 in (80, 400, 800):
        pts = [(x0, 262), (x0 + 160 if x0 != 800 else x0 + 100, 262), (x0 + 150 if x0 != 800 else x0 + 92, 248), (x0 + 10, 248)]
    for x in (82, 402, 802):
        pp(mid, [(x - 12, 388 - 118), (x + 14, 388 - 118), (x + 12, 388 - 126), (x - 10, 388 - 126)], arch)
    rnd = random.Random(2)
    for _ in range(40):
        x = rnd.choice((80, 400, 800)) + rnd.uniform(-10, 10)
        mid.line([(x, 388 - rnd.uniform(40, 120)), (x + rnd.uniform(-3, 3), 388 - rnd.uniform(10, 40))], (70, 110, 62, 255))
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (128, 112, 90), 5, 0.5)
    stone = make_ramp((146, 132, 116))
    for row in range(4):
        for k in range(14):
            x, y = k * 76 + (row % 2) * 38 + rnd.uniform(-6, 6), 392 + row * 12
            ep(g, x, y, 24, 4.2, stone, fur=0.3, seed=row * 20 + k, ol=False, rim=0.2)
    blades(g, 378, make_ramp((74, 110, 62)), 90, 7, 3, 7)
    fg = Canvas(1000, 440)
    for x, s in ((90, 16), (520, 12), (900, 18)):
        ep(fg, x, 440, s * 2.0, s, make_ramp((112, 100, 90)), fur=0.4, seed=x, rim=0.25)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def tower_cyl(c, x, top, bot, w, ramp, seed):
    pts = [(x - w, bot), (x - w, top), (x + w, top), (x + w, bot)]

    def fn(xx, yy, px, py):
        u = (xx - x) / w
        z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
        t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] + z * LIGHT[2]) + (fbm(xx * 0.5, yy * 0.5, seed) - 0.5) * 0.3
        if int((yy - top) / 7) % 2 == 0 and (yy - top) % 7 < 0.9:
            t -= 0.2
        return pick(ramp, t, px, py)
    c.paint(pts, fn, OLC(ramp, 0.55))
    n = 4
    for i in range(n):
        xx = x - w + i * (2 * w / n)
        pp(c, [(xx, top), (xx, top - 7), (xx + w / n * 1.1, top - 7), (xx + w / n * 1.1, top)], ramp)


def sandcastle():
    c = Canvas(170, 170)
    shadow_ell(c, 85, 164, 78, 5)
    sand = make_ramp((224, 198, 148))
    pts = [(10, 164), (22, 136), (148, 136), (160, 164)]
    pp(c, pts, sand, fur=0.4, seed=3)
    tower_cyl(c, 40, 78, 140, 17, sand, 4)
    tower_cyl(c, 130, 88, 140, 15, sand, 5)
    tower_cyl(c, 85, 52, 140, 22, sand, 6)
    for x, top in ((40, 78), (130, 88)):
        pp(c, [(x - 19, top - 7), (x, top - 28), (x + 19, top - 7)], make_ramp((196, 92, 70)))
    c.line([(85, 52), (85, 14)], (96, 72, 50, 255))
    pp(c, [(85, 14), (110, 20), (85, 28)], (196, 70, 60))
    dk = make_ramp((52, 40, 30))
    c.paint([(72, 140), (72, 116), (78, 108), (92, 108), (98, 116), (98, 140)],
            lambda x, y, px, py: pick(dk, 0.45 - 0.2 * (140 - y) / 34, px, py), OLC(sand, 0.5))
    for x, y in ((24, 160), (150, 160), (110, 164)):
        ep(c, x, y, 5, 3.6, make_ramp((236, 200, 184)), fur=0.3, seed=x, rim=0.2)
    return c.result()


def igloo():
    c = Canvas(180, 150)
    shadow_ell(c, 90, 142, 80, 5)
    ice = make_ramp((196, 224, 244))
    snow = make_ramp((236, 244, 252))
    ep(c, 90, 140, 84, 14, snow, ol=False, rim=0.2, fur=0.2, seed=2)

    def blocks(x, y, px, py):
        dx, dy = (x - 88) / 68, (y - 118) / 64
        r2 = min(1.0, dx * dx + dy * dy)
        z = math.sqrt(1 - r2)
        lam = dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]
        t = 0.2 + 0.8 * max(0.0, lam) - 0.2 * r2 ** 3
        row = int((y - 50) / 11)
        col = int((x + (6 if row % 2 else 0)) / 16)
        t += (h2(col, row, 7) - 0.5) * 0.14
        if (y - 50) % 11 < 1.1 or (x + (6 if row % 2 else 0)) % 16 < 1.1:
            t -= 0.24
        return pick(ice, t, px, py)
    c.paint(ell_pts(88, 120, 68, 66), blocks, OLC(ice, 0.5))
    c.im.paste((0, 0, 0, 0), (0, int(138 * c.k), c.w, c.h))
    glow_r = make_ramp((244, 188, 96))
    dk = make_ramp((40, 34, 44))
    arch = [(70, 140), (70, 120), (78, 108), (98, 108), (106, 120), (106, 140)]
    c.paint(arch, lambda x, y, px, py: pick(glow_r, 0.9 - 0.7 * (140 - y) / 34, px, py) if abs(x - 88) < 8 and y > 124 else pick(dk, 0.4, px, py),
            OLC(ice, 0.5))
    for x in (60, 70, 108, 118):
        c.poly([(x - 1, 112), (x, 124), (x + 1, 112)], (214, 238, 252, 255))
    return c.result()


def ruins_temple():
    c = Canvas(190, 200)
    shadow_ell(c, 95, 194, 86, 5)
    st = make_ramp((150, 138, 122))
    pp(c, [(30, 150), (160, 150), (160, 194), (30, 194)], st, fur=0.4, seed=3)
    for x, y0, h, br in ((46, 190, 120, False), (144, 190, 84, True), (96, 190, 100, False)):
        column(c, x, y0, h, 11, br, int(x))
    pp(c, [(30, 82), (118, 82), (118, 70), (30, 70)], st, fur=0.3, seed=5)
    rune = make_ramp((120, 220, 190))
    dk = make_ramp((30, 40, 40))
    c.paint([(80, 190), (80, 150), (88, 140), (104, 140), (112, 150), (112, 190)],
            lambda x, y, px, py: pick(dk, 0.35, px, py), OLC(st, 0.5))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r_, a in ((14, 40), (9, 90)):
        ld.polygon(c.P(ell_pts(96, 160, r_, r_ * 1.2)), fill=(120, 230, 200, a))
    c.comp(lay)
    for k in range(4):
        c.put(92 + (k % 2) * 8, 154 + k * 3, rune[4])
    rnd = random.Random(3)
    for _ in range(12):
        x = rnd.choice((46, 144, 96)) + rnd.uniform(-10, 10)
        c.line([(x, 190 - rnd.uniform(30, 100)), (x + rnd.uniform(-2, 2), 190 - rnd.uniform(5, 30))], (70, 114, 62, 255))
    return c.result()


def cursed_tree():
    c = Canvas(170, 220)
    shadow_ell(c, 85, 214, 70, 5)
    bk = make_ramp((70, 56, 64))
    trunk = [(40, 212), (58, 140), (54, 70), (66, 40), (110, 40), (122, 74), (116, 140), (140, 212)]
    c.paint(trunk, bark_fn(bk, 88, lambda y: 34 + 26 * max(0.0, min(1.0, (y - 120) / 90)), 21), OLC(bk, 0.5))
    for pts in ([(70, 50), (40, 30), (22, 8)], [(100, 46), (124, 22), (150, 6)], [(86, 42), (84, 18), (96, 2)],
                [(60, 80), (30, 70), (10, 78)], [(120, 84), (146, 76), (164, 86)]):
        c.line(pts, bk[1], 3)
        c.line(pts, bk[3], 1)
    dk = make_ramp((14, 10, 20))
    c.paint(ell_pts(88, 120, 20, 28), lambda x, y, px, py: pick(dk, 0.3, px, py), OLC(bk, 0.5))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for ex in (80, 96):
        for r_, a in ((8, 50), (5, 110)):
            ld.polygon(c.P(ell_pts(ex, 112, r_, r_ * 0.8)), fill=(190, 110, 255, a))
    c.comp(lay)
    for ex in (80, 96):
        ep(c, ex, 112, 3, 2.4, make_ramp((214, 150, 255)), ol=False, rim=0)
    for x, y in ((18, 40), (150, 30), (30, 90)):
        lay = c.layer()
        ImageDraw.Draw(lay).polygon(c.P(ell_pts(x, y + 8, 5, 5)), fill=(170, 110, 240, 110))
        c.comp(lay)
        c.line([(x, y - 6), (x, y + 4)], (60, 48, 60, 255))
        ep(c, x, y + 8, 3.2, 3.2, make_ramp((190, 140, 250)), ol=False, rim=0)
    return c.result()


# ============================================================ ENEMICS NOUS (v5)
def cricket(frame):
    return locust(frame, (96, 70, 44), True)


def toad_king(frame):
    return frog(frame, 1.9, (126, 102, 70))


def rhino(frame):
    return beetle(frame, 1.9, (60, 74, 58))


def earthworm(frame):
    c = Canvas(100, 80, 1.3)
    pk = make_ramp((218, 140, 130))
    n = 9
    pts = []
    for i in range(n):
        x = 8 + i * 9.4
        y = 58 + math.sin(i * 0.85 + cyc(frame)) * 4.5 - (i * 0.0)
        pts.append((x, y))
    for i in range(n - 1, -1, -1):
        x, y = pts[i]
        base = make_ramp((236, 168, 156)) if i == 6 else pk
        ep(c, x, y, 7.2, 6.4 - (1.2 if i < 1 else 0), base, fur=0.15, seed=60 + i, tone=0.03 * (i % 2), rim=0.2)
        c.line([(x - 3, y - 5), (x - 3.4, y + 5)], OLC(pk, 0.9))
    hx, hy = pts[-1]
    ep(c, hx + 5, hy - 1, 5, 4.6, make_ramp((226, 152, 140)))
    c.put(hx + 8, hy - 2, (40, 24, 24, 255))
    for k in range(3):
        c.put(hx - 20 + k * 22, pts[3][1] - 8, (255, 232, 222, 255))
    return c.result()


def _firefly_glow(c, frame):
    a = int(110 + 120 * wt(frame))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, al in ((14, a // 4), (10, a // 2), (6, a)):
        ld.polygon(c.P(ell_pts(10, 52, r, r * 0.8)), fill=(226, 240, 100, min(255, al)))
    c.comp(lay)
    ep(c, 11, 51, 4, 3.2, make_ramp((246, 250, 140)), ol=False, rim=0)


FIREFLY = dict(abd=(6, 46, 48, 8.5), peak=0.62, n_tail=1.6, abd_col=(56, 48, 44), grooves=0, extra=_firefly_glow,
               thx=(54, 43, 9.5, 8.5), thx_col=(196, 86, 54), head=(66, 44, 6.5, 7), head_col=(44, 40, 38), scale=1.0,
               stinger=False, wing_len=28, wing_w=8, wing_fill=(206, 216, 226, 90), wing_edge=(96, 108, 120, 210))


def firefly(frame):
    return bee(FIREFLY, frame)


ENEMY_FUNCS.update(dict(cricket=cricket, toad_king=toad_king, rhino=rhino, earthworm=earthworm, firefly=firefly))


def royal_spawn(frame):
    """Cria Reial: larva fosca amb corona daurada i ulls vermells (neix de l'ou de la Vespa Reina)."""
    im = Image.new("RGBA", (162, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    OUT = (12, 6, 18, 255)
    ph = (frame % NF) * 2 * math.pi / NF
    wy = 6 * math.sin(ph * 2)
    d.ellipse((34, 22 + wy, 78, 36 + wy), fill=(210, 190, 240, 130), outline=(150, 130, 190, 200))
    d.ellipse((54, 18 - wy, 98, 32 - wy), fill=(210, 190, 240, 130), outline=(150, 130, 190, 200))
    segs = []
    for k in range(6):
        segs.append((24 + k * 16, 62 + 5 * math.sin(ph + k * 0.9) - k * 1.5, 19 - k * 1.4))
    for (x, y, r) in segs:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(52, 26, 64, 255), outline=OUT)
        d.ellipse((x - r * 0.6, y - r * 0.9, x + r * 0.2, y - r * 0.2), fill=(94, 58, 112, 255))
        d.arc((x - r * 0.8, y - r * 0.3, x + r * 0.8, y + r * 0.9), 20, 160, fill=(214, 170, 50, 255), width=2)
    hx, hy = segs[-1][0] + 17, segs[-1][1] - 6
    d.ellipse((hx - 15, hy - 14, hx + 15, hy + 14), fill=(66, 30, 78, 255), outline=OUT)
    d.ellipse((hx + 2, hy - 8, hx + 10, hy), fill=(255, 40, 40, 255))
    d.ellipse((hx + 4, hy - 6, hx + 7, hy - 3), fill=(255, 235, 210, 255))
    d.polygon([(hx + 12, hy + 4), (hx + 27, hy + 8 + 2 * math.sin(ph * 2)), (hx + 13, hy + 11)], fill=(240, 230, 200, 255), outline=OUT)
    cx_, cy_ = hx - 2, hy - 14
    d.polygon([(cx_ - 10, cy_ + 2), (cx_ - 10, cy_ - 10), (cx_ - 5, cy_ - 3), (cx_, cy_ - 13), (cx_ + 5, cy_ - 3),
               (cx_ + 10, cy_ - 10), (cx_ + 10, cy_ + 2)], fill=(250, 206, 70, 255), outline=(60, 40, 8, 255))
    return im


ENEMY_FUNCS["royal_spawn"] = royal_spawn


def ghost_wasp(frame):
    """Vespa Espectral: la vespa, tenyida de lila i semitransparent."""
    ImageOps = importlib.import_module("PIL.ImageOps")
    base = ENEMY_FUNCS["wasp"](frame)
    gray = ImageOps.grayscale(base.convert("RGB"))
    col = ImageOps.colorize(gray, black=(24, 10, 52), white=(205, 165, 255)).convert("RGBA")
    col.putalpha(base.split()[3].point(lambda v: int(v * 0.82)))
    return col


ENEMY_FUNCS["ghost_wasp"] = ghost_wasp


def royal_butterfly(frame):
    """Papallona Reial: ales grans violeta i daurades amb ulls, cos fosc i corona."""
    im = Image.new("RGBA", (210, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    OUT = (22, 8, 34, 255)
    ph = (frame % NF) * 2 * math.pi / NF
    f = 0.38 + 0.62 * abs(math.sin(ph / 2))
    cx, cy = 105, 84
    for sgn in (-1, 1):
        up = [(cx + sgn * 6, cy - 8), (cx + sgn * (34 + 62 * f), cy - 66 * (0.55 + 0.45 * f)), (cx + sgn * (26 + 80 * f), cy - 4)]
        d.polygon(up + [(cx + sgn * 8, cy + 6)], fill=(150, 46, 206, 255), outline=(240, 200, 70, 255))
        d.polygon([(cx + sgn * 10, cy - 8), (cx + sgn * (30 + 52 * f), cy - 50 * (0.55 + 0.45 * f)), (cx + sgn * (22 + 66 * f), cy - 6)], fill=(206, 96, 240, 255))
        ex, ey = cx + sgn * (44 + 36 * f), cy - 26 * (0.6 + 0.4 * f)
        d.ellipse((ex - 11, ey - 11, ex + 11, ey + 11), fill=(255, 226, 96, 255), outline=OUT)
        d.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=(60, 20, 90, 255))
        lw = [(cx + sgn * 8, cy + 4), (cx + sgn * (20 + 60 * f), cy + 14), (cx + sgn * (24 + 50 * f), cy + 58 * (0.7 + 0.3 * f)), (cx + sgn * 8, cy + 34)]
        d.polygon(lw, fill=(46, 100, 214, 255), outline=(240, 200, 70, 255))
        d.polygon([(cx + sgn * 10, cy + 10), (cx + sgn * (18 + 44 * f), cy + 18), (cx + sgn * (18 + 36 * f), cy + 44 * (0.7 + 0.3 * f))], fill=(96, 170, 240, 255))
    d.ellipse((cx - 9, cy - 28, cx + 9, cy + 56), fill=(46, 22, 66, 255), outline=OUT)
    for k in range(5):
        d.arc((cx - 9, cy - 20 + k * 14, cx + 9, cy - 6 + k * 14), 10, 170, fill=(214, 170, 50, 255), width=2)
    d.ellipse((cx - 13, cy - 48, cx + 13, cy - 22), fill=(60, 28, 84, 255), outline=OUT)
    d.ellipse((cx - 9, cy - 40, cx - 3, cy - 33), fill=(255, 50, 50, 255))
    d.ellipse((cx + 3, cy - 40, cx + 9, cy - 33), fill=(255, 50, 50, 255))
    for sgn in (-1, 1):
        d.line([(cx + sgn * 5, cy - 46), (cx + sgn * 20, cy - 66), (cx + sgn * 28, cy - 62)], fill=(250, 220, 120, 255), width=2)
    d.polygon([(cx - 11, cy - 46), (cx - 11, cy - 60), (cx - 5, cy - 52), (cx, cy - 64), (cx + 5, cy - 52), (cx + 11, cy - 60), (cx + 11, cy - 46)],
              fill=(250, 206, 70, 255), outline=(60, 40, 8, 255))
    return im


ENEMY_FUNCS["royal_butterfly"] = royal_butterfly


# ============================================================ FONS I TORRES NOUS (v5)
def brick_shader(ramp, cx, hw, y0, seed=4, bw=14, bh=9):
    def fn(x, y, px, py):
        row = int((y - y0) / bh)
        off = bw / 2 if row % 2 else 0
        col = int((x + off) / bw)
        u = (x - cx) / hw
        z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
        t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] * 1.2 + z * LIGHT[2] * 1.2) - 0.15 * abs(u) ** 3
        t += (h2(col, row, seed) - 0.5) * 0.22 + (fbm(x * 0.3, y * 0.3, seed) - 0.5) * 0.25
        if (y - y0) % bh < 1.2 or (x + off) % bw < 1.2:
            t -= 0.28
        return pick(ramp, t, px, py)
    return fn


def bg_farm():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 330, (142, 184, 214), (240, 232, 190))
    fill_rect(sky, 330, 440, (240, 232, 190))
    glow(sky, 780, 100, (70, 50, 38), (255, 236, 170), (22, 38, 64))
    ep(sky, 780, 100, 32, 32, make_ramp((255, 238, 176)), ol=False, rim=0, tone=0.5)
    mid = Canvas(1000, 440)
    hills(mid, 338, [(24, 0.007), (12, 0.02)], make_ramp((204, 188, 128)), 1, 0.25, 50)
    red = make_ramp((164, 64, 50))
    pp(mid, [(110, 380), (110, 330), (190, 330), (190, 380)], red, fur=0.3, seed=3)
    pp(mid, [(100, 332), (150, 298), (200, 332)], make_ramp((92, 66, 56)))
    pp(mid, [(138, 380), (138, 350), (162, 350), (162, 380)], make_ramp((236, 226, 200)))
    wall = make_ramp((210, 196, 168))
    pp(mid, [(640, 380), (652, 300), (688, 300), (700, 380)], wall, fur=0.3, seed=5)
    pp(mid, [(644, 302), (670, 276), (696, 302)], make_ramp((150, 70, 54)))
    for ang in (30, 120, 210, 300):
        pp(mid, lens(670, 296, ang, 44, 7), make_ramp((146, 112, 76)), ol=True)
    wheat = make_ramp((222, 186, 84))

    def wfn(x, y, px, py):
        t = 0.58 + math.sin(x * 0.7) * 0.1 + (fbm(x * 0.2, y * 0.5, 2) - 0.5) * 0.4 - 0.25 * (y - 352) / 28
        return pick(wheat, t, px, py)
    mid.paint([(0, 352), (1000, 352), (1000, 380), (0, 380)], wfn, None)
    rnd = random.Random(6)
    for _ in range(420):
        x, y = rnd.uniform(0, 1000), rnd.uniform(350, 376)
        mid.line([(x, y), (x + rnd.uniform(-1, 1), y - rnd.uniform(5, 11))], wheat[rnd.choice((2, 3, 4))])
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (150, 116, 78), 4, 0.5)
    for k in range(5):
        y = 388 + k * 10
        g.line([(0, y), (1000, y + 2)], gr[1])
        for x in range(0, 1000, 22):
            g.put(x + (k * 7) % 22, y - 2, (100, 140, 60, 255))
    fg = Canvas(1000, 440)
    for x in range(-4, 1000, 12):
        r_ = random.Random(x)
        h = r_.uniform(16, 36)
        fg.line([(x, 440), (x + r_.uniform(-3, 3), 440 - h)], wheat[r_.choice((1, 2, 3))])
        ep(fg, x, 440 - h - 2, 1.6, 4, wheat, ol=False, rim=0)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def scarecrow():
    c = Canvas(120, 190)
    shadow_ell(c, 60, 184, 44, 5)
    wood = make_ramp((124, 90, 54))
    bur = make_ramp((190, 162, 104))
    pp(c, [(56, 182), (56, 70), (64, 70), (64, 182)], wood, fur=0.3, seed=2)
    pp(c, [(8, 84), (112, 84), (112, 92), (8, 92)], wood, fur=0.3, seed=3)
    pp(c, [(34, 82), (86, 82), (80, 150), (40, 150)], bur, fur=0.4, seed=4)
    for (x, y, w, h) in ((44, 100, 10, 10), (64, 122, 12, 9)):
        pp(c, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], make_ramp((156, 84, 66)), ol=True)
    for x0 in (8, 100):
        for k in range(5):
            c.line([(x0 + k * 2, 90), (x0 + k * 2 + (-3 if x0 < 50 else 3), 104 + k)], bur[3])
    for k in range(5):
        c.line([(40 + k * 8, 150), (38 + k * 8, 166 + (k % 2) * 4)], bur[3])
    ep(c, 60, 56, 15, 15, make_ramp((206, 180, 124)), fur=0.3, seed=5)
    for ex in (54, 66):
        c.line([(ex - 2, 52), (ex + 2, 56)], (40, 28, 20, 255))
        c.line([(ex - 2, 56), (ex + 2, 52)], (40, 28, 20, 255))
    c.line([(52, 65), (56, 63), (60, 65), (64, 63), (68, 65)], (40, 28, 20, 255))
    ep(c, 60, 44, 26, 6, make_ramp((190, 150, 80)), fur=0.4, seed=6)
    pp(c, [(44, 42), (60, 18), (76, 42)], make_ramp((176, 136, 70)), fur=0.4, seed=7)
    pp(c, [(44, 40), (76, 40), (76, 36), (44, 36)], make_ramp((130, 56, 48)))
    ep(c, 98, 78, 6, 4.2, make_ramp((40, 40, 52)), fur=0.3, seed=8)
    pp(c, [(104, 77), (112, 79), (104, 80)], make_ramp((220, 170, 60)), ol=False)
    c.put(96, 76, (230, 230, 230, 255))
    return c.result()


def bg_jungle():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (56, 104, 92), (168, 204, 148))
    fill_rect(sky, 340, 440, (168, 204, 148))
    lay = sky.layer()
    ld = ImageDraw.Draw(lay)
    for x in (120, 360, 640, 860):
        ld.polygon(sky.P([(x, 0), (x + 40, 0), (x + 120, 340), (x + 30, 340)]), fill=(255, 250, 200, 22))
    sky.comp(lay)
    mid = Canvas(1000, 440)
    hills(mid, 350, [(30, 0.008), (16, 0.02)], make_ramp((52, 98, 70)), 2, 0.3, 60)
    leaf, tk = make_ramp((44, 110, 60)), make_ramp((92, 70, 50))
    for x in (40, 300, 560, 840):
        mid.paint([(x - 20, 392), (x - 13, 90), (x + 13, 90), (x + 20, 392)],
                  bark_fn(tk, x, lambda y: 16 + 6 * (y - 90) / 300, int(x)), OLC(tk, 0.5))
        for dx, dy, rx, ry in ((0, 84, 56, 24), (-40, 96, 36, 18), (42, 98, 38, 18)):
            ep(mid, x + dx, dy, rx, ry, leaf, fur=0.4, seed=int(x) + dx, ol=False, rim=0.2)
        rnd = random.Random(int(x))
        for k in range(7):
            vx = x - 30 + k * 10
            mid.line([(vx, 100), (vx + rnd.uniform(-3, 3), 100 + rnd.uniform(60, 200))], (60, 112, 56, 255))
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (60, 88, 52), 6, 0.6)
    rnd = random.Random(4)
    fern = make_ramp((52, 120, 62))
    for _ in range(22):
        x, y = rnd.uniform(0, 1000), rnd.uniform(386, 432)
        for a in (20, 60, 100, 140, 170):
            pp(g, lens(x, y, a, 14, 4), fern, ol=False)
    blades(g, 378, gr, 120, 5)
    fg = Canvas(1000, 440)
    big = make_ramp((36, 98, 52))
    for x, side in ((20, 1), (980, -1)):
        for a in (30, 60, 90, 120, 150):
            pp(fg, lens(x, 446, a if side > 0 else 180 - a, 78, 18), big, ol=True, fur=0.2, seed=a)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def tiki():
    c = Canvas(110, 200)
    shadow_ell(c, 55, 194, 44, 5)
    wd = make_ramp((140, 92, 52))
    st = make_ramp((118, 114, 104))
    pp(c, [(10, 196), (14, 176), (96, 176), (100, 196)], st, fur=0.4, seed=1)
    for k, (y0, y1) in enumerate(((120, 176), (70, 120), (22, 70))):
        wide = 38 - k * 4
        pts = [(55 - wide, y1), (55 - wide, y0), (55 + wide, y0), (55 + wide, y1)]

        def fn(x, y, px, py, wide=wide):
            u = (x - 55) / wide
            z = math.sqrt(max(0.0, 1 - min(1.0, u * u)))
            t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] + z * LIGHT[2]) + (fbm(x * 0.5, y * 0.15, 3) - 0.5) * 0.35
            return pick(wd, t, px, py)
        c.paint(pts, fn, OLC(wd, 0.5))
        my = (y0 + y1) / 2
        for ex in (-14, 14):
            ep(c, 55 + ex, my - 8, 7, 5, make_ramp((30, 22, 16)), ol=True)
            lay = c.layer()
            ImageDraw.Draw(lay).polygon(c.P(ell_pts(55 + ex, my - 8, 9, 7)), fill=(255, 150, 50, 70))
            c.comp(lay)
            ep(c, 55 + ex, my - 8, 3, 2.4, make_ramp((255, 170, 60)), ol=False, rim=0)
        pp(c, [(55 - 14, my + 8), (55 + 14, my + 8), (55 + 10, my + 18), (55 - 10, my + 18)], make_ramp((46, 28, 20)))
        for tx in (-8, 0, 8):
            c.put(55 + tx, my + 9, (230, 220, 190, 255))
        c.line([(55 - wide, y0 + 3), (55 + wide, y0 + 3)], wd[1])
    for k, col in enumerate(((220, 80, 60), (60, 160, 90), (232, 188, 60))):
        pp(c, lens(55, 24, 70 + k * 20, 30, 7), make_ramp(col), ol=True)
    return c.result()


def bg_mine():
    sky = Canvas(1000, 440)
    rock = make_ramp((90, 68, 50))
    sky.paint([(0, 0), (1000, 0), (1000, 440), (0, 440)],
              lambda x, y, px, py: pick(rock, 0.4 - 0.16 * y / 440 + (fbm(x * 0.03, y * 0.04, 1) - 0.5) * 0.7 + (fbm(x * 0.15, y * 0.15, 5) - 0.5) * 0.25, px, py), None)
    wood = make_ramp((124, 88, 52))
    for x in (90, 400, 700, 950):
        pp(sky, [(x - 9, 392), (x - 9, 40), (x + 9, 40), (x + 9, 392)], wood, fur=0.3, seed=x)
    for x0, x1 in ((90, 400), (400, 700), (700, 950)):
        pp(sky, [(x0, 40), (x1, 40), (x1, 60), (x0, 60)], wood, fur=0.3, seed=x0)
        c_ = (x0 + x1) / 2
        sky.line([(x0 + 9, 60), (c_, 120), (x1 - 9, 60)], wood[1], 3)
    for x, y in ((250, 130), (550, 130), (825, 130)):
        glow(sky, x, y, (50, 36, 24), (255, 170, 70), (16, 26, 40))
        sky.line([(x, 62), (x, y - 10)], (60, 50, 44, 255))
        ep(sky, x, y, 5, 7, make_ramp((255, 196, 100)), ol=True, rim=0.05)
    mid = Canvas(1000, 440)
    hills(mid, 384, [(14, 0.012), (8, 0.03)], make_ramp((64, 48, 38)), 3, 0.3, 40)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 380, (112, 88, 64), 7, 0.55)
    for x in range(0, 1000, 26):
        pp(g, [(x, 396), (x + 14, 396), (x + 14, 402), (x, 402)], make_ramp((102, 72, 44)), ol=False)
    g.line([(0, 398), (1000, 398)], (150, 150, 160, 255), 1)
    g.line([(0, 402), (1000, 402)], (110, 110, 124, 255), 1)
    rnd = random.Random(2)
    for _ in range(18):
        x, y = rnd.uniform(0, 1000), rnd.uniform(410, 436)
        ep(g, x, y, rnd.uniform(3, 8), rnd.uniform(2, 4), make_ramp((96, 80, 68)), fur=0.3, seed=int(x), rim=0.25)
    for x in (180, 620):
        ep(g, x, 421, 10, 5, make_ramp((236, 196, 70)), ol=True)
    fg = Canvas(1000, 440)
    for x, s in ((50, 16), (480, 12), (880, 18)):
        ep(fg, x, 440, s * 1.9, s, make_ramp((52, 40, 32)), fur=0.4, seed=x, rim=0.25)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def mine_entrance():
    c = Canvas(190, 170)
    shadow_ell(c, 95, 164, 86, 5)
    wood = make_ramp((130, 92, 54))
    rk = make_ramp((84, 70, 58))
    pp(c, [(14, 166), (30, 80), (160, 80), (176, 166)], rk, fur=0.5, seed=4)
    dk = make_ramp((18, 12, 10))
    glow_l = make_ramp((236, 170, 80))
    c.paint([(56, 166), (56, 74), (134, 74), (134, 166)],
            lambda x, y, px, py: pick(dk, 0.3 + 0.2 * (y - 74) / 92, px, py), OLC(wood, 0.5))
    for x in (50, 140):
        pp(c, [(x - 8, 168), (x - 8, 60), (x + 8, 60), (x + 8, 168)], wood, fur=0.3, seed=x)
    pp(c, [(38, 72), (152, 72), (152, 56), (38, 56)], wood, fur=0.3, seed=9)
    c.line([(50, 70), (68, 56)], wood[1], 3)
    c.line([(140, 70), (122, 56)], wood[1], 3)
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r, a in ((26, 40), (16, 80)):
        ld.polygon(c.P(ell_pts(95, 56, r, r * 0.8)), fill=(255, 190, 90, a))
    c.comp(lay)
    c.line([(95, 56), (95, 48)], (60, 50, 44, 255))
    ep(c, 95, 66, 4, 5, make_ramp((255, 200, 110)), ol=True, rim=0.05)
    pp(c, [(20, 160), (20, 140), (60, 140), (66, 160)], make_ramp((100, 100, 112)))
    for dx in (28, 38, 48):
        ep(c, dx, 138, 4, 3, make_ramp((236, 196, 70)), ol=True, rim=0.1)
    for cx in (28, 56):
        ep(c, cx, 164, 5, 5, make_ramp((46, 46, 54)))
    for x in range(100, 170, 12):
        pp(c, [(x, 166), (x + 8, 166), (x + 8, 170), (x, 170)], make_ramp((100, 70, 42)), ol=False)
    return c.result()


def bg_graveyard():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (8, 8, 28), (78, 56, 98))
    fill_rect(sky, 340, 440, (78, 56, 98))
    rnd = random.Random(12)
    for _ in range(90):
        sky.put(rnd.uniform(0, 1000), rnd.uniform(0, 230), (226, 226, 214, 255))
    glow(sky, 770, 120, (96, 76, 56), (226, 220, 190), (14, 24, 40))
    mr = make_ramp((236, 232, 206))
    ep(sky, 770, 120, 46, 46, mr, ol=False, rim=0.1, tone=0.2)
    for x, y, r_ in ((752, 108, 9), (790, 132, 12), (768, 140, 6)):
        ep(sky, x, y, r_, r_ * 0.85, make_ramp((190, 186, 166)), ol=False, rim=0.05, tone=-0.15)
    mid = Canvas(1000, 440)
    hills(mid, 356, [(30, 0.008), (14, 0.02)], make_ramp((50, 44, 72)), 2, 0.25, 60)
    stone = make_ramp((102, 104, 120))
    for x in range(30, 1000, 62):
        r_ = random.Random(x)
        h = r_.uniform(24, 44)
        if r_.random() < 0.4:
            pp(mid, [(x - 3, 388), (x - 3, 388 - h), (x + 3, 388 - h), (x + 3, 388)], stone, fur=0.3, seed=x)
            pp(mid, [(x - 10, 388 - h * 0.7), (x + 10, 388 - h * 0.7), (x + 10, 388 - h * 0.7 - 5), (x - 10, 388 - h * 0.7 - 5)], stone)
        else:
            pp(mid, [(x - 11, 388), (x - 11, 388 - h * 0.7), (x - 7, 388 - h), (x + 7, 388 - h), (x + 11, 388 - h * 0.7), (x + 11, 388)],
               stone, fur=0.4, seed=x)
    for x in (150, 520, 880):
        tr = make_ramp((36, 30, 40))
        mid.line([(x, 392), (x + 2, 300), (x - 4, 250)], tr[1], 4)
        for dx, dy in ((-26, -30), (24, -40), (-10, -60), (30, -64)):
            mid.line([(x + 2, 330), (x + dx, 330 + dy)], tr[1], 2)
    for x in range(0, 1000, 8):
        mid.line([(x, 392), (x, 372)], (40, 38, 52, 255))
    mid.line([(0, 380), (1000, 380)], (40, 38, 52, 255))
    lay = mid.layer()
    ld = ImageDraw.Draw(lay)
    for k in range(36):
        ld.rectangle((0, int((350 + k) * mid.k), lay.size[0], int((351 + k) * mid.k)), fill=(150, 150, 190, int(60 * (1 - abs(k - 18) / 18))))
    mid.comp(lay)
    g = Canvas(1000, 440)
    gr = ground_layer(g, 380, (44, 62, 48), 5, 0.55)
    blades(g, 380, gr, 200, 4)
    for x, y in ((220, 412), (580, 424), (860, 408)):
        ep(g, x, y, 30, 6, make_ramp((52, 56, 50)), fur=0.3, seed=x, rim=0.2)
    fg = Canvas(1000, 440)
    for x in range(-4, 1000, 9):
        r_ = random.Random(x)
        fg.line([(x, 440), (x + r_.uniform(-4, 4), 440 - r_.uniform(10, 26))], (26, 40, 32, 255))
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def crypt():
    c = Canvas(190, 190)
    shadow_ell(c, 95, 184, 84, 5)
    st = make_ramp((118, 120, 136))
    pp(c, [(10, 186), (10, 172), (180, 172), (180, 186)], st, fur=0.3, seed=2)
    pp(c, [(24, 172), (24, 160), (166, 160), (166, 172)], st, fur=0.3, seed=3)
    c.paint([(34, 160), (34, 80), (156, 80), (156, 160)], brick_shader(st, 95, 62, 80, 8), OLC(st, 0.5))
    pp(c, [(24, 82), (95, 22), (166, 82)], st, fur=0.3, seed=4)
    pp(c, [(52, 80), (95, 40), (138, 80)], make_ramp((96, 98, 114)), fur=0.3, seed=5)
    for x in (44, 146):
        column(c, x, 160, 76, 8, False, int(x))
    dk = make_ramp((14, 24, 22))
    arch = [(76, 160), (76, 118), (82, 106), (108, 106), (114, 118), (114, 160)]
    c.paint(arch, lambda x, y, px, py: pick(dk, 0.35, px, py), OLC(st, 0.4))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r_, a in ((20, 40), (12, 90)):
        ld.polygon(c.P(ell_pts(95, 138, r_, r_ * 1.3)), fill=(110, 240, 170, a))
    c.comp(lay)
    for k in range(3):
        c.put(92 + k * 3, 144 + k * 2, (200, 255, 220, 255))
    ep(c, 95, 62, 6, 7, make_ramp((222, 222, 210)), ol=True)
    c.put(93, 61, (20, 20, 24, 255))
    c.put(97, 61, (20, 20, 24, 255))
    return c.result()


def bg_glacier():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (6, 12, 34), (44, 76, 110))
    fill_rect(sky, 340, 440, (44, 76, 110))
    pix = sky.im.load()
    for y in range(0, int(300 * sky.k)):
        for x in range(sky.w):
            ux, uy = x / sky.k, y / sky.k
            cy_ = 120 + 46 * math.sin(ux * 0.011 + fbm(ux * 0.004, 3, 7) * 4)
            a = math.exp(-((uy - cy_) / 26) ** 2) * (0.35 + 0.65 * fbm(ux * 0.01, uy * 0.03, 8))
            if a > 0.06:
                mix = 0.5 + 0.5 * math.sin(ux * 0.006)
                r, g_, b, _ = pix[x, y]
                pix[x, y] = (min(255, int(r + a * (60 + 100 * mix))), min(255, int(g_ + a * (240 - 60 * mix))),
                             min(255, int(b + a * (140 + 100 * mix))), 255)
    rnd = random.Random(14)
    for _ in range(140):
        sky.put(rnd.uniform(0, 1000), rnd.uniform(0, 250), (236, 240, 255, 255))
    mid = Canvas(1000, 440)
    for x, w, h, ramp in ((160, 220, 150, make_ramp((86, 124, 164))), (540, 260, 190, make_ramp((80, 118, 160))),
                          (900, 220, 140, make_ramp((90, 128, 168)))):
        mountain(mid, x, w, h, int(x), ramp)
    for x, w, h in ((20, 160, 90), (360, 180, 100), (720, 170, 96)):
        mountain(mid, x, w, h, int(x) + 5, make_ramp((70, 104, 146)))
    g = Canvas(1000, 440)
    gr = ground_layer(g, 378, (170, 206, 232), 9, 0.4)
    rnd = random.Random(15)
    for _ in range(26):
        x, y = rnd.uniform(0, 1000), rnd.uniform(386, 436)
        g.line([(x, y), (x + rnd.uniform(14, 40), y + rnd.uniform(-2, 2))], make_ramp((100, 150, 196))[1])
    for x, y in ((140, 414), (500, 426), (800, 410)):
        ep(g, x, y, 34, 6, make_ramp((196, 228, 248)), ol=False, rim=0.2)
    fg = Canvas(1000, 440)
    for x, h_, w_, tl, col in ((60, 46, 14, -6, (150, 200, 240)), (300, 30, 10, 4, (126, 180, 232)),
                              (640, 52, 16, -4, (150, 200, 240)), (940, 34, 12, 5, (126, 180, 232))):
        crystal(fg, x, 442, h_, w_, tl, col, int(x))
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def ice_spire():
    c = Canvas(150, 200)
    shadow_ell(c, 75, 194, 62, 5)
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r_, a in ((70, 20), (52, 30), (36, 42)):
        ld.polygon(c.P(ell_pts(75, 110, r_, r_ * 1.3)), fill=(150, 220, 255, a))
    c.comp(lay)
    for (x, h, w, tl, col) in ((30, 80, 18, -8, (126, 182, 232)), (120, 96, 20, 8, (140, 196, 240)),
                               (52, 130, 24, -5, (150, 206, 244)), (98, 150, 26, 4, (120, 176, 228)),
                               (75, 190, 32, 0, (170, 224, 252)), (14, 46, 12, -10, (150, 206, 244)),
                               (136, 54, 12, 10, (126, 182, 232))):
        crystal(c, x, 192, h, w, tl, col, int(x))
    return c.result()


def bg_ash():
    sky = Canvas(1000, 440)
    vgrad_dither(sky, 0, 340, (40, 32, 38), (156, 100, 84))
    fill_rect(sky, 340, 440, (156, 100, 84))
    pix = sky.im.load()
    for y in range(0, int(300 * sky.k)):
        for x in range(sky.w):
            n = fbm(x / sky.k * 0.009, y / sky.k * 0.02, 31)
            if n > 0.48:
                a = (n - 0.48) * 1.7
                r, g_, b, _ = pix[x, y]
                pix[x, y] = (int(r * (1 - a * 0.5)), int(g_ * (1 - a * 0.5)), int(b * (1 - a * 0.45)), 255)
    glow(sky, 300, 270, (110, 88, 70), (240, 100, 60), (20, 34, 56))
    ep(sky, 300, 270, 40, 40, make_ramp((236, 96, 56)), ol=False, rim=0, tone=0.4)
    mid = Canvas(1000, 440)
    hills(mid, 372, [(26, 0.008), (12, 0.02)], make_ramp((86, 74, 78)), 4, 0.3, 60)
    tr = make_ramp((38, 32, 36))
    for x in range(40, 1000, 130):
        r_ = random.Random(x)
        mid.line([(x, 392), (x + r_.uniform(-3, 3), 330)], tr[1], 3)
        for k in range(4):
            mid.line([(x, 340 + k * 8), (x + r_.uniform(-26, 26), 322 + k * 4)], tr[1], 2)
    g = Canvas(1000, 440)
    ramp = make_ramp((88, 82, 84))
    lava = [(120, 28, 14, 255), (190, 56, 20, 255), (244, 120, 36, 255), (255, 190, 80, 255), (255, 236, 160, 255)]

    def gfn(x, y, px, py):
        t = 0.5 - 0.2 * (y - 380) / 60 + (fbm(x * 0.05, y * 0.14, 3) - 0.5) * 0.5
        cr = abs(fbm(x * 0.03 + 5, y * 0.1, 13) - 0.5)
        if cr < 0.014:
            return pick(lava, 0.4, px, py)
        return pick(ramp, t, px, py)
    g.paint([(0, 380), (1000, 380), (1000, 440), (0, 440)], gfn, None)
    g.line([(0, 380), (1000, 380)], ramp[4])
    rnd = random.Random(8)
    for _ in range(14):
        x, y = rnd.uniform(0, 1000), rnd.uniform(390, 436)
        ep(g, x, y, rnd.uniform(4, 10), rnd.uniform(2, 4), make_ramp((104, 98, 100)), fur=0.3, seed=int(x), rim=0.25)
    fg = Canvas(1000, 440)
    for x in (70, 500, 900):
        fg.line([(x, 440), (x + 6, 410), (x - 4, 392)], tr[1], 3)
        fg.line([(x + 6, 410), (x + 18, 400)], tr[1], 2)
    return dict(sky=sky.result(), mid=mid.result(), ground=g.result(), fg=fg.result())


def obelisk():
    c = Canvas(120, 200)
    shadow_ell(c, 60, 194, 50, 5)
    ob = make_ramp((44, 38, 52))
    pp(c, [(10, 196), (14, 180), (106, 180), (110, 196)], make_ramp((70, 64, 70)), fur=0.3, seed=1)
    pp(c, [(24, 180), (28, 168), (92, 168), (96, 180)], make_ramp((70, 64, 70)), fur=0.3, seed=2)
    pts = [(36, 168), (44, 40), (60, 10), (76, 40), (84, 168)]
    lava = [(120, 28, 14, 255), (190, 56, 20, 255), (244, 120, 36, 255), (255, 190, 80, 255), (255, 236, 160, 255)]

    def fn(x, y, px, py):
        u = (x - 60) / 26
        t = 0.2 + 0.8 * max(0.0, u * LIGHT[0] * 1.2 + math.sqrt(max(0.0, 1 - min(1.0, u * u))) * 1.0 * LIGHT[2]) \
            + (fbm(x * 0.2, y * 0.1, 3) - 0.5) * 0.3
        if abs(u) < 0.5 and y > 60 and int((y - 60) / 18) % 2 == 0 and 4 < (y - 60) % 18 < 12 and abs(((x - 60) * 0.5) % 6 - 3) < 1.4:
            return pick(lava, 0.6, px, py)
        return pick(ob, t, px, py)
    c.paint(pts, fn, OLC(ob, 0.5))
    lay = c.layer()
    ld = ImageDraw.Draw(lay)
    for r_, a in ((44, 20), (30, 32), (18, 46)):
        ld.polygon(c.P(ell_pts(60, 90, r_ * 0.6, r_)), fill=(255, 90, 40, a))
    c.comp(lay)
    for k in range(5):
        c.put(56 + (k % 3) * 4, 84 + k * 10, (255, 200, 120, 255))
    return c.result()


def _tw_img():
    im = Image.new("RGBA", (70, 90), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


_OL = (22, 14, 12, 255)


def tower_stone():
    """Torre de pedra amb merlets, finestra i porta."""
    im, d = _tw_img()
    d.rectangle((14, 84, 56, 89), fill=(96, 92, 86, 255), outline=_OL)
    d.rectangle((20, 22, 50, 85), fill=(158, 154, 148, 255), outline=_OL)
    d.rectangle((44, 23, 49, 84), fill=(122, 118, 112, 255))
    d.rectangle((21, 23, 24, 84), fill=(190, 186, 178, 255))
    for y in range(28, 85, 7):
        d.line([(21, y), (49, y)], fill=(112, 108, 102, 255))
    for k, y in enumerate(range(28, 84, 7)):
        for x in range(24 + (6 if k % 2 else 0), 48, 12):
            d.line([(x, y), (x, y + 7)], fill=(112, 108, 102, 255))
    d.rectangle((18, 20, 52, 25), fill=(140, 136, 130, 255), outline=_OL)
    for x in (20, 27, 34, 41, 46):
        d.rectangle((x, 12, x + 5, 20), fill=(170, 166, 160, 255), outline=_OL)
    d.pieslice((31, 32, 39, 40), 180, 360, fill=(40, 30, 24, 255))
    d.rectangle((31, 36, 39, 50), fill=(40, 30, 24, 255))
    d.rectangle((33, 38, 37, 48), fill=(255, 214, 110, 255))
    d.rectangle((30, 68, 40, 85), fill=(112, 72, 42, 255), outline=_OL)
    d.pieslice((30, 63, 40, 73), 180, 360, fill=(112, 72, 42, 255), outline=_OL)
    d.point((38, 77), fill=(240, 200, 80, 255))
    d.line([(24, 2), (24, 12)], fill=(60, 40, 30, 255))
    d.polygon([(25, 2), (34, 4), (25, 8)], fill=(204, 52, 52, 255), outline=_OL)
    return im


def tower_crystal():
    """Agulla de cristalls blaus sobre una roca."""
    im, d = _tw_img()
    d.ellipse((8, 22, 62, 84), fill=(120, 200, 255, 46))
    d.polygon([(10, 89), (60, 89), (56, 78), (46, 74), (24, 74), (14, 78)], fill=(88, 92, 108, 255), outline=_OL)
    CO = (20, 44, 100, 255)
    for pts, f1, f2 in (([(10, 82), (12, 62), (16, 56), (19, 82)], (110, 190, 255, 255), (70, 140, 235, 255)),
                        ([(51, 82), (53, 64), (58, 58), (61, 82)], (110, 190, 255, 255), (70, 140, 235, 255)),
                        ([(15, 80), (18, 40), (23, 30), (28, 42), (29, 80)], (120, 204, 255, 255), (72, 150, 240, 255)),
                        ([(41, 80), (43, 44), (49, 34), (54, 46), (56, 80)], (120, 204, 255, 255), (72, 150, 240, 255)),
                        ([(28, 78), (31, 22), (35, 4), (39, 22), (42, 78)], (140, 214, 255, 255), (80, 156, 244, 255))):
        d.polygon(pts, fill=f1, outline=CO)
        top = min(pts, key=lambda p: p[1])
        d.polygon([top, pts[len(pts) // 2], pts[-2], (top[0], pts[-1][1])], fill=f2)
        d.line([(top[0] - 1, top[1] + 4), (top[0] - 1, top[1] + 18)], fill=(230, 248, 255, 255))
    return im


def tower_castle():
    """Castell de cera daurada amb torres i teulades."""
    im, d = _tw_img()
    WAX, WAX2 = (240, 196, 72, 255), (206, 152, 36, 255)
    d.rectangle((22, 28, 48, 87), fill=WAX, outline=_OL)
    for x in (22, 29, 36, 43):
        d.rectangle((x, 20, x + 5, 28), fill=WAX, outline=_OL)
    for ry in range(34, 84, 9):
        for rx in range(26, 46, 8):
            ox = 4 if ((ry - 34) // 9) % 2 else 0
            cx, cy = rx + ox, ry
            d.polygon([(cx - 3, cy - 2), (cx, cy - 4), (cx + 3, cy - 2), (cx + 3, cy + 2), (cx, cy + 4), (cx - 3, cy + 2)], outline=WAX2)
    for x0 in (8, 48):
        d.rectangle((x0, 46, x0 + 14, 87), fill=(226, 178, 60, 255), outline=_OL)
        d.polygon([(x0 - 2, 46), (x0 + 7, 30), (x0 + 16, 46)], fill=(172, 62, 40, 255), outline=_OL)
        d.rectangle((x0 + 5, 54, x0 + 9, 62), fill=(60, 36, 20, 255))
    d.rectangle((30, 66, 40, 87), fill=(120, 72, 40, 255), outline=_OL)
    d.pieslice((30, 61, 40, 71), 180, 360, fill=(120, 72, 40, 255), outline=_OL)
    d.line([(15, 30), (15, 20)], fill=(70, 44, 30, 255))
    d.polygon([(16, 20), (24, 23), (16, 27)], fill=(210, 60, 60, 255), outline=_OL)
    d.rectangle((28, 40, 32, 48), fill=(60, 36, 20, 255))
    d.rectangle((38, 40, 42, 48), fill=(60, 36, 20, 255))
    return im


def tower_tree():
    """Arbre vell buit amb la copa verda i bresques."""
    im, d = _tw_img()
    BARK = (112, 78, 46, 255)
    d.polygon([(18, 89), (52, 89), (46, 74), (44, 58), (42, 36), (28, 36), (26, 58), (24, 74)], fill=BARK, outline=_OL)
    d.polygon([(40, 38), (44, 58), (46, 74), (52, 89), (42, 89)], fill=(86, 58, 34, 255))
    for x in (30, 35, 40):
        d.line([(x, 40), (x - 1, 86)], fill=(88, 60, 36, 255))
    d.ellipse((30, 62, 40, 85), fill=(34, 20, 14, 255), outline=_OL)
    d.ellipse((32, 74, 38, 84), fill=(255, 190, 70, 255))
    GR, GL, GO = (70, 146, 62, 255), (112, 190, 90, 255), (28, 70, 34, 255)
    for cx, cy, r in ((35, 24, 17), (19, 31, 12), (51, 31, 12), (35, 12, 11), (25, 17, 9), (45, 17, 9)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GR, outline=GO)
    for cx, cy, r in ((30, 20, 8), (16, 28, 5), (33, 8, 5), (23, 14, 4)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GL)
    for cx, cy in ((52, 46), (58, 52), (50, 54)):
        d.polygon([(cx - 3, cy - 2), (cx, cy - 4), (cx + 3, cy - 2), (cx + 3, cy + 2), (cx, cy + 4), (cx - 3, cy + 2)], fill=(240, 176, 50, 255), outline=(150, 96, 20, 255))
    d.line([(46, 44), (52, 44)], fill=BARK, width=2)
    return im


def tower_mill():
    """Molí de mel blanc amb aspes i teulat vermell."""
    im, d = _tw_img()
    d.polygon([(18, 89), (52, 89), (46, 38), (24, 38)], fill=(238, 228, 204, 255), outline=_OL)
    d.polygon([(40, 40), (46, 38), (52, 89), (42, 89)], fill=(200, 188, 160, 255))
    for y in range(46, 86, 10):
        d.line([(24 + (y - 46) * 0.12, y), (46 + (y - 46) * 0.12, y)], fill=(196, 184, 156, 255))
    d.polygon([(21, 40), (35, 20), (49, 40)], fill=(178, 70, 50, 255), outline=_OL)
    d.rectangle((30, 68, 40, 89), fill=(118, 76, 44, 255), outline=_OL)
    d.pieslice((30, 63, 40, 73), 180, 360, fill=(118, 76, 44, 255), outline=_OL)
    d.rectangle((32, 50, 38, 58), fill=(255, 214, 110, 255), outline=_OL)
    for ang in (45, 135, 225, 315):
        ex, ey = 35 + 25 * math.cos(math.radians(ang)), 30 + 25 * math.sin(math.radians(ang))
        px, py = -math.sin(math.radians(ang)) * 5, math.cos(math.radians(ang)) * 5
        d.line([(35, 30), (ex, ey)], fill=(120, 84, 50, 255), width=2)
        d.polygon([(35 + (ex - 35) * 0.3, 30 + (ey - 30) * 0.3), (ex, ey), (ex + px, ey + py), (35 + (ex - 35) * 0.3 + px, 30 + (ey - 30) * 0.3 + py)],
                  fill=(244, 236, 214, 255), outline=_OL)
    d.ellipse((32, 27, 38, 33), fill=(90, 62, 40, 255), outline=_OL)
    return im


def tower_palace():
    """Palau reial lila amb cúpula d'or i minarets."""
    im, d = _tw_img()
    GOLD, GOLD2 = (244, 200, 74, 255), (196, 146, 34, 255)
    d.rectangle((16, 30, 54, 87), fill=(150, 92, 192, 255), outline=_OL)
    d.rectangle((46, 31, 53, 86), fill=(118, 68, 160, 255))
    d.rectangle((16, 30, 54, 34), fill=GOLD, outline=_OL)
    for x0 in (6, 54):
        d.rectangle((x0, 42, x0 + 10, 87), fill=(172, 112, 214, 255), outline=_OL)
        d.polygon([(x0 - 1, 42), (x0 + 5, 30), (x0 + 11, 42)], fill=GOLD, outline=_OL)
        d.rectangle((x0 + 3, 52, x0 + 7, 60), fill=(255, 226, 130, 255))
    d.polygon([(24, 30), (22, 20), (27, 11), (35, 5), (43, 11), (48, 20), (46, 30)], fill=GOLD, outline=_OL)
    d.polygon([(35, 5), (43, 11), (48, 20), (46, 30), (36, 30)], fill=GOLD2)
    d.line([(35, 0), (35, 6)], fill=GOLD2, width=1)
    d.ellipse((33, 0, 37, 4), fill=(255, 240, 160, 255))
    for x in (22, 32, 42):
        d.pieslice((x, 40, x + 8, 48), 180, 360, fill=(255, 226, 130, 255))
        d.rectangle((x, 44, x + 8, 56), fill=(255, 226, 130, 255), outline=_OL)
    d.rectangle((30, 66, 40, 87), fill=GOLD2, outline=_OL)
    d.pieslice((30, 61, 40, 71), 180, 360, fill=GOLD2, outline=_OL)
    return im


def tower_crypt():
    """Obelisc fosc amb runes que brillen."""
    im, d = _tw_img()
    d.ellipse((8, 14, 62, 86), fill=(190, 70, 255, 40))
    d.rectangle((12, 84, 58, 89), fill=(50, 48, 58, 255), outline=_OL)
    d.rectangle((17, 78, 53, 84), fill=(62, 58, 72, 255), outline=_OL)
    d.polygon([(24, 78), (46, 78), (41, 22), (35, 4), (29, 22)], fill=(40, 34, 52, 255), outline=(14, 10, 20, 255))
    d.polygon([(35, 4), (41, 22), (46, 78), (35, 78)], fill=(28, 24, 40, 255))
    for x0, y0, x1, y1 in ((10, 84, 14, 66), (60, 84, 56, 66)):
        d.polygon([(x0, y0), ((x0 + x1) // 2, y1 - 8), (x1 + (4 if x1 < 30 else -4), y0)], fill=(54, 48, 66, 255), outline=_OL)
    RU = (214, 90, 255, 255)
    d.line([(35, 22), (35, 72)], fill=RU)
    for y in range(28, 72, 9):
        d.line([(31, y), (39, y + 3)], fill=RU)
        d.line([(39, y), (31, y + 3)], fill=(255, 130, 140, 255))
    d.ellipse((33, 10, 37, 14), fill=(255, 120, 150, 255))
    return im


TOWER_FUNCS = {"stone": tower_stone, "crystal": tower_crystal, "castle": tower_castle, "tree": tower_tree,
               "mill": tower_mill, "palace": tower_palace, "crypt": tower_crypt}


def hive_cannon():
    """Trompa de llautó que surt del cim del rusc: bufa núvols de pol·len (dibuix pixel a pixel)."""
    im = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    OUT = (36, 22, 8, 255)
    # bufador de cuir (a l'esquerra) i bossa de pol·len
    d.ellipse((1, 17, 11, 28), fill=(128, 84, 44, 255), outline=OUT)
    d.arc((3, 19, 9, 26), 200, 340, fill=(190, 140, 84, 255))
    d.line([(10, 22), (14, 22)], fill=OUT)
    # tub i campana (eix de la base A cap a la boca B)
    ax, ay, bx, by = 13.0, 24.0, 31.0, 7.0
    ln = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / ln, (by - ay) / ln
    nx, ny = -dy, dx
    left, right = [], []
    for k in range(0, 21):
        t = k / 20.0
        r = 2.4 + 5.6 * (max(0.0, t - 0.35) / 0.65) ** 2.0
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        left.append((px + nx * r, py + ny * r))
        right.append((px - nx * r, py - ny * r))
    d.polygon(left + right[::-1], fill=(214, 160, 62, 255), outline=OUT)
    hl = [(ax + (bx - ax) * (k / 20.0) + nx * (0.5 + 4.8 * (max(0.0, k / 20.0 - 0.35) / 0.65) ** 2.0 * 0.6),
           ay + (by - ay) * (k / 20.0) + ny * (0.5 + 4.8 * (max(0.0, k / 20.0 - 0.35) / 0.65) ** 2.0 * 0.6)) for k in range(2, 19)]
    d.line(hl, fill=(255, 226, 140, 255))
    # anells d'or
    for t in (0.34, 0.62):
        r = 2.4 + 5.6 * (max(0.0, t - 0.35) / 0.65) ** 2.0 + 0.9
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        d.line([(px + nx * r, py + ny * r), (px - nx * r, py - ny * r)], fill=(250, 214, 110, 255), width=2)
    # boca amb la brillantor del pol·len
    r = 8.0
    d.ellipse((bx - 3.4, by - r, bx + 3.4, by + r), fill=(60, 30, 10, 255), outline=(250, 214, 110, 255))
    d.ellipse((bx - 1.6, by - 4.5, bx + 2.0, by + 4.5), fill=(255, 214, 80, 255))
    # coll i base sobre el rusc
    d.rectangle((9, 24, 17, 29), fill=(150, 96, 44, 255), outline=OUT)
    d.line([(10, 26), (16, 26)], fill=(200, 150, 80, 255))
    d.point((11, 28), fill=(250, 214, 110, 255))
    d.point((15, 28), fill=(250, 214, 110, 255))
    return im


def fx_muzzle_frames(n=5):
    out = []
    rnd = random.Random(4)
    puffs = [(rnd.uniform(0, 6.28), rnd.uniform(0.5, 1.0)) for _ in range(9)]
    for i in range(n):
        im, d = _fx(60, 60)
        t = (i + 1) / n
        cx = cy = 30
        if i < 3:
            for k in range(8):
                ang = k * math.pi / 4 + 0.3
                ll = (10 + t * 16) * (1.0 if k % 2 == 0 else 0.6)
                d.polygon([(cx + math.cos(ang - 0.25) * 3, cy + math.sin(ang - 0.25) * 3), (cx + math.cos(ang) * ll, cy + math.sin(ang) * ll),
                           (cx + math.cos(ang + 0.25) * 3, cy + math.sin(ang + 0.25) * 3)], fill=(255, 220, 110, 255 - i * 50))
            d.ellipse((cx - 8 + i * 2, cy - 8 + i * 2, cx + 8 - i * 2, cy + 8 - i * 2), fill=(255, 250, 220, 255))
        for ang, f in puffs:
            rr = 6 + t * 22 * f
            x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
            a = int(200 * (1 - t * 0.8))
            d.ellipse((x - 5 * (0.6 + t), y - 5 * (0.6 + t), x + 5 * (0.6 + t), y + 5 * (0.6 + t)), fill=(220, 214, 200, a))
        out.append(im)
    return out
# ----------------------------------------------------------------- CONJUNT
def build_sprites(progress=None):
    """Genera TOTS els sprites. Retorna {nom: imatge PIL o [fotogrames]}."""
    out = {}
    total = len(BEES) + len(ENEMY_FUNCS) + 19 + 3 + 17 + 3 + 10
    n = [0]

    def tick():
        n[0] += 1
        if progress:
            progress(min(1.0, n[0] / total))
    global F, PIX, DITH, RAMP_N
    F, PIX, DITH, RAMP_N = 1.0, 1, 0.2, 9          # abelles i enemics: píxel fi i ombres suaus
    try:
        for k, sp in BEES.items():
            out["ally_" + k] = [up(f) for f in crop_union([pad(hard(bee(sp, f))) for f in range(NF + 2)])]
            tick()
        for k, fn in ENEMY_FUNCS.items():
            fr = [pad(hard(fn(f)), 12) for f in range(NF)]
            if k in ("wasp", "hornet"):
                fr += [pad(hard(fn(NF)), 12), pad(hard(fn(NF + 1)), 12)]
            else:
                fr += [lean(fr[0], -6), lean(fr[0], 10)]
            out["enemy_" + k] = [up(f) for f in crop_union(fr)]
            tick()
    finally:
        F, PIX, DITH, RAMP_N = 0.5, 2, 0.55, 5
    for name, fn in (("base_hive", hive), ("base_anthill", anthill), ("base_stump", stump), ("base_nest", nest),
                     ("base_swamp", swamp_base), ("base_crystal", crystal_base), ("base_volcano", volcano_base),
                     ("base_tower", tower_base), ("base_sandcastle", sandcastle), ("base_igloo", igloo),
                     ("base_ruins", ruins_temple), ("base_cursed", cursed_tree), ("base_scarecrow", scarecrow),
                     ("base_tiki", tiki), ("base_mine", mine_entrance), ("base_crypt", crypt),
                     ("base_icespire", ice_spire), ("base_obelisk", obelisk), ("hive_cannon", hive_cannon)):
        out[name] = up(hard(fn()))
        tick()
    for sk, fn in TOWER_FUNCS.items():
        out["base_hive_" + sk] = up(hard(fn()))
    for ph in range(3):
        out["base_queen_%d" % ph] = [up(hard(queen_lair(ph, f))) for f in (0, 2, 3)]
        tick()
    for nm, fn in (("meadow", bg_meadow), ("forest", bg_forest), ("desert", bg_desert), ("swamp", bg_swamp),
                   ("cave", bg_cave), ("volcano", bg_volcano), ("storm", bg_storm), ("lair", bg_lair),
                   ("beach", bg_beach), ("snow", bg_snow), ("ruins", bg_ruins), ("farm", bg_farm), ("jungle", bg_jungle),
                   ("mine", bg_mine), ("graveyard", bg_graveyard), ("glacier", bg_glacier), ("ash", bg_ash)):
        for layer, im in fn().items():
            out["bg_%s_%s" % (nm, layer)] = up(im)
        tick()
    for i in range(3):
        out["cloud_%d" % i] = up(hard(cloud_sprite(i + 1)))
        tick()
    out["ui_panel"] = up(ui_panel())
    for name, fn in (("icon_honey", icon_honey), ("icon_cannon", icon_cannon), ("proj_mud", proj_mud),
                     ("proj_orb", proj_orb), ("proj_pollen", proj_pollen), ("proj_web", proj_web),
                     ("proj_tongue", proj_tongue), ("proj_dust", proj_dust)):
        out[name] = up(hard(fn()))
    tick()
    out.update(build_fx())
    out.update(build_fx2())
    out.update(build_fx3())
    tick()
    if progress:
        progress(1.0)
    return out


# >>> ART_END
def _src_hash(start_tag, end_tag):
    """Hash del tros de codi entre dues etiquetes: la memòria cau s'invalida si canvia el dibuix."""
    try:
        with open(os.path.abspath(__file__), "r", encoding="utf-8") as f:
            txt = f.read()
        a = txt.index("# >>> " + start_tag)
        b_ = txt.index("# >>> " + end_tag)
        return hashlib.md5(txt[a:b_].encode("utf-8")).hexdigest()
    except Exception:
        return "x"


def _pack(v):
    if isinstance(v, list):
        return [_pack(x) for x in v]
    return (v.mode, v.size, zlib.compress(v.tobytes(), 4))


class RawImg:
    """Imatge RGBA ja generada (sense Pillow): només cal tobytes() i size."""

    def __init__(self, mode, size, data):
        self.mode, self.size, self._d = mode, size, data

    def tobytes(self):
        return self._d


def _asset_path(name):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name)


def _unpack(v):
    if isinstance(v, list):
        return [_unpack(x) for x in v]
    if HAS_PIL:
        return Image.frombytes(v[0], v[1], zlib.decompress(v[2]))
    return RawImg(v[0], v[1], zlib.decompress(v[2]))


def get_sprites(use_cache=True, progress=None):
    if not HAS_PIL:                                  # web: sprites pre-generats
        with open(_asset_path("sprites.bin"), "rb") as f:
            data = pickle.load(f)
        return {k: _unpack(v) for k, v in data["imgs"].items()}
    path = os.path.join(data_dir(), "sprites_cache.bin")
    h = _src_hash("ART_START", "ART_END")
    if use_cache:
        try:
            with open(path, "rb") as f:
                data = pickle.load(f)
            if data.get("hash") == h:
                return {k: _unpack(v) for k, v in data["imgs"].items()}
        except Exception:
            pass
    out = build_sprites(progress)
    if use_cache:
        try:
            with open(path, "wb") as f:
                pickle.dump(dict(hash=h, imgs={k: _pack(v) for k, v in out.items()}), f, protocol=4)
        except Exception:
            pass
    return out


def bake_assets(folder="assets"):
    """Genera sprites i so i els desa a ./assets (per a la versió web). Cal Pillow."""
    os.makedirs(folder, exist_ok=True)
    imgs = build_sprites()
    with open(os.path.join(folder, "sprites.bin"), "wb") as f:
        pickle.dump(dict(imgs={k: _pack(v) for k, v in imgs.items()}), f, protocol=4)
    aud = build_audio()
    with open(os.path.join(folder, "sounds.bin"), "wb") as f:
        pickle.dump(dict(sfx={k: zlib.compress(v, 6) for k, v in aud["sfx"].items()},
                         music={k: zlib.compress(v, 6) for k, v in aud["music"].items()}), f, protocol=4)
    print("Assets desats a", os.path.abspath(folder))


def export_sprites(folder="sprites"):
    os.makedirs(folder, exist_ok=True)
    for name, v in build_sprites().items():
        if isinstance(v, list):
            for i, im in enumerate(v):
                im.save(os.path.join(folder, "%s_%d.png" % (name, i)))
        else:
            v.save(os.path.join(folder, name + ".png"))
    print("Sprites guardats a", os.path.abspath(folder))


# =====================================================================
#  SO I MÚSICA (sintetitzats per codi; es guarden en memòria cau)
# =====================================================================
# >>> AUDIO_START
SR = 16000
_TN = 2048
_SIN = [math.sin(2 * math.pi * i / _TN) for i in range(_TN)]


def _osc(kind, ph):
    x = ph - int(ph)
    if kind == "sine":
        return _SIN[int(x * _TN) & (_TN - 1)]
    if kind == "tri":
        return 4 * x - 1 if x < 0.5 else 3 - 4 * x
    if kind == "saw":
        return 2 * x - 1
    return 1.0 if x < 0.5 else -1.0


def tone(freq, dur, kind="sine", vol=0.5, f_end=None, attack=0.004, release=0.05, vib=0.0, noise=0.0, rnd=None):
    n = int(SR * dur)
    out = [0.0] * n
    ph = 0.0
    nr = rnd or random.Random(3)
    inv = 1.0 / SR
    for i in range(n):
        t = i * inv
        f = freq if f_end is None else freq + (f_end - freq) * (i / n)
        if vib:
            f *= 1 + vib * _SIN[int(t * 7 * _TN) & (_TN - 1)]
        ph += f * inv
        v = _osc(kind, ph)
        if noise:
            v = v * (1 - noise) + nr.uniform(-1, 1) * noise
        e = t / attack if t < attack else 1.0
        rem = dur - t
        if rem < release:
            e *= rem / release
        out[i] = v * e * vol
    return out


def cat(*parts):
    out = []
    for p in parts:
        out.extend(p)
    return out


def mix(*parts):
    n = max(len(p) for p in parts)
    out = [0.0] * n
    for p in parts:
        for i, v in enumerate(p):
            out[i] += v
    return out


def pcm(samples, gain=1.0):
    return array.array("h", [int(max(-1.0, min(1.0, s * gain)) * 30000) for s in samples]).tobytes()


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def build_sfx():
    r = random.Random(5)
    s = {}
    s["click"] = tone(900, 0.04, "square", 0.22, 600, 0.001, 0.03)
    s["buzz"] = tone(150, 0.15, "saw", 0.2, 290, 0.01, 0.07, vib=0.06)
    s["hit"] = mix(tone(170, 0.06, "sine", 0.4, 90, 0.001, 0.04),
                   tone(1, 0.05, "sine", 0.22, None, 0.001, 0.04, noise=1.0, rnd=r))
    s["sting"] = tone(950, 0.09, "square", 0.16, 420, 0.001, 0.05)
    s["die"] = tone(420, 0.28, "tri", 0.34, 70, 0.002, 0.12)
    s["boom"] = mix(tone(70, 0.4, "sine", 0.5, 40, 0.002, 0.25),
                    tone(1, 0.4, "sine", 0.32, None, 0.001, 0.3, noise=1.0, rnd=r))
    s["cannon"] = mix(tone(240, 0.5, "saw", 0.26, 60, 0.002, 0.3),
                      tone(1, 0.18, "sine", 0.3, None, 0.001, 0.15, noise=1.0, rnd=r))
    s["coin"] = cat(tone(880, 0.07, "square", 0.18, None, 0.002, 0.03), tone(1320, 0.12, "square", 0.18, None, 0.002, 0.08))
    s["shake"] = tone(300, 0.05, "tri", 0.3, 200, 0.001, 0.03)
    s["reveal"] = cat(*[tone(hz(m), 0.1, "tri", 0.3, None, 0.004, 0.06) for m in (72, 76, 79, 84)])
    s["win"] = cat(*[tone(hz(m), 0.16, "tri", 0.3, None, 0.004, 0.08) for m in (72, 76, 79, 84, 79, 84)])
    s["lose"] = cat(*[tone(hz(m), 0.22, "tri", 0.3, None, 0.004, 0.1) for m in (69, 65, 62, 57)])
    s["warn"] = cat(tone(1000, 0.08, "square", 0.14, None, 0.002, 0.03), tone(0.001, 0.06, "sine", 0.0),
                    tone(1000, 0.08, "square", 0.14, None, 0.002, 0.03))
    s["roar"] = mix(tone(95, 0.7, "saw", 0.3, 55, 0.02, 0.3, vib=0.1),
                    tone(1, 0.5, "sine", 0.2, None, 0.01, 0.3, noise=1.0, rnd=r))
    s["heal"] = cat(tone(hz(76), 0.07, "sine", 0.2), tone(hz(83), 0.1, "sine", 0.2, None, 0.004, 0.07))
    s["slash"] = mix(tone(1, 0.09, "sine", 0.22, None, 0.001, 0.07, noise=1.0, rnd=r), tone(1500, 0.09, "saw", 0.1, 700, 0.001, 0.06))
    s["thud"] = mix(tone(95, 0.16, "sine", 0.5, 45, 0.001, 0.1), tone(1, 0.08, "sine", 0.2, None, 0.001, 0.06, noise=1.0, rnd=r))
    s["zap"] = cat(tone(1700, 0.06, "square", 0.14, 700, 0.001, 0.03), tone(900, 0.07, "square", 0.12, 1500, 0.001, 0.04))
    s["magic"] = cat(tone(hz(84), 0.05, "sine", 0.2), tone(hz(88), 0.05, "sine", 0.2), tone(hz(91), 0.08, "sine", 0.2, None, 0.004, 0.06))
    s["crit"] = mix(tone(320, 0.12, "saw", 0.3, 110, 0.001, 0.08), tone(1900, 0.07, "square", 0.14, 900, 0.001, 0.04))
    s["ability"] = cat(tone(420, 0.14, "saw", 0.22, 950, 0.004, 0.05), tone(950, 0.22, "tri", 0.26, None, 0.004, 0.12))
    s["levelup"] = cat(*[tone(hz(m), 0.09, "tri", 0.3, None, 0.003, 0.05) for m in (72, 76, 79, 84, 88)])
    s["confetti"] = tone(1, 0.35, "sine", 0.18, None, 0.01, 0.3, noise=1.0, rnd=r)
    # Original, distinct cues; short envelopes keep effects clear at x4.
    for key, low, high in (("amber", 68, 160), ("obsidian", 46, 105),
                           ("void", 170, 950), ("forest", 95, 260), ("dragon", 55, 390)):
        s["enter_"+key] = mix(tone(low, .85, "tri", .34, low*.7, .03, .4),
                              tone(high, .65, "sine", .20, high*.5, .04, .35, vib=.06))
        s["impact_"+key] = mix(tone(low, .27, "sine", .43, low*.65, .002, .18),
                               tone(high, .19, "tri", .15, high*.55, .002, .13, noise=.25, rnd=r))
    s["bee_fast"] = tone(230, .11, "tri", .19, 490, .005, .045, vib=.08)
    s["bee_heavy"] = tone(100, .19, "tri", .26, 155, .01, .09)
    s["bee_magic"] = cat(tone(660,.065,"sine",.20),tone(990,.11,"sine",.20))
    for rarity, notes in (("common",(67,72)),("rare",(67,71,74)),("epic",(64,67,71,76)),
                          ("legend",(60,67,72,76,79)),("mythic",(60,64,67,72,79,84))):
        s["relic_"+rarity] = cat(*[tone(hz(m),.13,"tri",.25,None,.008,.075) for m in notes])
    return {k: pcm(v) for k, v in s.items()}


_MUSIC = {
    "calm": dict(bpm=92, root=60, prog=[(0, 4, 7), (5, 9, 12), (9, 12, 16), (7, 11, 14)], scale=[0, 2, 4, 7, 9], seed=1,
                 pad="sine", bass="tri", mel="sine", density=0.45),
    "tense": dict(bpm=76, root=57, prog=[(0, 3, 7), (8, 12, 15), (5, 8, 12), (7, 11, 14)], scale=[0, 3, 5, 7, 10], seed=2,
                  pad="tri", bass="sine", mel="tri", density=0.35),
    "epic": dict(bpm=118, root=62, prog=[(0, 3, 7), (-4, 0, 3), (-2, 2, 5), (-5, -1, 2)], scale=[0, 3, 5, 7, 10], seed=3,
                 pad="saw", bass="tri", mel="tri", density=0.55),
    "boss": dict(bpm=132, root=64, prog=[(0, 3, 7), (-4, 0, 3), (-7, -3, 0), (-5, -2, 2)], scale=[0, 3, 5, 6, 7, 10], seed=4,
                 pad="saw", bass="square", mel="saw", density=0.6),
}


# Each guardian has a distinct motif, harmony and final-phase arrangement.
for _key, _bpm, _root, _prog, _scale, _pad, _mel in (
    ("amber",104,50,[(0,3,7),(-5,-2,2),(3,7,10),(-2,1,5)],[0,3,5,7,10],"tri","tri"),
    ("obsidian",88,45,[(0,3,6),(-2,1,5),(1,4,7),(-5,-2,2)],[0,1,3,6,7],"tri","saw"),
    ("void",116,61,[(0,3,7),(6,9,13),(-3,0,4),(1,4,8)],[0,1,3,6,9],"sine","sine"),
    ("forest",96,55,[(0,3,7),(5,8,12),(-4,0,3),(-2,1,5)],[0,2,3,7,9],"sine","tri"),
    ("dragon",124,48,[(0,3,7),(8,12,15),(10,14,17),(-5,-1,2)],[0,2,3,5,7,10],"tri","saw")):
    _MUSIC["guardian_"+_key] = dict(bpm=_bpm,root=_root,prog=_prog,scale=_scale,seed=30+len(_MUSIC),
                                      pad=_pad,bass="tri",mel=_mel,density=.52)
    _MUSIC["guardian_"+_key+"_final"] = dict(_MUSIC["guardian_"+_key],bpm=int(_bpm*1.16),
                                               density=.86,final=True)
_MUSIC["hive"] = dict(_MUSIC["calm"],bpm=72,root=65,seed=83,density=.28)
_MUSIC["victory"] = dict(_MUSIC["calm"],bpm=108,root=67,seed=84,density=.65)
_MUSIC["defeat"] = dict(_MUSIC["tense"],bpm=62,root=52,seed=85,density=.22)
# Original Formicaria motifs; baked with the existing audio pipeline.
_MUSIC["empire_rebellion"]=dict(_MUSIC["tense"],bpm=98,root=50,prog=[(0,3,7),(5,8,12),(3,7,10),(-2,1,5)],seed=151,density=.5)
_MUSIC["empire_alliance"]=dict(_MUSIC["epic"],bpm=108,root=55,prog=[(0,4,7),(5,9,12),(2,5,9),(7,11,14)],scale=[0,2,4,7,9],seed=152,density=.56)
_MUSIC["empire_queen"]=dict(_MUSIC["boss"],bpm=112,root=56,prog=[(0,3,7),(1,4,8),(-4,0,3),(-5,-1,2)],seed=153,density=.48)
_MUSIC["empire_queen_final"]=dict(_MUSIC["empire_queen"],bpm=136,density=.75,final=True)
_MUSIC["empire_origin"]=dict(_MUSIC["boss"],bpm=94,root=46,prog=[(0,3,6),(6,9,12),(-2,1,5),(1,4,8)],scale=[0,1,3,6,9],seed=154,pad="tri",density=.48)
_MUSIC["empire_origin_final"]=dict(_MUSIC["empire_origin"],bpm=144,pad="saw",density=.86,final=True)


def _note(buf, start, dur, freq, kind, vol, attack, release):
    i0 = int(start * SR)
    n = int(dur * SR)
    inv = 1.0 / SR
    ph = 0.0
    last = len(buf)
    for i in range(n):
        j = i0 + i
        if j >= last:
            break
        t = i * inv
        ph += freq * inv
        e = t / attack if t < attack else 1.0
        rem = dur - t
        if rem < release:
            e *= rem / release
        buf[j] += _osc(kind, ph) * e * vol


def make_music(kind):
    c = _MUSIC[kind]
    beat = 60.0 / c["bpm"]
    bars = 4
    total = bars * 4 * beat
    buf = [0.0] * int(total * SR)
    rnd = random.Random(c["seed"])
    for bar in range(bars):
        t0 = bar * 4 * beat
        chord = c["prog"][bar]
        for off in chord:
            _note(buf, t0, 4 * beat, hz(c["root"] + off), c["pad"], 0.05, 0.35, 0.45)
        for b in range(4):
            _note(buf, t0 + b * beat, beat * 0.85, hz(c["root"] + chord[0] - 24), c["bass"], 0.16, 0.01, 0.08)
        if kind in ("epic", "boss") or kind.startswith(("guardian_","empire_queen","empire_origin")):
            for b in range(8):
                _note(buf, t0 + b * beat * 0.5 + beat * 0.25, beat * 0.18, hz(c["root"] + chord[0] - 24), "square", 0.05,
                      0.005, 0.05)
        if c.get("final"):
            for b in range(4):
                _note(buf,t0+b*beat,beat*.28,hz(c["root"]+chord[0]-12),"tri",.10,.003,.08)
        sc = c["scale"]
        for step in range(8):
            if rnd.random() < c["density"]:
                d = rnd.randrange(len(sc) * 2)
                m = c["root"] + 12 + sc[d % len(sc)] + 12 * (d // len(sc))
                _note(buf, t0 + step * beat * 0.5, beat * 0.42, hz(m), c["mel"], 0.07, 0.01, 0.12)
    peak = max(1e-6, max(abs(v) for v in buf))
    g = 0.55 / peak
    return pcm([v * g for v in buf])


def build_audio(progress=None):
    out = {"sfx": build_sfx(), "music": {}}
    for i, k in enumerate(_MUSIC):
        out["music"][k] = make_music(k)
        if progress:
            progress((i + 1) / len(_MUSIC))
    return out
# >>> AUDIO_END


def get_audio(progress=None):
    baked = _asset_path("sounds.bin")
    if (WEB or not HAS_PIL) and os.path.exists(baked):   # web: so pre-generat
        with open(baked, "rb") as f:
            data = pickle.load(f)
        return {"sfx": {k: zlib.decompress(v) for k, v in data["sfx"].items()},
                "music": {k: zlib.decompress(v) for k, v in data["music"].items()}}
    path = os.path.join(data_dir(), "sounds_cache.bin")
    h = _src_hash("AUDIO_START", "AUDIO_END")
    try:
        with open(path, "rb") as f:
            data = pickle.load(f)
        if data.get("hash") == h:
            return {"sfx": {k: zlib.decompress(v) for k, v in data["sfx"].items()},
                    "music": {k: zlib.decompress(v) for k, v in data["music"].items()}}
    except Exception:
        pass
    out = build_audio(progress)
    try:
        with open(path, "wb") as f:
            pickle.dump(dict(hash=h, sfx={k: zlib.compress(v, 3) for k, v in out["sfx"].items()},
                             music={k: zlib.compress(v, 3) for k, v in out["music"].items()}), f, protocol=4)
    except Exception:
        pass
    return out


# =====================================================================
#  JOC
# =====================================================================
import datetime
import time as _time
import json
import shutil

W, H = 1080, 540  # format panoràmic 2:1
from battle_clock import STEP, advance_battle, active as battle_active
import relics
import localization as loc
import hive_expansion as expansion
import legend_art
import hive_ui
import empire_expansion as empire
import empire_story
import empire_bees
import empire_fx
import empire_world
import great_hive
import ant_battle
import campaign_bridge as bridge
import survival_bosses as guardians
import guardian_art
screen = None
clock = None
FONT = FONT_S = FONT_M = FONT_B = None
IMG = {}
PF = "consolas,couriernew,dejavusansmono,monospace"

# paleta apagada
C_TXT = (232, 222, 196)
C_DARK = (38, 26, 14)
C_GOLD = (214, 190, 120)
C_BORDER = (20, 15, 12)
C_BTN = (190, 150, 70)
C_BTN_HOVER = (214, 176, 98)
C_BTN_OFF = (84, 74, 64)
C_PRI = (88, 158, 76)                  # acció principal de cada pantalla (jugar, cobrar, continuar)
C_PRI_HOVER = (112, 184, 98)
C_TAB_OFF = (104, 76, 42)              # pestanya no triada (es pot clicar)
C_RED = (176, 70, 60)
C_GREEN = (96, 160, 90)
C_WOOD = (122, 88, 48)
C_WOOD_D = (66, 44, 22)
C_WOOD_L = (170, 130, 74)
C_BG = (50, 58, 50)
C_HEX = (62, 72, 60)
C_CARD = (44, 38, 34)
RAR_COL = {"common": (150, 142, 124), "rare": (96, 136, 176), "legend": (222, 184, 74), "mythic": (232, 100, 170)}
RAR_NAME = {"common": "Comuna", "rare": "Rara", "legend": "Llegendària", "mythic": "Mítica"}

GROUND = 392
UI_Y = 440
CAT_BASE_X = 78
ENEMY_BASE_X = W - 90
MAX_LV = 15
DECK_SIZE = 5
DECK_MAX = 6
MAIN_STAGES = 24
INDOOR_BG = {"bg_mine", "bg_cave", "bg_lair"}
MAX_BEES, MAX_BEES_SURV = 20, 30
WALLET_MAX = 8
MAX_CANNON = 8
CAT_BASE_HP = 3000
SAVE_VERSION = 12


# ------------------------------------------------------------ DADES
from bee_catalog import B, RANGED_STYLES, STYLE_NAME, BEE_UNITS, BEE_BY_KEY, ROLE_OF, ROLE_INFO, AIR_KEYS, UPG_BASE
import evolution
import evolution_art
import evolution_ui
import codex_ui
import hive_evolution
import titan_art
evolution_art.configure(globals())

ENEMIES = {
    "eternal_guardian": dict(name="Tità de l'Ambre", sprite="royal_spawn", scale=1.0, hp=32000, atk=160, range=55, speed=64, atkcd=1.2,
                             kb=3, r=58, reward=1000, hover=0, ranged=False, style="bite"),
    "royal_larva": dict(name="Larva Reina", sprite="royal_spawn", scale=1.5, hp=15000, atk=58, range=30, speed=28, atkcd=1.3,
                        kb=5, r=56, reward=600, hover=0, ranged=False, style="crunch"),
    "royal_butterfly": dict(name="Papallona Reial", hp=9000, atk=62, range=170, speed=40, atkcd=1.4, kb=5, r=48, reward=700,
                            hover=70, ranged=True, style="orb", proj="proj_orb"),
    "ghost_wasp": dict(name="Vespa Espectral", hp=520, atk=34, range=22, speed=118, atkcd=0.8, kb=2, r=19,
                       reward=44, hover=44, ranged=False, style="venom"),
    "royal_spawn": dict(name="Cria Reial", hp=3600, atk=46, range=26, speed=34, atkcd=1.3, kb=4, r=40,
                        reward=320, hover=0, ranged=False, style="crunch"),
    "ant": dict(name="Formiga", hp=70, atk=5, range=18, speed=42, atkcd=1.0, kb=1, r=20,
                reward=12, hover=0, ranged=False, style="bite"),
    "spider": dict(name="Aranya", hp=45, atk=4, range=85, speed=75, atkcd=1.4, kb=1, r=16,
                   reward=10, hover=0, ranged=True, style="web", proj="proj_web"),
    "beetle": dict(name="Escarabat", hp=420, atk=16, range=20, speed=55, atkcd=1.0, kb=2, r=22,
                   reward=35, hover=0, ranged=False, style="ram"),
    "wasp": dict(name="Vespa", hp=300, atk=20, range=20, speed=95, atkcd=0.9, kb=2, r=18,
                 reward=30, hover=22, ranged=False, style="venom"),
    "mantis": dict(name="Mantis", hp=700, atk=28, range=60, speed=50, atkcd=1.3, kb=2, r=22,
                   reward=60, hover=0, ranged=False, style="claw"),
    "hornet": dict(name="Vespa Asiàtica", hp=1600, atk=40, range=24, speed=30, atkcd=1.4, kb=3, r=34,
                   reward=120, hover=30, ranged=False, style="stomp"),
    "alien": dict(name="Alien", hp=700, atk=28, range=100, speed=50, atkcd=1.5, kb=2, r=22,
                  reward=60, hover=34, ranged=True, style="orb", proj="proj_orb"),
    "frog": dict(name="Granota", hp=260, atk=12, range=115, speed=48, atkcd=1.7, kb=2, r=24,
                 reward=28, hover=0, ranged=True, style="tongue", proj="proj_tongue"),
    "dragonfly": dict(name="Libèl·lula", hp=130, atk=13, range=20, speed=125, atkcd=0.7, kb=1, r=18,
                      reward=18, hover=40, ranged=False, style="sting"),
    "scorpion": dict(name="Escorpí", hp=950, atk=26, range=22, speed=40, atkcd=1.3, kb=3, r=26,
                     reward=55, hover=0, ranged=False, style="venom"),
    "centipede": dict(name="Centpeus", hp=1300, atk=16, range=24, speed=36, atkcd=0.9, kb=3, r=32,
                      reward=70, hover=0, ranged=False, style="crunch"),
    "fireant": dict(name="Formiga de foc", hp=120, atk=10, range=18, speed=62, atkcd=0.8, kb=1, r=20,
                    reward=16, hover=0, ranged=False, style="burn"),
    "scorpion_king": dict(name="Escorpí Rei", hp=5600, atk=52, range=30, speed=34, atkcd=1.5, kb=4, r=46,
                          reward=420, hover=0, ranged=False, style="venom"),
    "swallow": dict(name="Oreneta", hp=1900, atk=58, range=30, speed=115, atkcd=1.8, kb=3, r=32,
                    reward=220, hover=60, ranged=False, style="dive"),
    "hornet_guard": dict(name="Guàrdia Reial", hp=2200, atk=56, range=26, speed=40, atkcd=1.2, kb=4, r=38,
                         reward=160, hover=30, ranged=False, style="stomp", sprite="hornet"),
    "snail": dict(name="Cargol", hp=800, atk=7, range=18, speed=22, atkcd=1.3, kb=4, r=26,
                  reward=30, hover=0, ranged=False, style="slime"),
    "termite": dict(name="Tèrmit", hp=55, atk=5, range=16, speed=66, atkcd=0.7, kb=1, r=16,
                    reward=8, hover=0, ranged=False, style="bite"),
    "locust": dict(name="Llagosta", hp=160, atk=14, range=20, speed=105, atkcd=0.9, kb=2, r=20,
                   reward=20, hover=0, ranged=False, style="ram"),
    "crab": dict(name="Cranc", hp=430, atk=18, range=20, speed=46, atkcd=1.1, kb=3, r=24,
                 reward=32, hover=0, ranged=False, style="crunch"),
    "mosquito": dict(name="Mosquit", hp=80, atk=7, range=18, speed=100, atkcd=0.8, kb=1, r=16,
                     reward=14, hover=44, ranged=False, style="drain"),
    "crab_king": dict(name="Cranc Rei", hp=5400, atk=50, range=28, speed=32, atkcd=1.5, kb=4, r=44,
                      reward=400, hover=0, ranged=False, style="stomp"),
    "bat": dict(name="Rata penada", hp=230, atk=22, range=20, speed=105, atkcd=1.0, kb=2, r=18,
                reward=26, hover=46, ranged=False, style="dive"),
    "widow": dict(name="Vídua negra", hp=390, atk=20, range=90, speed=60, atkcd=1.3, kb=2, r=20,
                  reward=40, hover=0, ranged=True, style="webvenom", proj="proj_web"),
    "moth": dict(name="Arna", hp=270, atk=14, range=105, speed=62, atkcd=1.6, kb=2, r=20,
                 reward=32, hover=44, ranged=True, style="dust", proj="proj_dust"),
    "frostbeetle": dict(name="Escarabat de gel", hp=920, atk=24, range=20, speed=48, atkcd=1.1, kb=3, r=26,
                        reward=50, hover=0, ranged=False, style="frost"),
    "stag": dict(name="Cérvol volant", hp=1750, atk=46, range=24, speed=42, atkcd=1.3, kb=4, r=30,
                 reward=90, hover=0, ranged=False, style="joust"),
    "tarantula": dict(name="Taràntula", hp=5400, atk=44, range=110, speed=30, atkcd=1.6, kb=5, r=46,
                      reward=380, hover=0, ranged=True, style="webvenom", proj="proj_web"),
    "mantis_king": dict(name="Mantis Rei", hp=6200, atk=60, range=70, speed=36, atkcd=1.3, kb=5, r=46,
                        reward=430, hover=0, ranged=False, style="claw"),
    "cricket": dict(name="Grill", hp=190, atk=16, range=20, speed=100, atkcd=0.9, kb=2, r=20,
                    reward=22, hover=0, ranged=False, style="ram"),
    "earthworm": dict(name="Cuc de terra", hp=760, atk=9, range=18, speed=28, atkcd=1.3, kb=4, r=28,
                      reward=34, hover=0, ranged=False, style="slime"),
    "firefly": dict(name="Lluerna", hp=170, atk=22, range=95, speed=58, atkcd=1.4, kb=1, r=18,
                    reward=28, hover=40, ranged=True, style="orb", proj="proj_orb"),
    "rhino": dict(name="Escarabat rinoceront", hp=5800, atk=54, range=26, speed=34, atkcd=1.4, kb=5, r=48,
                  reward=420, hover=0, ranged=False, style="joust"),
    "toad_king": dict(name="Gripau Rei", hp=5600, atk=46, range=135, speed=30, atkcd=1.8, kb=5, r=48,
                      reward=420, hover=0, ranged=True, style="tongue", proj="proj_tongue"),
}
ENEMIES.update(guardians.definitions())
ENEMIES.update(empire.enemy_definitions(ENEMIES))

# spawns: (enemic, primer_segon, interval, màxim_total)  |  events: hordes i mini-caps en un segon concret
# rec = nivell d'abelles recomanat  |  par = temps (s) per a la 2a estrella  |  cada nivell té 3-4 varietats d'enemics
STAGES = [
    dict(name="1. El Prat de Flors", diff=1, rec=1, par=120, base_hp=1500, mult=1.0, amult=1.0, cap=10, boss=False,
         bg="bg_meadow", base="base_anthill", base_off=22, amb="pollen", clouds=True,
         spawns=[("ant", 2, 7, 99), ("spider", 10, 10, 8), ("snail", 18, 18, 5)], events=[]),
    dict(name="2. El Bosc Fosc", diff=2, rec=1, par=140, base_hp=3200, mult=1.15, amult=1.0, cap=10, boss=False,
         bg="bg_forest", base="base_stump", base_off=22, amb="fireflies", clouds=False,
         spawns=[("termite", 2, 4, 99), ("spider", 6, 9, 99), ("beetle", 26, 18, 99)],
         events=[dict(t=45, units=[("termite", 8)], msg="Horda de tèrmits!")]),
    dict(name="3. El Camp de Blat", diff=3, rec=2, par=260, base_hp=4300, mult=1.50, amult=1.25, cap=10, boss=False,
         bg="bg_farm", base="base_scarecrow", base_off=6, amb="pollen", clouds=True,
         spawns=[("cricket", 2, 5, 99), ("ant", 4, 7, 99), ("locust", 10, 9, 99), ("earthworm", 18, 20, 6)],
         events=[dict(t=50, units=[("locust", 8)], msg="Plaga de llagostes!")]),
    dict(name="4. El Desert", diff=4, rec=3, par=240, base_hp=3187, mult=0.86, amult=1.01, cap=11, boss=False,
         bg="bg_desert", base="base_nest", base_off=24, amb="dust", clouds=True,
         spawns=[("locust", 2, 6, 99), ("wasp", 8, 12, 99), ("scorpion", 25, 18, 99), ("mantis", 40, 22, 99)],
         events=[dict(t=60, units=[("wasp", 4)], msg="Atac de vespes!")]),
    dict(name="5. La Platja", diff=5, rec=4, par=200, base_hp=5175, mult=1.04, amult=1.02, cap=11, boss=False,
         bg="bg_beach", base="base_sandcastle", base_off=10, amb="pollen", clouds=True,
         spawns=[("crab", 4, 9, 99), ("mosquito", 6, 8, 99), ("dragonfly", 20, 12, 99)],
         events=[dict(t=50, units=[("mosquito", 7)], msg="Eixam de mosquits!"),
                 dict(t=100, units=[("crab_king", 1)], msg="ALERTA: Cranc Rei!")]),
    dict(name="6. La Selva", diff=6, rec=5, par=420, base_hp=11790, mult=2.09, amult=1.43, cap=12, boss=False,
         bg="bg_jungle", base="base_tiki", base_off=6, amb="fireflies", clouds=False,
         spawns=[("frog", 5, 10, 99), ("mosquito", 4, 8, 99), ("mantis", 22, 18, 99)],
         events=[dict(t=70, units=[("mosquito", 8)], msg="Eixam de mosquits!"),
                 dict(t=110, units=[("toad_king", 1)], msg="ALERTA: Gripau Rei!")]),
    dict(name="7. El Pantà", diff=7, rec=6, par=380, base_hp=12198, mult=2.01, amult=1.46, cap=12, boss=False,
         bg="bg_swamp", base="base_swamp", base_off=20, amb="fireflies", clouds=False,
         spawns=[("frog", 6, 11, 99), ("dragonfly", 10, 9, 99), ("mosquito", 4, 8, 99), ("centipede", 30, 24, 99)],
         events=[dict(t=60, units=[("dragonfly", 6)], msg="Eixam de libèl·lules!"),
                 dict(t=110, units=[("frog", 4)], msg="Les granotes salten!")]),
    dict(name="8. Les Mines Abandonades", diff=8, rec=7, par=360, base_hp=12162, mult=1.79, amult=1.50, cap=12, boss=False,
         cat_hp=3500, bg="bg_mine", base="base_mine", base_off=6, amb="dust", clouds=False,
         hazard=dict(kind="rock", every=12, count=1, dmg=160),
         spawns=[("earthworm", 6, 14, 99), ("termite", 3, 5, 99), ("bat", 10, 9, 99)],
         events=[dict(t=80, units=[("rhino", 1)], msg="ALERTA: Rinoceront!")]),
    dict(name="9. La Cova de Cristalls", diff=9, rec=8, par=300, base_hp=10996, mult=1.52, amult=1.20, cap=12, boss=False,
         cat_hp=3500, bg="bg_cave", base="base_crystal", base_off=14, amb="spores", clouds=False,
         hazard=dict(kind="rock", every=12, count=1, dmg=170),
         spawns=[("bat", 4, 8, 99), ("widow", 8, 12, 99), ("centipede", 20, 18, 99)],
         events=[dict(t=70, units=[("scorpion_king", 1)], msg="ALERTA: Escorpí Rei!"),
                 dict(t=130, units=[("bat", 6)], msg="Surten els ratpenats!")]),
    dict(name="10. La Muntanya Nevada", diff=10, rec=9, par=340, base_hp=14688, mult=1.73, amult=1.29, cap=12, boss=False,
         cat_hp=3500, bg="bg_snow", base="base_igloo", base_off=10, amb="snow", clouds=False,
         hazard=dict(kind="ice", every=10, count=1, dmg=160),
         spawns=[("moth", 5, 10, 99), ("frostbeetle", 12, 15, 99), ("bat", 20, 12, 99), ("stag", 35, 26, 99)],
         events=[dict(t=80, units=[("stag", 2)], msg="Cérvols volants!")]),
    dict(name="11. El Volcà", diff=11, rec=10, par=340, base_hp=14520, mult=1.75, amult=1.30, cap=13, boss=False,
         cat_hp=3500, bg="bg_volcano", base="base_volcano", base_off=10, amb="embers", clouds=False,
         hazard=dict(kind="lava", every=9, count=2, dmg=190),
         spawns=[("fireant", 3, 5, 99), ("scorpion", 15, 16, 99), ("stag", 30, 28, 99), ("hornet", 40, 34, 99)],
         events=[dict(t=60, units=[("fireant", 8)], msg="Horda de formigues de foc!"),
                 dict(t=120, units=[("hornet", 2)], msg="Vespes asiàtiques!")]),
    dict(name="12. El Cementiri", diff=12, rec=11, par=380, base_hp=37080, mult=3.54, amult=1.87, cap=13, boss=False,
         cat_hp=4500, bg="bg_graveyard", base="base_crypt", base_off=8, amb="fireflies", clouds=False,
         hazard=dict(kind="rock", every=11, count=1, dmg=190),
         spawns=[("firefly", 4, 8, 99), ("widow", 8, 12, 99), ("bat", 14, 10, 99), ("moth", 24, 14, 99)],
         events=[dict(t=60, units=[("firefly", 8)], msg="Eixam de lluernes!"),
                 dict(t=120, units=[("widow", 4)], msg="Surten les vídues!")]),
    dict(name="13. La Tempesta", diff=13, rec=12, par=420, base_hp=48435, mult=4.26, amult=2.00, cap=13, boss=False,
         cat_hp=4500, bg="bg_storm", base="base_tower", base_off=6, amb="rain", clouds=False,
         hazard=dict(kind="lightning", every=8, count=2, dmg=200),
         spawns=[("dragonfly", 4, 7, 99), ("wasp", 8, 10, 99), ("moth", 20, 14, 99)],
         events=[dict(t=55, units=[("swallow", 1)], msg="ALERTA: Oreneta!"),
                 dict(t=110, units=[("swallow", 2)], msg="Dues orenetes!")]),
    dict(name="14. Les Ruïnes Antigues", diff=14, rec=13, par=480, base_hp=26569, mult=2.98, amult=1.79, cap=13, boss=False,
         cat_hp=4500, bg="bg_ruins", base="base_ruins", base_off=8, amb="dust", clouds=False,
         hazard=dict(kind="rock", every=10, count=2, dmg=190),
         spawns=[("widow", 4, 8, 99), ("mantis", 14, 16, 99), ("termite", 3, 5, 99)],
         events=[dict(t=60, units=[("tarantula", 1)], msg="ALERTA: Taràntula gegant!"),
                 dict(t=140, units=[("tarantula", 2)], msg="Dues taràntules!")]),
    dict(name="15. La Glacera Boreal", diff=15, rec=14, par=380, base_hp=40738, mult=2.88, amult=1.72, cap=13, boss=False,
         cat_hp=4500, bg="bg_glacier", base="base_icespire", base_off=6, amb="snow", clouds=False,
         hazard=dict(kind="ice", every=9, count=2, dmg=190),
         spawns=[("frostbeetle", 5, 12, 99), ("moth", 10, 10, 99), ("stag", 30, 24, 99)],
         events=[dict(t=60, units=[("swallow", 1)], msg="ALERTA: Oreneta!"),
                 dict(t=120, units=[("swallow", 2)], msg="Dues orenetes!")]),
    dict(name="16. La Planura de Cendres", diff=16, rec=14, par=440, base_hp=24854, mult=2.52, amult=1.69, cap=13, boss=False,
         cat_hp=5000, bg="bg_ash", base="base_obelisk", base_off=6, amb="embers", clouds=False,
         hazard=dict(kind="lava", every=8, count=2, dmg=210),
         spawns=[("fireant", 3, 4, 99), ("scorpion", 14, 14, 99), ("hornet", 30, 26, 99)],
         events=[dict(t=70, units=[("scorpion_king", 1)], msg="ALERTA: Escorpí Rei!"),
                 dict(t=140, units=[("scorpion_king", 1), ("fireant", 8)], msg="El Rei i la seva horda!")]),
    dict(name="17. El Bosc Maleït", diff=17, rec=15, par=460, base_hp=22719, mult=2.34, amult=1.73, cap=13, boss=False,
         cat_hp=5000, bg="bg_forest", base="base_cursed", base_off=8, amb="spores", clouds=False,
         hazard=dict(kind="lightning", every=9, count=2, dmg=220),
         spawns=[("bat", 4, 8, 99), ("widow", 8, 12, 99), ("hornet", 30, 28, 99)],
         events=[dict(t=70, units=[("mantis_king", 1)], msg="ALERTA: Mantis Rei!"),
                 dict(t=140, units=[("mantis_king", 1), ("hornet", 2)], msg="El Rei no ve sol!")]),
    dict(name="18. La Platja a la Nit", diff=18, rec=15, par=440, base_hp=44608, mult=4.58, amult=2.33, cap=13, boss=False,
         cat_hp=5000, bg="bg_beach", base="base_sandcastle", base_off=10, amb="sparkle", clouds=False, night=True,
         spawns=[("crab", 4, 8, 99), ("mosquito", 6, 7, 99), ("dragonfly", 14, 10, 99)],
         events=[dict(t=75, units=[("crab_king", 1)], msg="ALERTA: Cranc Rei!")]),
    dict(name="19. El Camp en Flames", diff=19, rec=15, par=450, base_hp=56394, mult=5.78, amult=2.61, cap=13, boss=False,
         cat_hp=5000, bg="bg_farm", base="base_scarecrow", base_off=6, amb="embers", clouds=False,
         hazard=dict(kind="lava", every=8, count=2, dmg=215),
         spawns=[("fireant", 3, 4, 99), ("locust", 8, 7, 99), ("cricket", 12, 7, 99)],
         events=[dict(t=80, units=[("rhino", 1)], msg="ALERTA: Rinoceront!")]),
    dict(name="20. La Selva Tempestuosa", diff=20, rec=15, par=460, base_hp=36660, mult=4.69, amult=2.46, cap=13, boss=False,
         cat_hp=5000, bg="bg_jungle", base="base_tiki", base_off=6, amb="fireflies", clouds=False,
         hazard=dict(kind="lightning", every=8, count=2, dmg=225),
         spawns=[("frog", 5, 9, 99), ("mantis", 14, 14, 99), ("firefly", 10, 9, 99)],
         events=[dict(t=80, units=[("toad_king", 1)], msg="ALERTA: Gripau Rei!")]),
    dict(name="21. El Pantà Embruixat", diff=21, rec=15, par=470, base_hp=44942, mult=6.12, amult=2.81, cap=13, boss=False,
         cat_hp=5500, bg="bg_swamp", base="base_swamp", base_off=20, amb="fireflies", clouds=False, night=True,
         spawns=[("widow", 5, 9, 99), ("frog", 8, 10, 99), ("centipede", 25, 20, 99)],
         events=[dict(t=90, units=[("tarantula", 1)], msg="ALERTA: Taràntula gegant!")]),
    dict(name="22. Les Mines Profundes", diff=22, rec=15, par=480, base_hp=56442, mult=5.75, amult=2.82, cap=13, boss=False,
         cat_hp=5500, bg="bg_mine", base="base_mine", base_off=6, amb="dust", clouds=False,
         hazard=dict(kind="rock", every=9, count=2, dmg=215),
         spawns=[("bat", 4, 8, 99), ("scorpion", 12, 13, 99), ("termite", 3, 5, 99)],
         events=[dict(t=80, units=[("scorpion_king", 1)], msg="ALERTA: Escorpí Rei!"),
                 dict(t=150, units=[("scorpion_king", 1), ("termite", 8)], msg="El Rei i el seu eixam!")]),
    dict(name="23. El Cim Gelat", diff=23, rec=15, par=490, base_hp=36720, mult=3.68, amult=2.30, cap=13, boss=False,
         cat_hp=6000, bg="bg_glacier", base="base_icespire", base_off=6, amb="snow", clouds=False,
         hazard=dict(kind="ice", every=8, count=2, dmg=215),
         spawns=[("frostbeetle", 5, 10, 99), ("moth", 10, 9, 99), ("stag", 28, 22, 99)],
         events=[dict(t=70, units=[("swallow", 1)], msg="ALERTA: Oreneta!"), dict(t=130, units=[("swallow", 2)], msg="Dues orenetes!")]),
    dict(name="24. EL NIU DE LA VESPA REINA", diff=24, rec=15, par=420, base_hp=78000, mult=7.1, amult=2.85, cap=9,
         boss=True, cat_hp=6000, bg="bg_lair", base="base_queen_0", base_off=0, amb="dust", clouds=False,
         spawns=[("wasp", 8, 17, 99), ("stag", 22, 32, 99), ("hornet", 45, 37, 99), ("hornet_guard", 85, 66, 99)],
         events=[]),
    dict(name="25. La Colònia Obscura", diff=25, rec=15, par=500, base_hp=68000, mult=7.0, amult=3.20, cap=11, boss=False,
         cat_hp=6500, bg="bg_cave", base="base_crystal", base_off=14, amb="spores", clouds=False,
         hazard=dict(kind="rock", every=9, count=2, dmg=230),
         spawns=[("ghost_wasp", 4, 7, 99), ("bat", 6, 9, 99), ("widow", 12, 12, 99)],
         events=[dict(t=70, units=[("royal_spawn", 1)], msg="ALERTA: Cria Reial!")]),
    dict(name="26. El Cementiri Espectral", diff=26, rec=15, par=500, base_hp=69000, mult=7.2, amult=3.30, cap=11, boss=False,
         cat_hp=6500, bg="bg_graveyard", base="base_crypt", base_off=8, amb="fireflies", clouds=False, night=True,
         hazard=dict(kind="lightning", every=8, count=2, dmg=235),
         spawns=[("ghost_wasp", 4, 6, 99), ("firefly", 8, 9, 99), ("moth", 14, 11, 99)],
         events=[dict(t=80, units=[("royal_spawn", 1)], msg="ALERTA: Cria Reial!"),
                 dict(t=150, units=[("royal_spawn", 2)], msg="Dues cries reials!")]),
    dict(name="27. La Selva Reial", diff=27, rec=15, par=520, base_hp=76000, mult=7.8, amult=3.45, cap=12, boss=False,
         cat_hp=7000, bg="bg_jungle", base="base_tiki", base_off=6, amb="fireflies", clouds=False,
         hazard=dict(kind="lightning", every=8, count=2, dmg=240),
         spawns=[("frog", 5, 9, 99), ("mantis", 12, 13, 99), ("ghost_wasp", 8, 8, 99)],
         events=[dict(t=90, units=[("royal_spawn", 2)], msg="Dues cries reials!")]),
    dict(name="28. Les Cavernes Fosques", diff=28, rec=15, par=520, base_hp=78000, mult=8.0, amult=3.55, cap=12, boss=False,
         cat_hp=7000, bg="bg_mine", base="base_mine", base_off=6, amb="dust", clouds=False,
         hazard=dict(kind="rock", every=8, count=2, dmg=240),
         spawns=[("centipede", 6, 14, 99), ("scorpion", 10, 12, 99), ("ghost_wasp", 5, 7, 99)],
         events=[dict(t=70, units=[("royal_spawn", 1)], msg="ALERTA: Cria Reial!"),
                 dict(t=150, units=[("royal_spawn", 2)], msg="Dues cries reials!")]),
    dict(name="29. El Volcà de la Cria", diff=29, rec=15, par=540, base_hp=65000, mult=7.4, amult=3.65, cap=12, boss=False,
         cat_hp=7500, bg="bg_volcano", base="base_volcano", base_off=10, amb="embers", clouds=False,
         hazard=dict(kind="lava", every=7, count=2, dmg=245),
         spawns=[("fireant", 3, 4, 99), ("hornet", 25, 24, 99), ("ghost_wasp", 6, 7, 99)],
         events=[dict(t=80, units=[("royal_spawn", 1)], msg="ALERTA: Cria Reial!"),
                 dict(t=160, units=[("royal_spawn", 2)], msg="Dues cries reials!")]),
    dict(name="30. EL TRON DE LA CRIA REIAL", diff=30, rec=15, par=560, base_hp=51115, mult=5.88, amult=4.00, cap=14, boss=False, finale=True,
         cat_hp=8000, bg="bg_ash", base="base_obelisk", base_off=6, amb="embers", clouds=False, night=True,
         hazard=dict(kind="lava", every=7, count=3, dmg=250),
         spawns=[("ghost_wasp", 4, 6, 99), ("hornet_guard", 20, 26, 99)],
         events=[dict(t=60, units=[("royal_spawn", 1)], msg="Les cries reials arriben!"),
                 dict(t=120, units=[("royal_spawn", 2)], msg="Dues cries reials!"),
                 dict(t=170, units=[("royal_larva", 1)], msg="LA LARVA REINA!")]),
]
STAGE_REWARD = [(390, 3),
                (585, 3),
                (780, 4),
                (1040, 5),
                (1300, 6),
                (1690, 7),
                (2080, 8),
                (2600, 9),
                (3250, 10),
                (3900, 12),
                (4810, 14),
                (5850, 16),
                (7020, 18),
                (8320, 20),
                (9880, 24),
                (11700, 28),
                (14300, 32),
                (15500, 36),
                (17000, 40),
                (18500, 44),
                (20000, 48),
                (21500, 52),
                (23000, 56),
                (30000, 80),
                (32000, 90),
                (34000, 95),
                (36000, 100),
                (38000, 105),
                (40000, 110),
                (50000, 150)]
STAGES.extend(empire.make_campaign())
STAGE_REWARD.extend(empire.REWARDS)
# Progression audit: early income improves without inflating the late-game rewards.
STAGE_REWARD[:]=[(round(m*(1.20 if i<12 else 1.10 if i<24 else 1.0)),p) for i,(m,p) in enumerate(STAGE_REWARD)]
for i,stage in enumerate(STAGES[:23]):
    stage["mult"]*=.96;stage["amult"]*=.96
    if i+1 in (15,18,21):
        stage["mult"]*=.86;stage["amult"]*=.91;stage["base_hp"]=round(stage["base_hp"]*.90)
# música per tipus de fons
MUSIC_BY_BG = {"bg_meadow": "calm", "bg_farm": "calm", "bg_beach": "calm", "bg_jungle": "calm", "bg_desert": "calm",
               "bg_snow": "calm", "bg_forest": "tense", "bg_swamp": "tense", "bg_mine": "tense", "bg_cave": "tense",
               "bg_graveyard": "tense", "bg_glacier": "tense", "bg_ruins": "tense", "bg_volcano": "epic",
               "bg_storm": "epic", "bg_ash": "epic", "bg_lair": "boss"}

# missions: kind "stage" (nivells superats) o "stat" (comptadors)
MISSIONS = [
    dict(id="clear1", text="Supera el nivell 1", kind="stage", val=1, bee="carpenter", pollen=3),
    dict(id="clear2", text="Supera el nivell 2", kind="stage", val=2, bee="guard", pollen=4),
    dict(id="clear3", text="Supera el nivell 3", kind="stage", val=3, bee="sweat", pollen=5),
    dict(id="clear4", text="Supera el nivell 4", kind="stage", val=4, pollen=6),
    dict(id="clear5", text="Supera el nivell 5", kind="stage", val=5, bee="mason", pollen=7),
    dict(id="clear6", text="Supera el nivell 6", kind="stage", val=6, pollen=8),
    dict(id="clear7", text="Supera el nivell 7", kind="stage", val=7, bee="orchid", pollen=9),
    dict(id="clear8", text="Supera el nivell 8", kind="stage", val=8, pollen=10),
    dict(id="clear9", text="Supera el nivell 9", kind="stage", val=9, bee="nurse", pollen=11),
    dict(id="clear10", text="Supera el nivell 10", kind="stage", val=10, bee="arctic", pollen=12),
    dict(id="clear11", text="Supera el nivell 11", kind="stage", val=11, bee="cuckoo", pollen=13),
    dict(id="clear12", text="Supera el nivell 12", kind="stage", val=12, pollen=14, skin="stone"),
    dict(id="clear13", text="Supera el nivell 13", kind="stage", val=13, bee="bluebanded", pollen=15),
    dict(id="clear14", text="Supera el nivell 14", kind="stage", val=14, bee="miner", pollen=16),
    dict(id="clear15", text="Supera el nivell 15", kind="stage", val=15, bee="woolcarder", pollen=17),
    dict(id="clear16", text="Supera el nivell 16", kind="stage", val=16, pollen=18),
    dict(id="clear17", text="Supera el nivell 17", kind="stage", val=17, pollen=19),
    dict(id="clear18", text="Supera el nivell 18", kind="stage", val=18, pollen=20),
    dict(id="clear19", text="Supera el nivell 19", kind="stage", val=19, pollen=22),
    dict(id="clear20", text="Supera el nivell 20", kind="stage", val=20, pollen=24, bee="himalayan"),
    dict(id="clear21", text="Supera el nivell 21", kind="stage", val=21, pollen=26),
    dict(id="clear22", text="Supera el nivell 22", kind="stage", val=22, pollen=28),
    dict(id="clear23", text="Supera el nivell 23", kind="stage", val=23, pollen=30),
    dict(id="clear24", text="Derrota la Vespa Reina", kind="stage", val=24, bee="queen", pollen=40),
    dict(id="clear25", text="Supera el nivell 25", kind="stage", val=25, pollen=45),
    dict(id="clear26", text="Supera el nivell 26", kind="stage", val=26, pollen=50),
    dict(id="clear27", text="Supera el nivell 27", kind="stage", val=27, pollen=55, bee="light"),
    dict(id="clear28", text="Supera el nivell 28", kind="stage", val=28, pollen=60),
    dict(id="clear29", text="Supera el nivell 29", kind="stage", val=29, pollen=65),
    dict(id="clear30", text="Derrota el Tron de la Cria Reial", kind="stage", val=30, pollen=90, skin="crypt"),
    dict(id="kills50", text="Derrota 50 enemics", kind="stat", stat="kills", val=50, mel=300),
    dict(id="kills300", text="Derrota 300 enemics", kind="stat", stat="kills", val=300, pollen=5),
    dict(id="kills1000", text="Derrota 1000 enemics", kind="stat", stat="kills", val=1000, mel=1500),
    dict(id="kills2500", text="Derrota 2500 enemics", kind="stat", stat="kills", val=2500, bee="killer"),
    dict(id="spawn100", text="Genera 100 abelles", kind="stat", stat="spawned", val=100, mel=400),
    dict(id="spawn500", text="Genera 500 abelles", kind="stat", stat="spawned", val=500, pollen=6),
    dict(id="spawn1500", text="Genera 1500 abelles", kind="stat", stat="spawned", val=1500, bee="giant"),
    dict(id="cannon10", text="Dispara la trompa 10 cops", kind="stat", stat="cannons", val=10, pollen=3),
    dict(id="cannon50", text="Dispara la trompa 50 cops", kind="stat", stat="cannons", val=50, pollen=8),
    dict(id="upg5", text="Millora abelles 5 cops", kind="stat", stat="upgrades", val=5, mel=300),
    dict(id="upg25", text="Millora abelles 25 cops", kind="stat", stat="upgrades", val=25, pollen=5),
    dict(id="upg100", text="Millora abelles 100 cops", kind="stat", stat="upgrades", val=100, pollen=12),
    dict(id="caps5", text="Obre 5 boles d'ambre", kind="stat", stat="capsules", val=5, pollen=5),
    dict(id="caps20", text="Obre 20 boles d'ambre", kind="stat", stat="capsules", val=20, pollen=10),
]
MISSIONS += [
    dict(id="seen10", text="Descobreix 10 enemics", kind="calc", calc="seen", val=10, pollen=4),
    dict(id="seen20", text="Descobreix 20 enemics", kind="calc", calc="seen", val=20, pollen=8),
    dict(id="seen32", text="Completa el bestiari", kind="calc", calc="seen", val=36, pollen=15),
    dict(id="own6", text="Tingues 6 abelles", kind="calc", calc="owned", val=6, mel=800),
    dict(id="own12", text="Tingues 12 abelles", kind="calc", calc="owned", val=12, pollen=8),
    dict(id="own20", text="Completa la col·lecció d'abelles", kind="calc", calc="owned", val=20, pollen=20),
    dict(id="evo1", text="Evoluciona una abella", kind="calc", calc="evo", val=1, pollen=6),
    dict(id="evo3", text="Evoluciona 3 abelles", kind="calc", calc="evo", val=3, pollen=12),
    dict(id="surv180", text="Aguanta 3 minuts en supervivència", kind="calc", calc="surv", val=180, pollen=6),
    dict(id="surv420", text="Aguanta 7 minuts en supervivència", kind="calc", calc="surv", val=420, pollen=14),
    dict(id="tame1", text="Domestica un enemic", kind="calc", calc="tamed", val=1, pollen=15),
    dict(id="tame3", text="Domestica 3 enemics", kind="calc", calc="tamed", val=3, pollen=30),
    dict(id="tame6", text="Domestica 6 enemics", kind="calc", calc="tamed", val=6, pollen=60),
    dict(id="mut1", text="Muta una abella", kind="calc", calc="mut", val=1, pollen=10),
    dict(id="mut3", text="Muta 3 abelles", kind="calc", calc="mut", val=3, pollen=20),
    dict(id="royal10", text="Derrota 10 Cries Reials", kind="stat", stat="royal_kills", val=10, pollen=20),
    dict(id="royal50", text="Derrota 50 Cries Reials", kind="stat", stat="royal_kills", val=50, pollen=45),
    dict(id="resc1", text="Rescata una abella", kind="stat", stat="rescued", val=1, pollen=8),
    dict(id="resc5", text="Rescata 5 abelles", kind="stat", stat="rescued", val=5, pollen=25),
    dict(id="surv900", text="Aguanta 15 minuts en supervivència", kind="calc", calc="surv", val=900, pollen=20, skin="crystal"),
    dict(id="surv1200", text="Aguanta 20 minuts en supervivència", kind="calc", calc="surv", val=1200, pollen=40),
    dict(id="stars18", text="Aconsegueix 18 estrelles", kind="calc", calc="stars", val=18, pollen=6),
    dict(id="stars40", text="Aconsegueix 40 estrelles", kind="calc", calc="stars", val=40, pollen=12),
    dict(id="stars90", text="Totes les estrelles!", kind="calc", calc="stars", val=90, pollen=40),
]
WEEKLY_POOL = [
    dict(id="w_wins", stat="wins", val=8, text="Guanya 8 nivells", pollen=10),
    dict(id="w_kills", stat="kills", val=500, text="Derrota 500 enemics", pollen=8),
    dict(id="w_spawn", stat="spawned", val=250, text="Genera 250 abelles", mel=1200),
    dict(id="w_caps", stat="capsules", val=6, text="Obre 6 boles d'ambre", pollen=8),
    dict(id="w_upg", stat="upgrades", val=12, text="Millora abelles 12 cops", pollen=8),
    dict(id="w_cannon", stat="cannons", val=25, text="Dispara la trompa 25 cops", mel=1000),
]
WEEKLY_BY_ID = {m["id"]: m for m in WEEKLY_POOL}
EVENTS = [dict(id="mel", name="Setmana de la mel", desc="+25% de mel en acabar un nivell"),
          dict(id="pollen", name="Setmana del pol·len", desc="+1 pol·len en guanyar un nivell"),
          dict(id="swarm", name="Setmana de l'eixam", desc="Abelles amb -10% de recàrrega")]
SKINS = [("classic", "Rusc clàssic", "Per defecte", "+5% de vida del rusc"),
         ("stone", "Torre de pedra", "Missió: supera el nivell 12", "+15% de vida del rusc"),
         ("crystal", "Agulla de cristall", "Missió: aguanta 15 min a Supervivència", "-10% de recàrrega de la trompa"),
         ("castle", "Castell de cera", "Esdeveniment: Hora feliç", "+10% de diners per enemic"),
         ("tree", "Arbre vell", "Esdeveniment: Cap de setmana d'ambre", "El rusc es cura sol (+0,04%/s)"),
         ("mill", "Molí de mel", "Esdeveniment: Abelles potenciades", "+8% d'ingressos"),
         ("palace", "Palau reial", "Esdeveniment: setmanal", "-6% de recàrrega de les abelles"),
         ("crypt", "Cripta fosca", "Missió: derrota el Tron de la Cria Reial", "+6% d'atac de les abelles"),
         ("eternal", "Bastió de l'Eternitat", "Aguanta 20 min a Supervivència", "+20% vida del rusc i +10% atac")]
SKIN_NAME = {k: n for k, n, _h, _a in SKINS}
OLD_SKINS = {"ruby": "stone", "ice": "crystal", "gold": "castle", "forest": "tree", "night": "mill", "royal": "palace", "shadow": "crypt"}
EVENT_GOALS = {"spot": ("Guanya 3 nivells amb una abella potenciada a l'equip", 3, "mill"),
               "happy": ("Guanya un nivell durant l'hora feliç", 1, "castle"),
               "weekend": ("Obre 3 boles d'ambre durant el cap de setmana", 3, "tree"),
               "week": ("Guanya 5 nivells aquesta setmana", 5, "palace")}
EVO_MEL, EVO_POLLEN, EVO_MULT = 3000, 15, 1.35
MUTATIONS = {"fer": dict(name="Ferotge", desc="+25% d'atac", atk=1.25),
             "cui": dict(name="Cuirassa", desc="+30% de vida", hp=1.3),
             "vel": dict(name="Veloç", desc="+20% de velocitat i -10% de recàrrega", speed=1.2, cd=0.9)}
MUT_MEL, MUT_POLLEN = 2500, 15
LOYALTY_MAX, FEED_ESS = 5, 10
FRAG_COST = {"common": 10, "rare": 25, "legend": 60}
FRAG_GAIN = {"common": 1, "rare": 2, "legend": 4}


def news_events(now=None):
    """Esdeveniments per temps limitat: abelles potenciades, hora feliç, cap de setmana i esdeveniment setmanal."""
    now = now or datetime.datetime.now()
    out = []
    period = now.date().toordinal() // 3
    rnd = random.Random("spot%d" % period)
    end = datetime.datetime.combine(datetime.date.fromordinal((period + 1) * 3), datetime.time(0))
    out.append(dict(id="spot", title="Abelles potenciades", desc="Aquestes 3 abelles tenen +25% de vida i atac",
                    bees=[b["key"] for b in rnd.sample(BEE_UNITS, 3)], active=True, secs=(end - now).total_seconds()))
    st = datetime.datetime.combine(now.date(), datetime.time(18))
    en = datetime.datetime.combine(now.date(), datetime.time(22))
    if st <= now < en:
        out.append(dict(id="happy", title="Hora feliç", desc="+40% de mel en acabar un nivell (de 18 a 22 h)", active=True,
                        secs=(en - now).total_seconds()))
    else:
        nxt = st if now < st else st + datetime.timedelta(days=1)
        out.append(dict(id="happy", title="Hora feliç", desc="+40% de mel en acabar un nivell (de 18 a 22 h)", active=False,
                        secs=(nxt - now).total_seconds()))
    mon = datetime.datetime.combine(now.date() + datetime.timedelta(days=7 - now.weekday()), datetime.time(0))
    if now.weekday() >= 5:
        out.append(dict(id="weekend", title="Cap de setmana d'ambre", desc="Les abelles duplicades donen el doble de fragments",
                        active=True, secs=(mon - now).total_seconds()))
    else:
        sat = datetime.datetime.combine(now.date() + datetime.timedelta(days=5 - now.weekday()), datetime.time(0))
        out.append(dict(id="weekend", title="Cap de setmana d'ambre", desc="Les abelles duplicades donen el doble de fragments",
                        active=False, secs=(sat - now).total_seconds()))
    ev = current_event()
    out.append(dict(id="week", title=ev["name"], desc=ev["desc"], active=True, secs=(mon - now).total_seconds()))
    return out


def fmt_secs(s_):
    s_ = int(max(0, s_))
    if s_ >= 86400:
        return "%dd %dh" % (s_ // 86400, (s_ % 86400) // 3600)
    if s_ >= 3600:
        return "%dh %02dm" % (s_ // 3600, (s_ % 3600) // 60)
    return "%dm %02ds" % (s_ // 60, s_ % 60)


def current_event():
    return EVENTS[datetime.date.today().isocalendar()[1] % len(EVENTS)]


MISS_PER_PAGE = 7
CAP_HITS = (0.45, 0.85, 1.2)
CAP_BREAK = 1.45
CAP_REVEAL = 1.7
CAP_NEED = {"common": 3, "rare": 4, "legend": 5}      # clics per trencar la bola segons la raresa

# Preserve historical IDs 0 (normal) and 1 (royal), including their saved guarantees.
CAPSULES = [
    dict(name="Bola d'ambre normal", short="Normal", cost=("mel", 250), top=(226, 152, 40), pity=50, relic_source="amber",
         odds=(("common", 0.80), ("rare", 0.18), ("legend", 0.02))),
    dict(name="Bola d'ambre reial", short="Reial", cost=("pollen", 34), top=(204, 96, 52), pity=12, relic_source="royal",
         odds=(("common", 0.15), ("rare", 0.30), ("legend", 0.55))),
    dict(name="Bola d'ambre polida", short="Polida", cost=("pollen", 7), alternate=("mel", 12500),
         top=(245, 194, 83), pity=20, relic_source="royal",
         odds=(("common", 0.45), ("rare", 0.50), ("legend", 0.05))),
]
AMBER_ORDER = (0, 2, 1)


HIVE_MAX = 10
HIVE_UPG = [
    dict(id="hp", name="Rusc reforçat", desc="+10% de vida del rusc", base=185, per=0.10),
    dict(id="income", name="Cartera ràpida", desc="+6% d'ingressos per segon", base=220, per=0.06),
    dict(id="bounty", name="Botí de guerra", desc="+8% de diners per enemic", base=205, per=0.08),
    dict(id="wallet", name="Cartera gran", desc="+10% de diners màxims", base=255, per=0.10),
    dict(id="cdr", name="Reina diligent", desc="-3% de recàrrega de les abelles", base=305, per=0.03),
    dict(id="cannon_dmg", name="Trompa potent", desc="+12% de dany de la trompa", base=340, per=0.12),
    dict(id="cannon_cd", name="Trompa ràpida", desc="-3% de recàrrega de la trompa", base=355, per=0.04),
    dict(id="reward", name="Mel de victòria", desc="+5% de mel en acabar", base=425, per=0.05),
    dict(id="regen", name="Reparació", desc="El rusc es cura sol (0,02%/s)", base=595, per=0.0015),
    dict(id="swarm", name="Eixam (Q)", desc="Més abelles i -2,5 s de recàrrega", base=290, per=0.0),
    dict(id="heal", name="Cura (E)", desc="+1,5% de cura i -2 s de recàrrega", base=300, per=0.0),
]
HIVE_BY_ID = {u["id"]: u for u in HIVE_UPG}

SHOP_MEL = [(3, 450, 3), (10, 1600, 2), (30, 4900, 1)]      # (pol·len, mel, límit per dia)
SHOP_ITEMS = [
    dict(id="money", name="Diners inicials", desc="Comences amb 300 de diners", cost=6, n=3),
    dict(id="hp", name="Escut del rusc", desc="+30% de vida del rusc", cost=8, n=3),
    dict(id="cannon", name="Trompa carregada", desc="Comences amb la trompa a punt", cost=8, n=3),
]
SHOP_SLOT_COST = 70
BEE_PRICE = {"common": 15, "rare": 36, "legend": 110}

DAILY_POOL = [
    dict(id="d_kills", stat="kills", val=60, text="Derrota 60 enemics", mel=300),
    dict(id="d_wins", stat="wins", val=2, text="Guanya 2 nivells", pollen=3),
    dict(id="d_spawn", stat="spawned", val=40, text="Genera 40 abelles", mel=250),
    dict(id="d_caps", stat="capsules", val=1, text="Obre una bola d'ambre", pollen=2),
    dict(id="d_cannon", stat="cannons", val=5, text="Dispara la trompa 5 cops", mel=250),
    dict(id="d_upg", stat="upgrades", val=2, text="Millora abelles 2 cops", pollen=2),
    dict(id="d_heavy", stat="kills", val=120, text="Derrota 120 enemics", pollen=3),
]
DAILY_POOL_BY_ID = {m["id"]: m for m in DAILY_POOL}

_TH = dict(bg=(54, 44, 30), hexc=(72, 59, 38), bar=(140, 98, 44))
THEMES = {k: dict(_TH) for k in ("base", "stages", "upgrade", "equip", "capsules", "bestiary", "missions", "shop",
                                 "hive", "stats", "options")}
# transicions: (estil, color, text)
TRANS = {"stages": ("hex", (214, 170, 70)), "upgrade": ("wipe_r", (200, 140, 50)), "equip": ("wipe_l", (200, 140, 50)),
         "capsules": ("iris", (200, 130, 40)), "bestiary": ("fade", (120, 84, 38)), "missions": ("hex", (190, 140, 56)),
         "shop": ("wipe_r", (214, 160, 60)), "hive": ("hex", (214, 170, 70)), "stats": ("wipe_l", (190, 140, 56)),
         "options": ("fade", (110, 80, 40)), "base": ("fade", (60, 44, 24)), "title": ("fade", (40, 30, 16)),
         "intro": ("fade", (20, 14, 8)), "skins": ("hex", (214, 170, 70)), "tame": ("hex", (214, 170, 70)), "news": ("fade", (190, 140, 56)), "rescue": ("hex", (170, 110, 200)), "win": ("drip", (214, 170, 60)), "lose": ("drip", (80, 40, 40)), "dialogue": ("fade", (30, 24, 14)), "tutorial": ("hex", (214, 170, 70)), "help": ("fade", (60, 44, 24))}

TIPS = [
    ("Supera nivells per", "desbloquejar abelles", "noves a Missions!"),
    ("Millora les abelles", "amb mel per fer-les", "més fortes."),
    ("Les boles d'ambre poden", "donar abelles rares", "i llegendàries."),
    ("Equipa fins a 5", "abelles abans de", "començar la batalla."),
    ("Si repeteixes una abella", "puja un nivell", "(màxim %d)." % MAX_LV),
    ("Guanya amb poc temps", "o sense trompa per", "aconseguir estrelles!"),
    ("Prem TAB a la batalla", "per canviar la velocitat.", "x4 en supervivència!"),
    ("Compra millores del", "rusc: més vida,", "diners i trompa!"),
    ("Cada dia: regal gratis", "i tres missions", "diàries noves."),
]
STAR_TEXT = {"time": "En menys de {par} s", "hp50": "Amb el rusc a més del 60% de vida", "few": "Generant com a màxim {n} abelles",
             "nocannon": "Sense disparar la trompa", "noabil": "Sense usar l'Eixam ni la Cura", "nowallet": "Sense millorar el moneder",
             "lost": "Perdent com a màxim 15 abelles", "roles": "Amb 3 rols diferents a l'equip",
             "commons": "Sense abelles llegendàries a l'equip"}
STAR_POOL2 = ("time", "hp50", "few")
STAR_POOL3 = ("nocannon", "noabil", "nowallet", "lost", "roles", "commons")
STAR_POOL3_EASY = ("nocannon", "noabil", "nowallet", "lost")


def few_limit(i):
    return 24 + (i // 3) * 2


def stage_star_conds(i):
    """Condicions de la 2a i la 3a estrella: van canviant d'un nivell a l'altre (sempre iguals per a un nivell concret)."""
    c2 = STAR_POOL2[(i + i // 3) % len(STAR_POOL2)]
    pool3 = STAR_POOL3_EASY if i < 4 else STAR_POOL3
    c3 = pool3[(i * 2 + i // 4) % len(pool3)]
    return [c2, c3]


def star_text(i, cond):
    return STAR_TEXT[cond].format(par=STAGES[i]["par"], n=few_limit(i))


PROTA = "Flor"
CONT_COST, CONT_MAX = 30, 2
LEVEL_DIALOGUES = {
    0: ["Hola! Sóc la Flor, la nova guardiana del Gran Rusc.", "Genera abelles amb 1-6 i protegeix el rusc. Jo us guiaré!"],
    2: ["Les llagostes ataquen en grup. Les abelles tanques els aguantaran el cop."],
    4: ["Ens espera un Cranc Rei a la platja... Porta tiradores per tocar els mosquits voladors."],
    7: ["Les mines! Cauen roques: no deixis totes les abelles juntes."],
    9: ["El fred alenteix les abelles. Les de control ens poden ajudar."],
    12: ["Les orenetes piquen en picat. Guarda la trompa de pol·len per a elles!"],
    15: ["Ja som a prop! Evoluciona les teves abelles de nivell 15 al Taller."],
    17: ["Aquests territoris són més perillosos. Les millores del Rusc seran clau."],
    20: ["Això és molt dur... Recorda que l'Eixam (Q) i la Cura (E) ens poden salvar."],
    24: ["La Vespa Reina ha caigut, però el seu ou ha estat traslladat a les cavernes. Hem de trobar-lo abans que eclosioni!"],
    25: ["Les vespes espectrals custodien el camí cap a l’ou. Cada minut que passa és important."],
    26: ["L’ou ha començat a eclosionar!", "Hem arribat massa tard. Les vespes protegeixen la seva nova hereva."],
    27: ["La Cria Reial creix de pressa. No podem deixar que recuperi el poder de la Vespa Reina."],
    28: ["La seva energia no para d’augmentar. Preparem-nos per enfrontar-nos a la seva forma evolucionada."],
    29: ["Aquest és el Tron de la Cria Reial. Porta tot el que tinguis, guardiana!",
         "Noto una energia terrible aquí dins... no entris amb el rusc desprotegit."],
    23: ["Aquest és el niu de la Vespa Reina... Si perdem, pot capturar una de les nostres guardianes.",
         "Si caiem, podem pagar 30 de pol·len per continuar. Tu pots, guardiana!"],
}
INTRO_SCENES = [
    (6.0, "Fa molt de temps, al Prat de Flors, el Gran Rusc vivia en pau. Les abelles collien pol·len i feien la mel més dolça del món.",
     dict(snd="magic")),
    (6.0, "La Reina Melissa, mare de totes les abelles, vetllava pel rusc des del seu tron daurat.", dict()),
    (7.0, "Però un dia un núvol negre va tapar el sol... i un brogit de ales va omplir el cel.", dict(snd="roar")),
    (7.0, "Era la Vespa Reina, cruel i golafre. Va jurar quedar-se tota la mel del món.", dict(snd="boom")),
    (7.0, f"Els seus exèrcits van arrasar boscos, deserts, platges, mines i volcans. Fins a {MAIN_STAGES} territoris van caure!",
     dict(snd="warn")),
    (7.0, "El Gran Rusc va resistir fins a l'última gota de mel... però la Reina Melissa va quedar ferida.", dict(snd="lose")),
    (8.0, "Abans de caure, va confiar la seva llum a una jove abella: tu.", dict(snd="levelup")),
    (7.0, "Amb la llum de la Reina, abelles de totes les castes van tornar a l'alba per defensar la seva llar.", dict(snd="reveal")),
    (8.0, f"El camí té {MAIN_STAGES} territoris. Millora les abelles, reuneix l'eixam i derrota la Vespa Reina al seu niu. Estàs a punt?",
     dict(snd="ability")),
    (4.0, "", dict(snd="win")),
]
WIN_SCENES = [
    (6.0, "La Vespa Reina va deixar anar un últim udol... i el seu niu es va enfonsar entre flaixos de llum.", dict(snd="boom")),
    (6.0, f"El cel es va aclarir. Els {MAIN_STAGES} territoris van ser alliberats i tots els ruscs van tornar a brunzir d'alegria.", dict(snd="win")),
    (7.0, "La Reina Melissa es va recuperar i va coronar la Flor com a Guardiana del Gran Rusc.", dict(snd="levelup")),
    (7.0, "El Prat de Flors va tornar a florir. Però entre les restes del niu, les vespes supervivents van ocultar un ou reial.", dict(snd="reveal")),
    (4.0, "", dict(snd="win")),
]
LOSE_SCENES = [
    (6.0, "La Vespa Reina va riure mentre el Gran Rusc retrocedia en la foscor.", dict(snd="lose")),
    (8.0, "La Vespa Reina va capturar una de les guardianes. Les altres van tornar al rusc amb el seu entrenament intacte.", dict(snd="roar")),
    (8.0, "Però la Flor no es va rendir. Per rescatar-les hauràs de derrotar enemics: cada abella necessita el seu nombre. Mira el botó Rescat del menú.", dict(snd="levelup")),
]
FINALE_SCENES = [
    (9.0, "Cria Reial: No podreu aturar-nos! La veritable Cria Reial naixerà més forta que jo i conquerirà tot l’univers!", dict(snd="roar")),
    (7.0, "Flor: Un altre ou? Aleshores tot això era una distracció...", dict(snd="warn")),
    (6.0, "Melissa: Les exploradores han trobat el rastre de les vespes que van transportar l’ou veritable. Segueix-lo, Flor.", dict(snd="warn")),
    (7.0, "A les profunditats, un ou gairebé idèntic bategava sota una ciutat desconeguda. La guerra encara no havia acabat.", dict(snd="reveal")),
    (4.0, "", dict(snd="warn")),
]
RESCUE_NEED = {"common": 120, "rare": 220, "legend": 400}
INTRO_TOTAL = sum(sc[0] for sc in INTRO_SCENES)
INTRO_MUSIC = ("calm", "calm", "tense", "tense", "tense", "tense", "epic", "epic", "epic", "calm")
TUT_CARDS = [
    ("Genera abelles", ["Les abelles surten del teu rusc i avancen soles", "cap al niu enemic.", "Prem 1-6 o clica un botó per generar-ne.", "Cada abella costa diners i triga a recarregar-se.", "Màxim de 20 abelles alhora (30 en supervivència)."], "clica un botó de la dreta"),
    ("Diners i moneder", ["Els diners pugen sols i en derrotar enemics.", "Prem W per millorar el moneder: més ingressos,", "menys recàrrega de les abelles i més botí."], "millora el moneder"),
    ("La trompa de pol·len", ["Quan estigui carregada, prem ESPAI.", "El rusc bufa un núvol de pol·len que empeny", "els enemics molt enrere i els atordeix.", "No fa mal a la torre enemiga."], "dispara la trompa"),
    ("Habilitats", ["Q: l'Eixam crida abelles gratis. Al Rusc pots", "triar quina abella surt: com més forta, menys.", "E: la Cura sana abelles i rusc.", "Les dues es poden millorar al Rusc."], "prova l'Eixam o la Cura"),
    ("Rols i voladors", ["Tanc, Atacant, Tirador, Control i Suport.", "Amb 3 rols diferents guanyes +8% de vida.", "Els voladors només els fereixen del tot", "les tiradores i les antiaèries."], "respon la pregunta"),
    ("Notícies, esdeveniments i skins", ["Al menú hi ha el botó de Notícies: hi trobaràs", "esdeveniments per temps limitat (abelles", "potenciades, hora feliç, cap de setmana...).", "Completa'ls per aconseguir skins del rusc."], "obre les notícies"),
    ("Rescat i El Cau", ["Si perds contra la Vespa Reina, una abella", "pot quedar captiva. Al Rescat n’has de", "derrotar enemics per alliberar-la.", "El Cau (després de la Reina) domestica enemics."], "tria l'abella a rescatar"),
    ("Mutacions", ["Les abelles evolucionades poden mutar:", "Ferotge, Cuirassa o Veloç. Es pot canviar", "pagant mel i pol·len cada vegada."], "escull una mutació"),
    ("Pluja, tempestes i boira", ["A l'exterior pot canviar el temps durant la", "batalla: la pluja alenteix un bàndol, la", "tempesta porta llamps i la boira redueix", "l'abast. A les coves i al niu de la Reina no."], "fes ploure"),
    ("I després?", ["Guanya nivells per aconseguir abelles i pol·len.", "Millora, evoluciona i muta les abelles; compra", "al Rusc i a la Botiga; obre boles d'ambre; fes missions", "i derrota la Vespa Reina. Bona sort, guardiana!"], ""),
]
KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7]


DAY_LEN = 480.0


def night_amount(t):
    """0 = de dia, 1 = de nit. Si la batalla dura molt es fa de nit i, més tard, torna a ser de dia."""
    p = t % DAY_LEN
    if p < 120:
        return 0.0
    if p < 180:
        return (p - 120) / 60.0
    if p < 300:
        return 1.0
    if p < 360:
        return 1.0 - (p - 300) / 60.0
    return 0.0


def stage_enemy_ids(s):
    """Enemics d'un nivell, en ordre d'aparició (spawns + events)."""
    ids = [e[0] for e in sorted(s["spawns"], key=lambda e: e[1])]
    for ev in s["events"]:
        for u in ev["units"]:
            if u[0] not in ids:
                ids.append(u[0])
    for k in s.get("defense_pool",[]):
        if k not in ids:ids.append(k)
    if s.get("empire_boss") and s["empire_boss"] not in ids:ids.append(s["empire_boss"])
    if s.get("empire_level")==40 and "royal_butterfly" not in ids:ids.append("royal_butterfly")
    return ids


def bestiary_order():
    """Tots els enemics en ordre de primera aparició pels nivells."""
    order = []
    for s in STAGES:
        for k in stage_enemy_ids(s):
            if k not in order:
                order.append(k)
    for _k in ("royal_spawn", "royal_larva", "royal_butterfly", *guardians.IDS):
        if _k not in order:
            order.append(_k)
    return order


# ------------------------------------------------------------ DESAT (atòmic, amb còpia de seguretat)
def save_path():
    return os.path.join(data_dir(), "savegame.json")


def default_opts():
    return dict(fullscreen=False, sfx=True, music=True, volume=0.6, sfx_volume=0.6, music_volume=0.6, flashes=True, bigfont=False, language=None)


def default_save():
    return dict(ver=SAVE_VERSION, mel=200, pollen=10, owned={"honey": 1, "leafcutter": 1, "bumble": 1},
                deck=["honey", "leafcutter", "bumble"], progress=0, cannon=1, claimed=[],
                stats=dict(kills=0, spawned=0, cannons=0, capsules=0, upgrades=0, time=0.0, wins=0, losses=0,
                           dmg=0, by_bee={}),
                stars={}, seen=[], pity={"0": 0, "1": 0, "2": 0}, daily="", streak=0, tutorial_done=False,
                hive={}, hive_xp={}, relics=[], relic_equip=[], relic_bosses=[], relic_levels={}, relic_dust=0, items={"money": 0, "hp": 0, "cannon": 0}, armed={"money": False, "hp": False, "cannon": False},
                slot6=False, skin="classic", skins=["classic"], ev_prog={}, ev_claimed=[], swarm_key=None, ess={}, tamed={}, tame_job=None, wild=None, mut={}, rescue_target=None, captured={}, dlg_seen=[], intro_done=False, tut_done=False, surv_best=0.0, surv_kills=0, surv_guardians_best=0, evo={}, branches={}, frag=0, presets=[[], [], []],
                wk={"week": "", "ids": [], "claimed": [], "prog": {}},
                shop={"slot": "", "day": "", "bee_bought": False, "lvl_bought": False, "mel": {}},
                dm={"date": "", "ids": [], "claimed": [], "prog": {}}, opts=default_opts(), empire=empire.defaults(), **expansion.defaults())


def _read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _ls():
    try:
        import platform
        return platform.window.localStorage
    except Exception:
        return None


def load_save():
    d = default_save()
    raw = None
    if WEB and _ls() is not None:
        try:
            raw = json.loads(str(_ls().getItem("battlebees_save")))
        except Exception:
            raw = None
    legacy = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savegame_bees_v5.json")
    for p in (() if isinstance(raw, dict) else (save_path(), save_path() + ".bak", legacy)):
        try:
            raw = _read_json(p)
            break
        except Exception:
            raw = None
    if isinstance(raw, dict):
        for k in d:
            if k in raw:
                d[k] = raw[k]
        st = default_save()["stats"]
        st.update(d.get("stats", {}))
        d["stats"] = st
        op = default_opts()
        old_opts = d.get("opts", {})
        if isinstance(old_opts, dict):
            op.update(old_opts)
            for key in ("sfx_volume", "music_volume"):
                try:
                    op[key] = max(0., min(1., float(old_opts.get(key, op["volume"]))))
                except (TypeError, ValueError):
                    op[key] = .6
        d["opts"] = op
        pt = {"0": 0, "1": 0, "2": 0}
        pt.update(d.get("pity", {}))
        d["pity"] = pt
        base = default_save()
        for k in ("items", "armed", "shop", "dm", "wk"):
            v = dict(base[k])
            if isinstance(d.get(k), dict):
                v.update(d[k])
            d[k] = v
        if not isinstance(d.get("presets"), list) or len(d["presets"]) != 3:
            d["presets"] = [[], [], []]
        if not isinstance(d.get("evo"), dict):
            d["evo"] = {}
        if not isinstance(d.get("skins"), list) or "classic" not in d["skins"]:
            d["skins"] = ["classic"] + [x for x in d.get("skins", []) if x != "classic"] if isinstance(d.get("skins"), list) else ["classic"]
        for _k in ("ev_prog",):
            if not isinstance(d.get(_k), dict):
                d[_k] = {}
        if not isinstance(d.get("ev_claimed"), list):
            d["ev_claimed"] = []
        for _k in ("ess", "tamed"):
            if not isinstance(d.get(_k), dict):
                d[_k] = {}
        if not isinstance(d.get("mut"), dict):
            d["mut"] = {}
        if not isinstance(d.get("captured"), dict):
            d["captured"] = {}
        if not isinstance(d.get("dlg_seen"), list):
            d["dlg_seen"] = []
        if not isinstance(d.get("hive"), dict):
            d["hive"] = {}
    if isinstance(raw, dict) and raw.get("ver", 0) < 11:       # 6 nivells nous abans del cap final
        if d["progress"] >= 18:
            d["progress"] = 17
        if "17" in d["stars"]:
            d["stars"]["23"] = d["stars"].pop("17")
    d["skins"] = list(dict.fromkeys(OLD_SKINS.get(x, x) for x in d.get("skins", ["classic"])))
    if d.get("surv_best", 0) >= 1200 and "eternal" not in d["skins"]:
        d["skins"].append("eternal")
        d["pollen"] += 100
    _sk = OLD_SKINS.get(d.get("skin"), d.get("skin"))
    d["skin"] = _sk if _sk in d["skins"] else "classic"
    d["ver"] = SAVE_VERSION
    d["owned"] = {k: min(MAX_LV, int(v)) for k, v in d["owned"].items() if k in BEE_BY_KEY}
    d["deck"] = [k for k in d["deck"] if k in d["owned"]][:(DECK_MAX if d.get("slot6") else DECK_SIZE)]
    # claus que ja no existeixen (abelles o enemics esborrats en una versió nova) farien petar les pantalles
    d["captured"] = {k: v for k, v in d["captured"].items() if k in BEE_BY_KEY and k not in d["owned"]}
    d["evo"] = {k: v for k, v in d["evo"].items() if k in BEE_BY_KEY}
    d["mut"] = {k: v for k, v in d["mut"].items() if k in BEE_BY_KEY and v in MUTATIONS}
    evolution.migrate(d, MAX_LV)
    hive_evolution.migrate(d,HIVE_BY_ID,HIVE_MAX,MAX_CANNON,legacy=isinstance(raw,dict) and "hive_xp" not in raw)
    d["tamed"] = {k: v for k, v in d["tamed"].items() if k in ENEMIES}
    d["ess"] = {k: v for k, v in d["ess"].items() if k in ENEMIES}
    d["presets"] = [[k for k in p if k in BEE_BY_KEY] if isinstance(p, list) else [] for p in d["presets"]]
    if d.get("rescue_target") not in d["captured"]:
        d["rescue_target"] = next(iter(d["captured"]), None)
    if d.get("wild") not in d["tamed"]:
        d["wild"] = None
    job = d.get("tame_job")
    if job and (not isinstance(job, dict) or job.get("key") not in ENEMIES):
        d["tame_job"] = None
    if not d["owned"]:
        d = default_save()
    relics.migrate(d)
    expansion.migrate(d,BEE_BY_KEY,DECK_MAX if d.get('slot6') else DECK_SIZE)
    empire.normalize(d)
    if d['opts'].get('language') not in ('ca','en'):
        d['opts']['language']=None
    return d


def write_save(sv):
    if WEB and _ls() is not None:
        try:
            _ls().setItem("battlebees_save", json.dumps(sv))
        except Exception:
            pass
        return
    path = save_path()
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sv, f, indent=1)
        if os.path.exists(path):
            try:
                shutil.copyfile(path, path + ".bak")
            except OSError:
                pass
        os.replace(tmp, path)
    except OSError:
        pass


# ------------------------------------------------------------ FONTS, IMATGES I CACHES
def _mkfont(size):
    """Font monoespaiada si n'hi ha; al navegador no hi ha fonts del sistema: s'usa la per defecte."""
    if WEB:
        return pygame.font.Font(None, int(size * 1.2))
    try:
        return pygame.font.SysFont(PF, size, bold=True)
    except Exception:
        return pygame.font.Font(None, int(size * 1.2))


def make_fonts(big=False):
    global FONT, FONT_S, FONT_M, FONT_B, FONT_T
    d = 2 if big else 0
    FONT = _mkfont(17 + d)
    FONT_S = _mkfont(13 + d)
    FONT_M = _mkfont(24 + d)
    FONT_B = _mkfont(40)
    FONT_T = _mkfont(78)


def surf(im):
    return pygame.image.frombuffer(im.tobytes(), im.size, "RGBA").convert_alpha()


def white_mask(img):
    m = pygame.mask.from_surface(img)
    return m.to_surface(setcolor=(255, 255, 255, 170), unsetcolor=(0, 0, 0, 0))


def load_images_iter(progress=None, out=None):
    """Generador: carrega els sprites per trossos i va donant la fracció feta (així el navegador no es queda penjat)."""
    spr = {}
    if not HAS_PIL:
        with open(_asset_path("sprites.bin"), "rb") as f:
            data = pickle.load(f)
        items = list(data["imgs"].items())
        for i, (k, v) in enumerate(items):
            spr[k] = _unpack(v)
            if i % 20 == 0:
                yield 0.45 * i / max(1, len(items))
    else:
        spr = get_sprites(progress=progress)
    img = {}
    for n_, b in enumerate(BEE_UNITS):
        k = b["key"]
        fr = empire_bees.frames(k) if k in empire_bees.DATA else [surf(f) for f in spr["ally_" + k]]
        img["ally_" + k] = fr
        fr = evolution_art.load_base(img,k)
        img["beeicon_" + k] = fr[0]
        m = pygame.mask.from_surface(fr[0])
        img["sil_" + k] = m.to_surface(setcolor=(18, 14, 12, 255), unsetcolor=(0, 0, 0, 0))
        if n_ % 2 == 0:
            yield 0.45 + 0.2 * n_ / len(BEE_UNITS)
    keys = sorted({e.get("sprite", n) for n, e in ENEMIES.items()})
    for n_, k in enumerate(keys):
        native=empire_world.enemy_frames(k) if k in empire_world.ANT_COLORS else [surf(f) for f in spr["enemy_" + k]]
        fr = [pygame.transform.flip(f, True, False) for f in native]
        img["enemy_" + k] = fr
        m = pygame.mask.from_surface(fr[0])
        img["esil_" + k] = m.to_surface(setcolor=(18, 14, 12, 255), unsetcolor=(0, 0, 0, 0))
        if n_ % 3 == 0:
            yield 0.65 + 0.15 * n_ / len(keys)
    rest = [(n, v) for n, v in spr.items() if not n.startswith(("ally_", "enemy_"))]
    for n_, (n, v) in enumerate(rest):
        img[n] = [surf(f) for f in v] if isinstance(v, list) else surf(v)
        # Eixampla només les capes de fons i el panell, no els personatges.
        if (n.startswith("bg_") or n == "ui_panel") and isinstance(img[n], pygame.Surface):
            if img[n].get_width() == 1000:
                img[n] = pygame.transform.scale(img[n], (W, img[n].get_height()))
        if n_ % 15 == 0:
            yield 0.8 + 0.2 * n_ / max(1, len(rest))
    # Sprite propi de la torre de supervivència: compatible amb web sense Pillow.
    tower = pygame.Surface((70, 90), pygame.SRCALPHA)
    gold, light, dark = (218, 164, 56), (255, 227, 137), (34, 23, 40)
    pygame.draw.rect(tower, dark, (10, 79, 50, 11))
    pygame.draw.rect(tower, gold, (12, 81, 46, 3))
    for x in (8, 48):
        pygame.draw.rect(tower, dark, (x, 42, 14, 38))
        pygame.draw.rect(tower, (63, 48, 80), (x + 2, 45, 10, 33))
        pygame.draw.polygon(tower, gold, [(x - 1, 43), (x + 7, 27), (x + 15, 43)])
        pygame.draw.line(tower, light, (x + 7, 30), (x + 1, 42))
    pygame.draw.polygon(tower, dark, [(20, 80), (20, 31), (26, 22), (26, 13), (35, 3), (44, 13), (44, 22), (50, 31), (50, 80)])
    pygame.draw.rect(tower, (80, 57, 98), (23, 31, 24, 48))
    pygame.draw.rect(tower, (47, 34, 64), (40, 31, 7, 48))
    pygame.draw.polygon(tower, gold, [(20, 33), (26, 24), (25, 14), (31, 19), (35, 5), (39, 19), (45, 14), (44, 24), (50, 33)])
    pygame.draw.line(tower, light, (26, 24), (35, 7), 2)
    pygame.draw.polygon(tower, (36, 206, 201), [(35, 32), (43, 42), (35, 54), (27, 42)])
    pygame.draw.polygon(tower, (157, 255, 237), [(35, 32), (35, 48), (27, 42)])
    for y in (58, 65):
        pygame.draw.line(tower, gold, (23, y), (46, y))
    pygame.draw.rect(tower, dark, (30, 70, 10, 10))
    pygame.draw.arc(tower, gold, (28, 64, 14, 16), 0, math.pi, 2)
    pygame.draw.rect(tower, light, (34, 70, 2, 10))
    img["base_hive_eternal"] = pygame.transform.scale(tower, (140, 180))
    empire_world.install(img)
    empire_fx.build(img)
    img.update(titan_art.load(_asset_path("titan_atlas.png")))
    img.update(guardian_art.load(_asset_path))
    m=pygame.mask.from_surface(img["enemy_eternal_guardian"][0])
    img["esil_eternal_guardian"]=m.to_surface(setcolor=(18,14,12,255),unsetcolor=(0,0,0,0))
    if out is None:
        out = {}
    out.update(img)
    yield 1.0


def load_images(progress=None):
    out = {}
    for _ in load_images_iter(progress, out):
        pass
    return out


class HeadlessImg(dict):
    """Imatges falses per al mode --simulate (no hi ha pantalla)."""

    def __missing__(self, key):
        return [None] * 8


from render_cache import BoundedCache
_FIT = BoundedCache(256)
_SHADOW = BoundedCache(64)
_POLLEN = BoundedCache(32)
_PART = BoundedCache(192)
_TEXT = BoundedCache(512)
_FLIP_FX = BoundedCache(128)
_BAND = []


def fit(img, mw, mh):
    """Escala un sprite per cabre en (mw, mh): enter si puja, suau si baixa."""
    key = (id(img), mw, mh)
    cached = _FIT.get(key)
    if cached is None or cached[0] is not img:
        w, h = img.get_size()
        s = min(mw / w, mh / h)
        if s < 1:
            im = pygame.transform.smoothscale(img, (max(1, int(w * s)), max(1, int(h * s))))
        else:
            k = max(1, int(s))
            im = pygame.transform.scale(img, (w * k, h * k))
        _FIT[key] = (img,im)
    return _FIT[key][1]


def shadow_img(sw):
    if sw not in _SHADOW:
        base = pygame.Surface((80, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(base, (0, 0, 0, 90), (0, 0, 80, 24))
        _SHADOW[sw] = pygame.transform.smoothscale(base, (sw, max(6, sw // 4)))
    return _SHADOW[sw]


def pollen_img(sc):
    k = max(4, int(16 * sc))
    k = (k // 4) * 4
    if k not in _POLLEN:
        _POLLEN[k] = pygame.transform.scale(IMG["proj_pollen"], (k, k))
    return _POLLEN[k]


def part_img(col, r, a):
    key = (col, r, a // 32)
    if key not in _PART:
        sf = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.circle(sf, tuple(col) + (min(255, (a // 32) * 32 + 16),), (7, 7), r)
        _PART[key] = sf
    return _PART[key]


def cannon_band():
    if not _BAND:
        band = pygame.Surface((300, UI_Y), pygame.SRCALPHA)
        for i in range(300):
            band.fill((214, 190, 100, int(100 * (i / 300) ** 1.5)), (i, 0, 1, UI_Y))
        _BAND.append(band)
    return _BAND[0]


def make_hex_bg(theme="base"):
    th = THEMES.get(theme, THEMES["base"])
    s = pygame.Surface((W, H))
    s.fill(th["bg"])
    r = 26
    for row in range(-1, H // int(r * 1.5) + 2):
        for col in range(-1, W // int(r * 1.75) + 2):
            x = col * r * 1.75 + (r * 0.875 if row % 2 else 0)
            y = row * r * 1.5
            pts = [(x + r * 0.96 * math.cos(math.radians(60 * k + 30)),
                    y + r * 0.96 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            pygame.draw.polygon(s, th["hexc"], pts, 2)
    return s


# ------------------------------------------------------------ DIBUIX BÀSIC
def rendered_text(font,s,color):
    key=(font,s,tuple(color))
    if key not in _TEXT:
        _TEXT[key]=font.render(s,True,color)
    return _TEXT[key]


def txt(s, x, y, font=None, color=C_TXT, center=False, shadow=True, right=False):
    s=loc.tr(s)
    font = font or FONT
    if shadow:
        sh = rendered_text(font,s,(20,14,8))
        r = sh.get_rect()
        if center:
            r.center = (x + 1, y + 2)
        elif right:
            r.topright = (x + 1, y + 2)
        else:
            r.topleft = (x + 1, y + 2)
        screen.blit(sh, r)
    img = rendered_text(font,s,color)
    r = img.get_rect()
    if center:
        r.center = (x, y)
    elif right:
        r.topright = (x, y)
    else:
        r.topleft = (x, y)
    screen.blit(img, r)


def ellipsize(s, font, maxw):
    """Retalla el text amb «…» perquè hi càpiga (si ja hi cap, el torna igual)."""
    s=loc.tr(s)
    if font.size(s)[0] <= maxw:
        return s
    while len(s) > 1 and font.size(s + "…")[0] > maxw:
        s = s[:-1]
    return s.rstrip() + "…"


def txt_fit(s, x, y, maxw, fonts, color=C_TXT, **kw):
    """Com txt(), però si no cap prova una lletra més petita i, si encara no, retalla amb «…»."""
    s=loc.tr(s)
    for f in fonts:
        if f.size(s)[0] <= maxw:
            return txt(s, x, y, f, color, **kw)
    txt(ellipsize(s, fonts[-1], maxw), x, y, fonts[-1], color, **kw)


def bar(x, y, w, h, frac, col=C_GREEN):
    pygame.draw.rect(screen, (40, 14, 10), (x - w / 2, y, w, h))
    pygame.draw.rect(screen, col, (x - w / 2, y, w * max(0, min(1, frac)), h))
    pygame.draw.rect(screen, (0, 0, 0), (x - w / 2, y, w, h), 1)


def button(r, col):
    pygame.draw.rect(screen, C_BORDER, r.inflate(4, 4))
    pygame.draw.rect(screen, col, r)
    pygame.draw.rect(screen, tuple(min(255, v + 30) for v in col), (r.x, r.y, r.w, 2))
    pygame.draw.rect(screen, tuple(int(v * 0.7) for v in col), (r.x, r.bottom - 3, r.w, 3))


def draw_capsule(cx, cy, r, top, shake=0.0):
    cx += shake
    pygame.draw.circle(screen, C_BORDER, (cx, cy), r + 3)
    pygame.draw.circle(screen, (226, 214, 184), (cx, cy), r)
    pygame.draw.circle(screen, top, (cx, cy), r, draw_top_left=True, draw_top_right=True)
    pygame.draw.rect(screen, C_BORDER, (cx - r, cy - 2, r * 2, 5))
    pygame.draw.circle(screen, (250, 244, 224), (cx - r // 3, cy - r // 2), max(3, r // 7))


def star_pts(cx, cy, r):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def draw_star(cx, cy, r, filled):
    pts = star_pts(cx, cy, r)
    pygame.draw.polygon(screen, (236, 200, 70) if filled else (60, 52, 44), pts)
    pygame.draw.polygon(screen, (110, 84, 24) if filled else (30, 26, 22), pts, 1)


def rar_icon(x, y, rarity, s=7):
    """Símbol de raresa (forma + color): cercle = comuna, rombe = rara, estrella = llegendària."""
    col = RAR_COL[rarity]
    if rarity == "common":
        pygame.draw.circle(screen, col, (x, y), s - 1)
        pygame.draw.circle(screen, C_BORDER, (x, y), s - 1, 1)
    elif rarity == "rare":
        pts = [(x, y - s), (x + s, y), (x, y + s), (x - s, y)]
        pygame.draw.polygon(screen, col, pts)
        pygame.draw.polygon(screen, C_BORDER, pts, 1)
    else:
        pts = star_pts(x, y, s + 2)
        pygame.draw.polygon(screen, col, pts)
        pygame.draw.polygon(screen, C_BORDER, pts, 1)


def status_icons(u, x, top):
    icons = []
    if u.poison_t > 0:
        icons.append("burn" if u.pfx_name == "fx_burn" else "poison")
    if u.slow_t > 0:
        icons.append("slow")
    if u.stun_t > 0:
        icons.append("stun")
    x0 = x - (len(icons) - 1) * 7
    for i, k in enumerate(icons):
        cx, cy = int(x0 + i * 14), int(top)
        if k == "poison":
            pygame.draw.circle(screen, (130, 200, 90), (cx, cy), 4)
            pygame.draw.circle(screen, (30, 60, 20), (cx, cy), 4, 1)
        elif k == "burn":
            pts = [(cx, cy - 5), (cx - 4, cy + 3), (cx + 4, cy + 3)]
            pygame.draw.polygon(screen, (246, 140, 50), pts)
            pygame.draw.polygon(screen, (90, 30, 10), pts, 1)
        elif k == "slow":
            pts = [(cx, cy - 5), (cx + 4, cy), (cx, cy + 5), (cx - 4, cy)]
            pygame.draw.polygon(screen, (130, 190, 240), pts)
            pygame.draw.polygon(screen, (30, 60, 110), pts, 1)
        else:
            pygame.draw.rect(screen, (240, 220, 90), (cx - 1, cy - 5, 3, 10))
            pygame.draw.rect(screen, (240, 220, 90), (cx - 5, cy - 1, 10, 3))


def lvl_mult(lv):
    return 1 + 0.15 * (lv - 1)


# ------------------------------------------------------------ SO (execució)
AUDIO = dict(ok=False, sfx={}, music={}, cur=None, last={}, opts=None, chan=None, channels=[], index=0)
SFX_GAP = {"hit": 70, "sting": 80, "buzz": 60, "die": 60, "heal": 200, "click": 30, "slash": 70, "thud": 90, "zap": 70, "magic": 90, "crit": 60}


def audio_init(data):
    try:
        def _init():
            try:
                pygame.mixer.init(SR, -16, 1, 512, allowedchanges=0)
            except TypeError:
                pygame.mixer.init(SR, -16, 1, 512)
        if not pygame.mixer.get_init():
            _init()
        fr, _size, ch = pygame.mixer.get_init()
        if fr != SR or ch != 1:
            pygame.mixer.quit()
            _init()
            fr, _size, ch = pygame.mixer.get_init()
            if fr != SR or ch != 1:
                return
        pygame.mixer.set_num_channels(12)
        pygame.mixer.set_reserved(2)
        AUDIO["sfx"] = {k: pygame.mixer.Sound(buffer=v) for k, v in data["sfx"].items()}
        AUDIO["music"] = {k: pygame.mixer.Sound(buffer=v) for k, v in data["music"].items()}
        AUDIO["channels"] = [pygame.mixer.Channel(i) for i in range(2)]
        AUDIO["index"] = 0
        AUDIO["chan"] = AUDIO["channels"][0]
        AUDIO["cur"] = None
        AUDIO["last"].clear()
        AUDIO["ok"] = True
    except Exception:
        AUDIO["ok"] = False


def sfx(name, vol=1.0):
    o = AUDIO["opts"]
    if not AUDIO["ok"] or not o or not o.get("sfx", True):
        return
    now = pygame.time.get_ticks()
    gap = 160 if name.startswith("impact_") else 100 if name.startswith("bee_") else SFX_GAP.get(name, 40)
    if now - AUDIO["last"].get(name, -1000) < gap:
        return
    AUDIO["last"][name] = now
    s = AUDIO["sfx"].get(name)
    if s:
        s.set_volume(min(1.0, o.get("sfx_volume", o.get("volume", .6)) * vol))
        s.play()


def music_play(name):
    if not AUDIO["ok"]:
        return
    o = AUDIO["opts"] or {}
    if not o.get("music", True):
        if AUDIO["cur"] is not None:
            for ch in AUDIO["channels"]:
                ch.stop()
        AUDIO["cur"] = None
        return
    if AUDIO["cur"] == name:
        return
    AUDIO["cur"] = name
    # Old local sound caches may lack expansion tracks; create only missing themes.
    if name.startswith("empire_") and name not in AUDIO["music"] and name in _MUSIC:
        AUDIO["music"][name]=pygame.mixer.Sound(buffer=make_music(name))
    snd = AUDIO["music"].get(name) or AUDIO["music"].get("calm")
    if snd:
        old = AUDIO["chan"]
        AUDIO["index"] = 1-AUDIO["index"]
        ch = AUDIO["channels"][AUDIO["index"]]
        ch.stop()
        old.fadeout(600)
        # Sound gain stays independent of SDL's channel fade envelope.
        snd.set_volume(o.get("music_volume", o.get("volume", .6)) * .55)
        ch.set_volume(1.)
        ch.play(snd, loops=-1, fade_ms=600)
        AUDIO["chan"] = ch


def apply_audio():
    """Torna a aplicar les opcions de so (volum / música activada)."""
    if not AUDIO["ok"]:
        return
    o = AUDIO["opts"] or {}
    if not o.get("music", True):
        for ch in AUDIO["channels"]:
            ch.stop()
        AUDIO["cur"] = None
    else:
        for snd in AUDIO["music"].values():
            snd.set_volume(o.get("music_volume", o.get("volume", .6)) * .55)


def music_for_game(g):
    if g.state == "intro":
        return g.story_music()
    if g.state in ("bee_epilogue","bee_credits"):return "calm"
    if g.state=="battleants_prologue":return "empire_rebellion"
    if g.state=="ant_battle":return ant_battle.finale.music(g.ant_battle.level,g.ant_battle.boss_phase)
    if g.state=="ant_story":return "empire_rebellion" if g.ant_story["level"]<=45 else "empire_alliance"
    if g.state.startswith("ant_") and g.state!="ant_result":return "empire_rebellion"
    if g.state=="ant_result":return "victory" if g.ant_battle.outcome else "defeat"
    if g.state in ("win", "lose"):
        return "victory" if g.state == "win" else "defeat"
    if g.state == "play":
        boss = getattr(g, "surv_guardian", None)
        if boss is not None and boss.hp > 0:
            key = boss.guardian_key
            final = g.surv_guardian_phase >= guardians.SPECS[key]["phases"]
            return "guardian_"+key+("_final" if final else "")
        if g.stage.get("survival") and g.time >= 900:
            return "epic"
        if g.stage.get("empire_level"):
            return "boss" if g.stage.get("empire_boss") else "tense"
        return MUSIC_BY_BG.get(g.stage["bg"], "calm")
    return "calm" if g.state == "title" else "hive"


def relic_sound(found):
    if not found:
        return "levelup"
    rank = {"Comuna":"common","Rara":"rare","Èpica":"epic","Llegenda":"legend","Mítica":"mythic"}
    tiers = list(rank)
    rarest = max((relics.CAT[k]["rarity"] for k in found), key=tiers.index)
    return "relic_"+rank[rarest]


# ------------------------------------------------------------ ENTITATS
class Base:
    def __init__(self, x, hp, r):
        self.x, self.hp, self.max, self.r = x, hp, hp, r

    def damage(self, a):
        self.hp = max(0, self.hp - a)


SEQ = (0, 1, 2, 1)
LUNGE_AMP = {"crush": 22, "dash": 30, "slam": 3, "ram": 16, "stomp": 4, "royal": 6}


def anim_img(lst, anim, rate=10, phase=0.0):
    if len(lst) >= NF + 2:
        return lst[int(anim * rate * 0.6 + phase) % NF]
    return lst[SEQ[int(anim * rate + phase) % 4] % len(lst)]


_VAR = BoundedCache(320)


def variant(key, fr, kind):
    """Versions derivades d'un fotograma (flaix blanc / estela), creades només quan cal."""
    k = (key, fr, kind)
    if k not in _VAR:
        base = IMG[key][fr]
        if kind == "hit":
            _VAR[k] = white_mask(base)
        else:
            gh = base.copy()
            gh.set_alpha(90)
            _VAR[k] = gh
    return _VAR[k]


class Unit:
    def __init__(self, d, side, mult=1.0):
        self.d = d
        self.side = side              # 0 = abelles, 1 = enemics
        self.dir = 1 if side == 0 else -1
        self.r = d["r"]
        self.x = CAT_BASE_X + 50 if side == 0 else ENEMY_BASE_X - 70
        self.y = GROUND + random.randint(0, 28)
        self.max = d["hp"] * (mult if side == 1 else 1)
        self.hp = self.max
        self.cd = 0.0
        self.kb_t = 0.0
        self.kb_v = 0.0
        self.kb_done = 0
        self.entry_push = None
        self.lunge = 0.0
        self.lunge_len = 0.18
        self.hit_t = 0.0
        self.phase = random.uniform(0, 6)
        self.poison_t = self.poison_dps = self.pfx_t = 0.0
        self.slow_t = self.stun_t = self.dash_t = 0.0
        self.pfx_name = "fx_poison"
        self.heal_t = 1.0
        self.branch_t = 0.0
        self.branch_shield = 0.0
        self.moving = False
        self.last_img = None
        self.last_c = (0, 0)
        self.last_fr = -1
        self.key = ("ally_" + d["key"]) if side == 0 else ("enemy_" + d.get("sprite", d["id"]))
        if side == 0 and (d.get("branch") or d.get("mutation")):
            self.key = evolution_art.sprite_key(d["key"],d.get("branch"),d.get("mutation"))
        if side == 1 and d["id"] in guardians.IDS:
            self.key = "enemy_"+d["id"]
        if side == 0 and str(d["key"]).startswith("wild_"):
            self.key = "tamed_" + d.get("sprite", d["id"])

    def knock(self):
        self.kb_t = 0.35
        self.kb_v = 230

    def damage(self, amt, allow_knock=True):
        self.hp -= amt
        self.hit_t = 0.1
        if self.hp > 0:
            n = self.d["kb"]
            passed=(self.max-self.hp)/self.max*n
            if not allow_knock:
                self.kb_done=max(self.kb_done,int(passed))
            elif passed>=self.kb_done+1:
                self.kb_done+=1
                self.knock()

    def update(self, g, dt):
        if self.hp<=0:return
        if self.entry_push is not None:
            origin,dest,left=self.entry_push
            left=max(0.,left-dt)
            q=1.-left/.90
            self.x=origin+(dest-origin)*(1-(1-q)**3)
            self.moving=False
            self.lunge=self.kb_t=self.kb_v=0.
            self.entry_push=(origin,dest,left) if left>0 else None
            return
        self.branch_t = max(0., self.branch_t - dt)
        self.branch_shield = max(0., self.branch_shield - dt)
        self.hit_t = max(0, self.hit_t - dt)
        self.dash_t = max(0, self.dash_t - dt)
        if self.lunge > 0:
            self.lunge -= dt
        if self.poison_t > 0:
            self.poison_t -= dt
            self.hp -= self.poison_dps * dt
            self.pfx_t -= dt
            if self.pfx_t <= 0:
                self.pfx_t = 0.5
                g.spawn_fx(self.pfx_name, self.x, self.y - self.d["hover"] - 30)
        if self.slow_t > 0:
            self.slow_t -= dt
        if self.d.get("id") in guardians.IDS:
            self.stun_t = min(self.stun_t, 0.20)
            self.kb_t = min(self.kb_t, 0.25)
            self.kb_v = min(self.kb_v, 160)
            self.slow_t = min(self.slow_t, 0.8)
        if self.stun_t > 0:
            self.stun_t -= dt
            return
        if self.kb_t > 0:
            self.kb_t -= dt
            self.x -= self.dir * self.kb_v * dt
            self.kb_v *= 0.93
            return
        self.cd -= dt
        if self.d.get("id") in guardians.IDS and (self.lunge>0 or g.surv_guardian_windup>0 or getattr(self,"guardian_charge",None)):
            self.moving=False
            return
        foes = g.enemies if self.side == 0 else g.cats
        rng = self.d["range"] * (g.weather_range() if self.d["range"] > 60 else 1.0)
        target, best = None, 1e9
        tank_t, tank_best = None, 1e9
        for f in foes:
            if f.hp<=0:continue
            dist = abs(f.x - self.x) - f.r - self.r
            if dist <= rng:
                if dist < best:
                    best, target = dist, f
                if f.d.get("tank") and dist < tank_best:
                    tank_best, tank_t = dist, f
        if tank_t is not None and self.side == 1:
            target = tank_t
        base = g.enemy_base if self.side == 0 else g.cat_base
        base_in_range = abs(base.x - self.x) - base.r - self.r <= rng
        if target or base_in_range:
            if self.cd <= 0:
                self.cd = self.d["atkcd"]
                self.lunge_len = .84 if self.d.get("id") in guardians.IDS else (0.3 if self.d["style"] == "dash" else 0.24)
                self.lunge = self.lunge_len
                if self.d.get("id")=="eternal_guardian":
                    # Wait for the claw to reach the ground (66% of the pose).
                    g.after(.56,lambda u=self,t=target or base:g.titan_slam(u,t))
                elif self.d.get("id") in guardians.IDS:
                    g.after(.42,lambda u=self,t=target or base:g.guardian_impact(u,t))
                else:g.do_attack(self, target or base)
            self.moving = False
        else:
            self.moving = True
            dest=self.x+self.dir*self.d["speed"]*dt*(0.55 if self.slow_t>0 else 1.0)*g.weather_speed(self.side)
            self.x=guardians.blocked_advance(self,foes,dest)
            self.moving=abs(self.x-dest)<1e-6

    def draw(self, g):
        if self.d.get("id")=="eternal_guardian":
            titan_art.draw(self,g,globals());return
        if self.d.get("id") in guardians.IDS:
            guardian_art.draw(self,g,globals());return
        if self.side == 0 and (self.d.get("branch") or self.d.get("mutation")):
            evolution_art.ensure(IMG,self.d["key"],self.d.get("branch"),self.d.get("mutation"))
        frames = IMG[self.key]
        n = len(frames)
        rich = n >= NF + 2
        rate = (15.0 if self.d["hover"] else 5.0 + self.d["speed"] * 0.08) * (0.55 if self.slow_t > 0 else 1.0)
        if self.stun_t > 0 or self.kb_t > 0:
            fr = NF // 2 if rich else 2
        elif rich:
            fr = int(g.anim * rate + self.phase) % NF
            if self.lunge > 0:
                fr = NF if (1 - self.lunge / self.lunge_len) < 0.4 else NF + 1
        else:
            fr = SEQ[int(g.anim * 10 + self.phase) % 4] % n
        bob = math.sin(g.anim * 5 + self.phase) * 3 if self.d["hover"] else 0
        if not self.d["hover"] and self.moving and self.kb_t <= 0:
            bob = -abs(math.sin(g.anim * rate * math.pi * 2 / NF + self.phase)) * 2.5
        hop = math.sin((1 - self.kb_t / 0.35) * math.pi) * 20 if self.kb_t > 0 else 0
        amp = LUNGE_AMP.get(self.d["style"], 9)
        off = 0.0
        if self.lunge > 0:
            off = self.dir * amp * math.sin(math.pi * (1 - self.lunge / self.lunge_len))
        x = self.x + off
        if guardians.solid_front(self):
            x=guardians.blocked_advance(self,g.foes_of(self),x)
        sh = shadow_img(int(self.r * 2.4))
        screen.blit(sh, sh.get_rect(center=(x, self.y)))
        img = frames[fr]
        yb = self.y - self.d["hover"] - bob - hop
        if self.dash_t > 0:
            for i in (3, 2, 1):
                gh = variant(self.key, fr, "ghost")
                screen.blit(gh, gh.get_rect(midbottom=(x - self.dir * i * 12, yb)))
        scl = self.d.get("scale")
        if scl:
            kq0 = ("scl", self.key, fr, int(scl * 10))
            if kq0 not in _VAR:
                _VAR[kq0] = pygame.transform.smoothscale(img, (int(img.get_width() * scl), int(img.get_height() * scl)))
            img = _VAR[kq0]
        if self.side == 0 and self.d.get("key") == "giant":
            st_ = math.sin(g.anim * rate * math.pi * 2 / NF + self.phase)
            sq = 1.0 + (0.05 * st_ if self.moving else 0.02 * math.sin(g.anim * 3))
            if self.lunge > 0:
                sq = 1.0 + 0.10 * math.sin(math.pi * (1 - self.lunge / self.lunge_len))
            q = int(round(sq * 50))
            kq = ("sq", self.key, fr, q)
            if kq not in _VAR:
                sqv = q / 50.0
                _VAR[kq] = pygame.transform.smoothscale(img, (max(1, int(img.get_width() / sqv)), max(1, int(img.get_height() * sqv))))
            img = _VAR[kq]
            if self.moving and fr != self.last_fr and fr in (0, NF // 2) and self.kb_t <= 0:
                g.puff(x - 6, self.y, (196, 178, 140), 6)
                g.add_shake(0.05)
            self.last_fr = fr
        if self.d.get("true_royal"):
            key=("true-royal",fr,img.get_size())
            if key not in _VAR:
                colored=img.copy();colored.fill((178,214,255,255),special_flags=pygame.BLEND_RGBA_MULT);_VAR[key]=colored
            img=_VAR[key]
        if self.d.get("legend_power"):
            img=legend_art.frame(img,self.d["legend_power"],self.d.get("legend_path",-1))
        rect = img.get_rect(midbottom=(x, yb))
        screen.blit(img, rect)
        if self.d.get("legend_power"):
            col=expansion.LEGENDS[self.d["legend_power"]][4]
            pygame.draw.ellipse(screen,col,(int(x-self.r*1.25),int(self.y-5),int(self.r*2.5),12),2)
            draw_star(int(x-20),int(rect.top-8),6,True)
            for i in range(3):
                pygame.draw.circle(screen,col if i<getattr(self,"legend_hits",0)%3 else (73,63,45),(int(x)-9+i*9,int(rect.top)-20),3)
        if self.side==0 and self.branch_shield>0:
            pygame.draw.arc(screen,(242,205,127),rect.inflate(8,6),.2,2.95,2)
        self.last_img, self.last_c = img, rect.center
        if self.hit_t > 0 and not self.d.get("scale"):
            screen.blit(variant(self.key, fr, "hit"), rect)
        if self.hp < self.max:
            bar(x, rect.top - 9, 34, 5, self.hp / self.max, C_GREEN if self.side == 0 else C_RED)
        status_icons(self, x, rect.top - 20)
        if self.d.get("evo"):
            draw_star(int(x + 24), int(rect.top - 9), 6, True)


# ------------------------------------------------------------ ICONES, BOLA D'AMBRE, TRANSICIONS
def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_gear(cx, cy, r, col=(236, 222, 190)):
    for k in range(8):
        a = k * math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        pa, pb = (-sa, ca), (ca, sa)
        hw = r * 0.2
        pts = [(cx + pb[0] * r * 0.55 + pa[0] * hw, cy + pb[1] * r * 0.55 + pa[1] * hw),
               (cx + pb[0] * r + pa[0] * hw * 0.8, cy + pb[1] * r + pa[1] * hw * 0.8),
               (cx + pb[0] * r - pa[0] * hw * 0.8, cy + pb[1] * r - pa[1] * hw * 0.8),
               (cx + pb[0] * r * 0.55 - pa[0] * hw, cy + pb[1] * r * 0.55 - pa[1] * hw)]
        pygame.draw.polygon(screen, col, pts)
    pygame.draw.circle(screen, col, (cx, cy), int(r * 0.72))
    pygame.draw.circle(screen, C_DARK, (cx, cy), int(r * 0.3))
    pygame.draw.circle(screen, C_BORDER, (cx, cy), int(r * 0.72), 1)


def draw_chart(cx, cy, s, col=(236, 222, 190)):
    for i, h in enumerate((0.5, 0.95, 0.7)):
        x = cx - s * 0.7 + i * s * 0.55
        pygame.draw.rect(screen, col, (x, cy + s * 0.6 - s * 1.2 * h, s * 0.4, s * 1.2 * h))
        pygame.draw.rect(screen, C_BORDER, (x, cy + s * 0.6 - s * 1.2 * h, s * 0.4, s * 1.2 * h), 1)
    pygame.draw.line(screen, C_BORDER, (cx - s * 0.85, cy + s * 0.62), (cx + s * 0.85, cy + s * 0.62), 2)


def draw_book(cx, cy, s, col=(236, 222, 190)):
    pygame.draw.rect(screen, (120, 70, 50), (cx - s * 0.8, cy - s * 0.65, s * 1.6, s * 1.3))
    pygame.draw.rect(screen, col, (cx - s * 0.7, cy - s * 0.55, s * 0.65, s * 1.1))
    pygame.draw.rect(screen, col, (cx + s * 0.05, cy - s * 0.55, s * 0.65, s * 1.1))
    pygame.draw.line(screen, C_BORDER, (cx, cy - s * 0.65), (cx, cy + s * 0.65), 2)
    for k in range(3):
        pygame.draw.line(screen, (150, 130, 100), (cx - s * 0.6, cy - s * 0.3 + k * s * 0.3), (cx - s * 0.15, cy - s * 0.3 + k * s * 0.3))


def draw_gift(cx, cy, s, col=(214, 90, 70)):
    pygame.draw.rect(screen, col, (cx - s * 0.7, cy - s * 0.15, s * 1.4, s * 0.85))
    pygame.draw.rect(screen, tuple(min(255, v + 30) for v in col), (cx - s * 0.78, cy - s * 0.45, s * 1.56, s * 0.35))
    pygame.draw.rect(screen, (240, 210, 90), (cx - s * 0.12, cy - s * 0.45, s * 0.24, s * 1.15))
    pygame.draw.circle(screen, (240, 210, 90), (cx - s * 0.2, cy - s * 0.6), int(s * 0.2), 2)
    pygame.draw.circle(screen, (240, 210, 90), (cx + s * 0.2, cy - s * 0.6), int(s * 0.2), 2)
    pygame.draw.rect(screen, C_BORDER, (cx - s * 0.7, cy - s * 0.15, s * 1.4, s * 0.85), 1)


def draw_news(cx, cy, s):
    pygame.draw.rect(screen, (236, 226, 196), (cx - s * 0.8, cy - s * 0.6, s * 1.6, s * 1.2))
    pygame.draw.rect(screen, C_BORDER, (cx - s * 0.8, cy - s * 0.6, s * 1.6, s * 1.2), 2)
    pygame.draw.rect(screen, (150, 70, 60), (cx - s * 0.6, cy - s * 0.4, s * 0.5, s * 0.4))
    for k in range(3):
        pygame.draw.line(screen, (90, 84, 76), (cx - s * 0.0, cy - s * 0.4 + k * s * 0.25), (cx + s * 0.6, cy - s * 0.4 + k * s * 0.25), 2)
    pygame.draw.line(screen, (90, 84, 76), (cx - s * 0.6, cy + s * 0.3), (cx + s * 0.6, cy + s * 0.3), 2)


def draw_house(cx, cy, s):
    pygame.draw.polygon(screen, (190, 70, 56), [(cx - s * 0.9, cy - s * 0.05), (cx, cy - s * 0.8), (cx + s * 0.9, cy - s * 0.05)])
    pygame.draw.rect(screen, (236, 206, 140), (cx - s * 0.65, cy - s * 0.05, s * 1.3, s * 0.8))
    pygame.draw.rect(screen, C_BORDER, (cx - s * 0.65, cy - s * 0.05, s * 1.3, s * 0.8), 2)
    pygame.draw.rect(screen, (120, 70, 40), (cx - s * 0.18, cy + s * 0.25, s * 0.36, s * 0.5))


def draw_cage(cx, cy, s):
    pygame.draw.rect(screen, (80, 66, 96), (cx - s * 0.8, cy - s * 0.7, s * 1.6, s * 1.4), 3)
    for k in range(-2, 3):
        pygame.draw.line(screen, (80, 66, 96), (cx + k * s * 0.35, cy - s * 0.7), (cx + k * s * 0.35, cy + s * 0.7), 3)
    pygame.draw.circle(screen, (170, 90, 220), (int(cx), int(cy)), int(s * 0.28))


def draw_paw(cx, cy, s):
    pygame.draw.ellipse(screen, (60, 40, 30), (cx - s * 0.5, cy - s * 0.1, s * 1.0, s * 0.8))
    for dx, dy in ((-0.75, -0.2), (-0.28, -0.7), (0.28, -0.7), (0.75, -0.2)):
        pygame.draw.circle(screen, (60, 40, 30), (int(cx + dx * s), int(cy + dy * s)), int(s * 0.25))


def draw_bag(cx, cy, s):
    pygame.draw.polygon(screen, (150, 98, 54), [(cx - s * 0.55, cy - s * 0.2), (cx + s * 0.55, cy - s * 0.2),
                                                (cx + s * 0.8, cy + s * 0.7), (cx - s * 0.8, cy + s * 0.7)])
    pygame.draw.polygon(screen, C_BORDER, [(cx - s * 0.55, cy - s * 0.2), (cx + s * 0.55, cy - s * 0.2),
                                           (cx + s * 0.8, cy + s * 0.7), (cx - s * 0.8, cy + s * 0.7)], 2)
    pygame.draw.rect(screen, (120, 74, 40), (cx - s * 0.4, cy - s * 0.42, s * 0.8, s * 0.22))
    pygame.draw.circle(screen, (240, 200, 70), (cx, cy + s * 0.25), int(s * 0.28))
    pygame.draw.circle(screen, (150, 110, 20), (cx, cy + s * 0.25), int(s * 0.28), 2)


_CRACKS = [[(0.12, -0.95), (0.0, -0.55), (0.16, -0.2), (0.02, 0.12)],
           [(-0.8, 0.45), (-0.45, 0.28), (-0.38, -0.05), (-0.1, -0.12)],
           [(0.9, -0.25), (0.55, -0.08), (0.58, 0.28), (0.28, 0.5)],
           [(-0.3, 0.92), (-0.05, 0.55), (0.18, 0.62)],
           [(-0.6, -0.7), (-0.35, -0.4), (-0.5, -0.15)],
           [(0.45, 0.8), (0.3, 0.45), (0.5, 0.3)]]


def _egg(cx, cy, rx, ry, k=1.0, tilt=-0.14, n=44):
    """Contorn d'una gota d'ambre (ou una mica estret a dalt)."""
    ca, sa = math.cos(tilt), math.sin(tilt)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        u = math.cos(t)
        x = rx * k * math.sin(t) * (0.80 - 0.30 * u)
        y = -ry * k * u
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def _ell(cx, cy, rx, ry, ang=0.0, n=18):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + rx * math.cos(2 * math.pi * i / n) * ca - ry * math.sin(2 * math.pi * i / n) * sa,
             cy + rx * math.cos(2 * math.pi * i / n) * sa + ry * math.sin(2 * math.pi * i / n) * ca) for i in range(n)]


_SPECKS = [(-0.34, -0.22, 2), (0.30, 0.10, 2), (0.06, 0.58, 2), (-0.38, 0.42, 1), (0.34, -0.46, 2), (0.12, -0.64, 1),
           (-0.12, 0.30, 1), (0.40, 0.45, 1), (-0.05, -0.38, 1)]
_BUBBLES = [(0.30, 0.52, 3), (-0.30, -0.50, 2), (0.46, 0.18, 2), (-0.44, 0.10, 2)]


def draw_amber(cx, cy, r, tint, cracks=0, shake=(0, 0), glow=0.0):
    """Gota d'ambre translúcida amb una abella fossilitzada a dins (es pot esquerdar)."""
    cx, cy = cx + shake[0], cy + shake[1]
    rx, ry = r * 0.84, r * 1.14
    rim = _mix(tint, (70, 22, 4), 0.62)
    core = _mix(tint, (255, 238, 130), 0.62)
    if glow > 0:
        for k in range(3):
            g_ = pygame.Surface((int(rx * 3.2), int(ry * 3.2)), pygame.SRCALPHA)
            pygame.draw.polygon(g_, tint + (int(40 * glow / (k + 1)),), _egg(rx * 1.6, ry * 1.6, rx, ry, 1.12 + 0.16 * k))
            screen.blit(g_, (int(cx - rx * 1.6), int(cy - ry * 1.6)))
    pygame.draw.polygon(screen, _mix(rim, (0, 0, 0), 0.45), _egg(cx, cy, rx, ry, 1.05))
    N = 16
    for k in range(N):
        t = k / (N - 1)
        col = _mix(rim, tint, min(1.0, t * 2)) if t < 0.5 else _mix(tint, core, (t - 0.5) * 2)
        pygame.draw.polygon(screen, col, _egg(cx - r * 0.04 * t, cy + r * 0.02 * t, rx, ry, 1.0 - 0.92 * t))
    # vetes de resina
    for a_, b_, c_, d_ in ((-0.55, -0.30, -0.1, 0.62), (0.52, -0.1, 0.2, 0.68)):
        pygame.draw.line(screen, _mix(tint, (255, 232, 150), 0.35), (cx + a_ * rx, cy + b_ * ry), (cx + c_ * rx, cy + d_ * ry), 1)
    for sx, sy, sz in _SPECKS:
        pygame.draw.circle(screen, (60, 30, 8), (int(cx + sx * rx), int(cy + sy * ry)), max(1, int(sz * r / 70)))
    for bx_, by_, bz in _BUBBLES:
        p = (int(cx + bx_ * rx), int(cy + by_ * ry))
        pygame.draw.circle(screen, _mix(tint, (255, 250, 220), 0.5), p, max(2, int(bz * r / 50)))
        pygame.draw.circle(screen, _mix(tint, (90, 40, 6), 0.4), p, max(2, int(bz * r / 50)), 1)
    # abella fossilitzada (mirant a la dreta, girada)
    ca, sa = math.cos(-0.42), math.sin(-0.42)

    def T(pts):
        return [(cx + (x * ca - y * sa) * r, cy + (x * sa + y * ca) * r) for x, y in pts]
    wing = _mix(tint, (255, 244, 200), 0.5)
    for wp in ([(0.06, -0.06), (-0.18, -0.46), (0.06, -0.52), (0.20, -0.12)], [(0.16, -0.06), (0.08, -0.38), (0.32, -0.34), (0.30, -0.08)]):
        pygame.draw.polygon(screen, wing, T(wp))
        pygame.draw.polygon(screen, _mix(tint, (80, 40, 8), 0.55), T(wp), 1)
    for lg in ([(0.08, 0.1), (0.02, 0.3)], [(0.14, 0.1), (0.14, 0.32)], [(0.2, 0.08), (0.28, 0.28)]):
        pygame.draw.lines(screen, (70, 38, 8), False, T(lg), 2)
    pygame.draw.polygon(screen, (78, 42, 10), T(_ell(-0.24, 0.02, 0.32, 0.17)))
    for bxx in (-0.34, -0.22, -0.10):
        pygame.draw.polygon(screen, _mix(tint, (200, 130, 20), 0.5), T([(bxx, -0.14), (bxx + 0.06, -0.14), (bxx + 0.06, 0.18), (bxx, 0.18)]))
    pygame.draw.polygon(screen, (60, 32, 8), T([(-0.56, 0.02), (-0.66, 0.06), (-0.56, 0.08)]))
    pygame.draw.polygon(screen, (110, 64, 18), T(_ell(0.14, 0.0, 0.13, 0.12)))
    pygame.draw.polygon(screen, (40, 22, 6), T(_ell(0.31, 0.02, 0.10, 0.09)))
    pygame.draw.circle(screen, (255, 230, 150), (int(T([(0.34, -0.01)])[0][0]), int(T([(0.34, -0.01)])[0][1])), max(1, int(r / 40)))
    pygame.draw.lines(screen, (60, 32, 8), False, T([(0.38, -0.06), (0.5, -0.2), (0.58, -0.22)]), 1)
    pygame.draw.lines(screen, (60, 32, 8), False, T([(0.36, -0.08), (0.42, -0.26), (0.5, -0.3)]), 1)
    # reflexos i vora
    arc = [(cx + (rx * 0.9) * math.cos(math.radians(a)) * 0.98, cy + (ry * 0.9) * math.sin(math.radians(a)) * 0.98) for a in range(205, 262, 6)]
    pygame.draw.lines(screen, (255, 246, 206), False, arc, 3)
    pygame.draw.polygon(screen, (255, 252, 232), _ell(cx - 0.42 * rx, cy - 0.55 * ry, r * 0.09, r * 0.05, -0.8))
    pygame.draw.polygon(screen, (60, 26, 6), _egg(cx, cy, rx, ry, 1.0), 3)
    for line in _CRACKS[:cracks * 2]:
        pts = [(cx + px * r * 0.92, cy + py * r * 0.92) for px, py in line]
        pygame.draw.lines(screen, (46, 22, 4), False, pts, 3)
        pygame.draw.lines(screen, (255, 236, 170), False, [(x + 1, y - 1) for x, y in pts], 1)


ROLE_COL = {"Tanc": (120, 150, 190), "Atacant": (214, 96, 80), "Tirador": (130, 196, 110), "Control": (140, 210, 240),
            "Suport": (236, 150, 200), "Salvatge": (190, 150, 230)}


def draw_role(cx, cy, role, s=8):
    """Icona petita del rol: escut (tanc), espasa (atacant), diana (tirador), floc (control), creu (suport)."""
    col = ROLE_COL.get(role, (200, 200, 200))
    pygame.draw.circle(screen, C_BORDER, (cx, cy), s + 3)
    pygame.draw.circle(screen, (40, 32, 26), (cx, cy), s + 2)
    if role == "Tanc":
        pts = [(cx - s * 0.7, cy - s * 0.7), (cx + s * 0.7, cy - s * 0.7), (cx + s * 0.7, cy), (cx, cy + s * 0.85), (cx - s * 0.7, cy)]
        pygame.draw.polygon(screen, col, pts)
    elif role == "Atacant":
        pygame.draw.line(screen, col, (cx - s * 0.6, cy + s * 0.6), (cx + s * 0.6, cy - s * 0.6), 3)
        pygame.draw.line(screen, col, (cx - s * 0.6, cy), (cx, cy + s * 0.6), 2)
    elif role == "Tirador":
        pygame.draw.circle(screen, col, (cx, cy), int(s * 0.75), 2)
        pygame.draw.circle(screen, col, (cx, cy), 2)
    elif role == "Control":
        for a in (0, 60, 120):
            dx, dy = math.cos(math.radians(a)) * s * 0.75, math.sin(math.radians(a)) * s * 0.75
            pygame.draw.line(screen, col, (cx - dx, cy - dy), (cx + dx, cy + dy), 2)
    else:
        pygame.draw.rect(screen, col, (cx - 2, cy - s * 0.65, 4, s * 1.3))
        pygame.draw.rect(screen, col, (cx - s * 0.65, cy - 2, s * 1.3, 4))


def draw_stall(cx, cy, s):
    """Parada de mercat amb tenda de ratlles (símbol de la botiga)."""
    for k in range(6):
        col = (206, 70, 56) if k % 2 == 0 else (244, 232, 200)
        x0 = cx - s * 0.9 + k * s * 0.3
        pygame.draw.polygon(screen, col, [(x0, cy - s * 0.1), (x0 + s * 0.3, cy - s * 0.1), (x0 + s * 0.34, cy - s * 0.55),
                                          (x0 - s * 0.04, cy - s * 0.55)])
        pygame.draw.circle(screen, col, (int(x0 + s * 0.15), int(cy - s * 0.1)), int(s * 0.15))
    pygame.draw.rect(screen, C_BORDER, (cx - s * 0.9, cy - s * 0.56, s * 1.8, s * 0.46), 1)
    pygame.draw.rect(screen, (150, 98, 54), (cx - s * 0.8, cy + s * 0.15, s * 1.6, s * 0.55))
    pygame.draw.rect(screen, C_BORDER, (cx - s * 0.8, cy + s * 0.15, s * 1.6, s * 0.55), 1)
    pygame.draw.line(screen, (200, 150, 80), (cx - s * 0.8, cy + s * 0.3), (cx + s * 0.8, cy + s * 0.3), 1)
    pygame.draw.circle(screen, (240, 200, 70), (int(cx), int(cy + s * 0.05)), int(s * 0.2))
    pygame.draw.circle(screen, (150, 110, 20), (int(cx), int(cy + s * 0.05)), int(s * 0.2), 1)


def draw_stinger(tipx, tipy, length=130):
    """Agulla (fibló) que pica la bola."""
    pygame.draw.polygon(screen, (40, 26, 16), [(tipx, tipy), (tipx + length, tipy - 8), (tipx + length, tipy + 8)])
    pygame.draw.line(screen, (150, 120, 90), (tipx + 6, tipy - 1), (tipx + length, tipy - 6), 2)
    pygame.draw.rect(screen, (214, 170, 60), (tipx + length, tipy - 12, 16, 24))
    pygame.draw.rect(screen, C_BORDER, (tipx + length, tipy - 12, 16, 24), 2)


def draw_transition(style, color, p, label=None):
    """p de 0 a 1: cobreix la pantalla fins a la meitat i la descobreix."""
    a = 1 - abs(2 * p - 1)
    if style == "fade":
        s = pygame.Surface((W, H))
        s.fill(color)
        s.set_alpha(int(255 * min(1.0, a * 1.5)))
        screen.blit(s, (0, 0))
    elif style in ("wipe_r", "wipe_l"):
        if p < 0.5:
            w = int(W * 2 * p)
            x = 0 if style == "wipe_r" else W - w
        else:
            w = int(W * (2 - 2 * p))
            x = W - w if style == "wipe_r" else 0
        pygame.draw.rect(screen, color, (x, 0, w, H))
        edge = x + w - 10 if (style == "wipe_r") == (p < 0.5) else x
        pygame.draw.rect(screen, _mix(color, (255, 255, 255), 0.35), (edge, 0, 10, H))
    elif style == "hex":
        r = 44
        for row in range(-1, int(H / (r * 1.5)) + 2):
            for col in range(-1, int(W / (r * 1.75)) + 2):
                x = col * r * 1.75 + (r * 0.875 if row % 2 else 0)
                y = row * r * 1.5
                sc = max(0.0, min(1.0, a * 1.7 - (x / W) * 0.7))
                if sc <= 0:
                    continue
                pts = [(x + r * 1.06 * sc * math.cos(math.radians(60 * k + 30)),
                        y + r * 1.06 * sc * math.sin(math.radians(60 * k + 30))) for k in range(6)]
                pygame.draw.polygon(screen, color if (row + col) % 2 else _mix(color, (0, 0, 0), 0.18), pts)
    elif style == "iris":
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill(color + (255,))
        hole = int((1 - a) * math.hypot(W, H) / 2)
        if hole > 0:
            pygame.draw.circle(s, (0, 0, 0, 0), (W // 2, H // 2), hole)
        screen.blit(s, (0, 0))
    else:  # drip: mel que regalima
        for i in range(0, W + 40, 40):
            k = ((i * 37) % 100) / 100.0
            ln = int(H * min(1.0, max(0.0, a * 1.6 - k * 0.55)))
            if ln <= 0:
                continue
            pygame.draw.rect(screen, color, (i - 20, 0, 41, ln))
            pygame.draw.circle(screen, color, (i, ln), 20)
            pygame.draw.circle(screen, _mix(color, (255, 255, 255), 0.4), (i - 7, max(0, ln - 6)), 5)
    if label and a > 0.75:
        txt(label, W // 2, H // 2, FONT_B, (255, 246, 220), center=True)


# ------------------------------------------------------------ PANTALLES I DIBUIX
def wrap_text(text, font, maxw):
    text=loc.tr(text)
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if cur and font.size(trial)[0] > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


class GameUI:
    # =================================================== BOTONS I CONTENIDORS
    def btn(self, rect, action, enabled=True):
        self.hits.append((rect, action, enabled))

    def ui_button(self, r, label, action, enabled=True, font=None, kind="normal"):
        """kind="primary": l'acció principal de la pantalla (verd). Gris = no es pot fer ara."""
        font = font or FONT_M
        hov = enabled and r.collidepoint(pygame.mouse.get_pos())
        if not enabled:
            col, tcol = C_BTN_OFF, (126, 114, 100)
        elif kind == "primary":
            col, tcol = (C_PRI_HOVER if hov else C_PRI), (252, 250, 236)
        elif kind == "danger":
            col, tcol = ((196, 84, 70) if hov else (166, 62, 52)), (252, 250, 236)
        else:
            col, tcol = (C_BTN_HOVER if hov else C_BTN), C_DARK
        button(r, col)
        txt_fit(label,r.centerx,r.centery,max(8,r.w-10),(font,FONT_S),tcol,center=True,shadow=(enabled and kind in ("primary","danger")))
        self.btn(r, action, enabled)

    def tab_button(self, r, label, action, selected, font=None):
        """Pestanya: la triada ben il·luminada i unida al contingut; les altres, fosques però clicables."""
        font = font or FONT
        if selected:
            button(r, C_BTN_HOVER)
            pygame.draw.rect(screen, (252, 236, 180), r, 2)
            pygame.draw.rect(screen, (252, 236, 180), (r.x + 8, r.bottom + 3, r.w - 16, 3))
            txt(label, r.centerx, r.centery, font, C_DARK, center=True, shadow=False)
        else:
            hov = r.collidepoint(pygame.mouse.get_pos())
            button(r, _mix(C_TAB_OFF, C_BTN, 0.35) if hov else C_TAB_OFF)
            txt(label, r.centerx, r.centery, font, (226, 206, 160), center=True, shadow=False)
            self.btn(r, action, True)

    def card(self, r, rarity=None, hl=False):
        pygame.draw.rect(screen, C_BORDER, r.inflate(4, 4))
        pygame.draw.rect(screen, C_CARD, r)
        col = RAR_COL[rarity] if rarity else (90, 80, 70)
        pygame.draw.rect(screen, (240, 220, 140) if hl else col, r, 2)
        if rarity:
            rar_icon(r.right - 13, r.y + 13, rarity)

    def hexbg(self, theme):
        if theme not in self.hex_cache:
            self.hex_cache[theme] = make_hex_bg(theme)
        return self.hex_cache[theme]

    def chrome(self, title, back=True, theme="base", back_to="base"):
        th = THEMES.get(theme, THEMES["base"])
        screen.blit(self.hexbg(theme), (0, 0))
        bc = th["bar"]
        lt, dk = _mix(bc, (255, 255, 255), 0.25), _mix(bc, (0, 0, 0), 0.45)
        for y0 in (0, H - 48):
            pygame.draw.rect(screen, bc, (0, y0, W, 48))
        pygame.draw.rect(screen, lt, (0, 0, W, 3))
        pygame.draw.rect(screen, dk, (0, 45, W, 3))
        pygame.draw.rect(screen, lt, (0, H - 48, W, 3))
        title=hive_ui.header(self,globals(),title)
        txt_fit(title,16,9,310 if self.state in ("stages","conquest","chronicles","equip","relics","laboratory") else 740,(FONT_M,FONT),C_TXT)
        # les dues divises, juntes a dalt
        pygame.draw.rect(screen, dk, (W - 134, 8, 124, 32))
        screen.blit(fit(IMG["proj_pollen"], 32, 32), (W - 132, 8))
        txt(f"{self.sv['pollen']}", W - 18, 12, FONT_M, C_GOLD, right=True)
        pygame.draw.rect(screen, dk, (W - 306, 8, 164, 32))
        screen.blit(IMG["icon_honey"], (W - 304, 8))
        txt(f"{self.sv['mel']}", W - 150, 12, FONT_M, C_GOLD, right=True)
        for k, f in enumerate(self.ui_floats[-3:]):
            a = min(1.0, f[1] / 0.6)
            txt(f[0], W - 12, 52 + (1 - a) * -6 + k * 22, FONT, (min(255, int(250 * a + 40)), min(255, int(236 * a + 30)), min(255, int(150 * a + 20))), right=True)
        if back:
            target=hive_ui.PARENT.get(self.state,back_to) if back_to=="base" else back_to
            self.ui_button(pygame.Rect(8,H-45,80,42),"<",lambda:self.go(target),font=FONT_B)
        if self.state in ("base","capsules","legends","laboratory","living_hive"):
            self.draw_fragment_count()
        if self.toast[1] > 0:
            txt_fit(self.toast[0],W//2,H-24,440,(FONT,FONT_S),(250,236,180),center=True)

    def icon_button(self, r, fn, action, badge=0, enabled=True):
        hov = enabled and r.collidepoint(pygame.mouse.get_pos())
        button(r, (C_BTN_HOVER if hov else C_BTN) if enabled else C_BTN_OFF)
        fn(r.centerx, r.centery)
        if badge:
            pygame.draw.circle(screen, C_RED, (r.right - 4, r.y + 4), 11)
            txt(str(badge) if badge < 10 else "!", r.right - 4, r.y + 4, FONT_S, (255, 255, 255), center=True, shadow=False)
        self.btn(r, action, enabled)

    def page_ctl(self, attr, pages):
        cur = max(0, min(getattr(self, attr), pages - 1))
        setattr(self, attr, cur)
        if pages > 1:
            self.ui_button(pygame.Rect(96, H - 45, 58, 42), "<", lambda: setattr(self, attr, cur - 1), cur > 0, FONT_B)
            txt(f"{cur + 1}/{pages}", 172, H - 24, FONT, C_TXT, center=True)
            self.ui_button(pygame.Rect(200, H - 45, 58, 42), ">", lambda: setattr(self, attr, cur + 1), cur < pages - 1,
                           FONT_B)
        return cur

    # =================================================== BATALLA
    def draw_boss(self):
        frames = IMG["base_queen_%d" % self.phase]
        img = frames[SEQ[int(self.anim * 5) % 4] % len(frames)]
        pulse = 1.0 + 0.025 * math.sin(self.anim * 3.0) + (0.012 * math.sin(self.anim * 17) if self.phase >= 1 else 0.0)
        q = int(round(pulse * 100))
        key = (self.phase, id(img), q)
        sc = self.boss_cache.get(key)
        if sc is None:
            sc = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * q / 100)), max(1, int(img.get_height() * q / 100))))
            if len(self.boss_cache) > 80:
                self.boss_cache.clear()
            self.boss_cache[key] = sc
        shk = 0.0
        if any(m["kind"] == "sting" for m in self.haz):
            shk += random.uniform(-3, 3)                      # s'enfurisma abans de picar
        if self.phase >= 2:
            shk += random.uniform(-2, 2)
        cx = W - 420 + 24 + img.get_width() // 2
        cy = 6 + img.get_height() // 2 + math.sin(self.anim * 2) * 4
        pl = 0.5 + 0.5 * math.sin(self.anim * 3)
        self._glow(cx, cy, 230, (255, 60, 40) if self.phase >= 1 else (255, 170, 60), 24 + 20 * pl + 14 * self.phase)
        rect = sc.get_rect(center=(cx + shk, cy))
        screen.blit(sc, rect)
        flap = abs(math.sin(self.anim * (22 + 6 * self.phase)))
        for sgn in (-1, 1):
            wing = pygame.Surface((130, 70), pygame.SRCALPHA)
            pygame.draw.ellipse(wing, (235, 225, 255, 72), (0, 0, 130, int(22 + 40 * flap)))
            screen.blit(wing, (int(rect.centerx + sgn * 46 - 65), int(rect.y + rect.h * 0.12)))
        for k in range(10 + 6 * self.phase):
            x_, y_, ph_, sp_ = self.amb[k % len(self.amb)]
            py = (rect.bottom - ((self.anim * 50 * sp_ + y_) % (rect.h * 0.9)))
            fade = max(0.0, min(1.0, (py - rect.y) / 120.0))
            pygame.draw.rect(screen, (int(255 * fade), int(90 * fade), int(40 * fade)),
                             (int(rect.x + 20 + (x_ * 0.3 + 14 * math.sin(self.anim + ph_)) % max(1, rect.w - 40)), int(py), 3, 3))

    def draw_bases(self):
        b = self.cat_base
        img = self.hive_img()
        hx, hy = b.x - img.get_width() // 2, GROUND + 28 - img.get_height()
        if self.expl and self.expl["t"] > 0.45:                    # el rusc rebenta en bocins
            et_ = self.expl["t"] - 0.45
            for k in range(18):
                ang = -math.pi * (0.1 + 0.8 * ((k * 37) % 100) / 100.0)
                spd = 160 + (k * 53) % 300
                px = b.x + math.cos(ang) * spd * et_
                py = GROUND - 30 + math.sin(ang) * spd * et_ + 520 * et_ * et_
                pygame.draw.polygon(screen, (196, 150, 80) if k % 2 else (120, 80, 40),
                                    [(px, py), (px + 16, py + 6), (px + 6, py + 16)])
            return_early = True
        else:
            return_early = False
        if not return_early:
            screen.blit(img, (hx, hy))
        # canó del rusc (retrocedeix quan dispara)
        k = max(0.0, self.kick) / 0.4
        rec = int(12 * math.sin(k * math.pi / 2)) if k > 0 else 0
        if not return_early:
            screen.blit(IMG["hive_cannon"], (hx + 46 - rec // 3, hy - 38 + rec // 2))
        mx, my = self.muzzle()
        if self.cannon >= self.cannon_time and self.kick <= 0:
            pl = 0.5 + 0.5 * math.sin(self.anim * 8)
            g_ = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(g_, (255, 224, 120, int(60 + 90 * pl)), (20, 20), 12 + int(5 * pl))
            screen.blit(g_, (mx - 20, my - 20))
        bar(b.x, hy - 18, 90, 10, b.hp / b.max)
        txt(f"{int(b.hp)}/{int(b.max)}", b.x, hy - 30, FONT_S, center=True)

        e = self.enemy_base
        if self.stage.get("survival"):
            img = IMG[self.stage["base"]]
            screen.blit(img, img.get_rect(midbottom=(e.x, GROUND + self.stage["base_off"])))
            tm = int(self.time)
            txt("SUPERVIVÈNCIA  %d:%02d" % (tm // 60, tm % 60), e.x - 20, GROUND + self.stage["base_off"] - img.get_height() - 30,
                FONT, (250, 200, 130), center=True)
        elif self.stage["boss"]:
            self.draw_boss()
            bar(W // 2, 14, 460, 14, e.hp / e.max, C_RED)
            for fr_ in (0.33, 0.66):
                pygame.draw.rect(screen, (0, 0, 0), (W // 2 - 230 + 460 * fr_, 12, 2, 18))
            txt(f"LA VESPA REINA   {int(e.hp)}/{int(e.max)}", W // 2, 42, FONT, center=True)
        else:
            img = IMG[self.stage["base"]]
            screen.blit(img, img.get_rect(midbottom=(e.x, GROUND + self.stage["base_off"])))
            top = GROUND + self.stage["base_off"] - img.get_height()
            if self.stage.get("defense") or self.stage.get("hunt_goal"):
                txt(expansion.L("Inaccessible","Inaccessible"),e.x,top-24,FONT_S,C_GOLD,center=True)
            else:
                bar(e.x, top - 18, 90, 10, e.hp / e.max, C_RED)
                txt(f"{int(e.hp)}/{int(e.max)}", e.x, top - 30, FONT_S, center=True)

    def draw_tooltip(self, d, r):
        lv = self.sv["owned"].get(d["key"], 1)
        stats = evolution.permanent(d,lv,self.sv,MUTATIONS,EVO_MULT)
        spec = evolution.BRANCHES.get(d["key"],{}).get(stats.get("branch"),{})
        lines = [f"{d['name']}  Nv{lv}" + (" · "+spec["name"] if spec else ""),
                 f"PV {int(stats['hp'])}  ATQ {int(stats['atk'])}  Rang {int(stats['range'])}  Cost {d['cost']}",
                 f"{d['role']}" + (" - toca els voladors" if d["air"] else "") + "  |  " + STYLE_NAME[d["style"]]]
        lines += wrap_text(spec.get("skill",d["desc"]),FONT_S,min(440,W-32))
        if spec:lines += wrap_text(spec["limit"],FONT_S,min(440,W-32))
        w = 16 + max(FONT_S.size(ln)[0] for ln in lines)
        h = 10 + 18 * len(lines)
        x = max(4, min(W - w - 4, r.x))
        y = r.y - h - 6
        pygame.draw.rect(screen, C_BORDER, (x - 2, y - 2, w + 4, h + 4))
        pygame.draw.rect(screen, (40, 34, 30), (x, y, w, h))
        for i, ln in enumerate(lines):
            txt(ln, x + 8, y + 6 + i * 18, FONT_S, C_GOLD if i == 0 else C_TXT, shadow=False)

    def unit_slot(self, r, icon, key, cost, cd, cd_frac, hov, base=C_BTN, money=None):
        """Botó d'abella a la batalla. Tres estats que es distingeixen d'un cop d'ull:
        a punt (color ple) / falten diners (apagat, preu en vermell) / recarregant (es buida de dalt a baix)."""
        afford = (self.money if money is None else money) >= cost
        ready = cd <= 0 and afford
        col = (_mix(base, (255, 255, 255), 0.18) if hov else base) if ready else _mix(base, (40, 30, 20), 0.45)
        button(r, col)
        screen.blit(icon, icon.get_rect(center=(r.centerx, r.y + 32)))
        if cd > 0:
            h = int(r.h * min(1.0, cd_frac))
            sf = pygame.Surface((r.w, max(1, h)), pygame.SRCALPHA)
            sf.fill((16, 10, 4, 150))
            screen.blit(sf, (r.x, r.y))
            pygame.draw.rect(screen, (250, 236, 180), (r.x, r.y + h - 1, r.w, 2))      # vora que baixa
        # tecla, a dalt a l'esquerra
        kb = pygame.Rect(r.x + 3, r.y + 3, 20, 17)
        pygame.draw.rect(screen, (38, 26, 14), kb, border_radius=4)
        txt(key, kb.centerx, kb.centery, FONT_S, (236, 222, 190), center=True, shadow=False)
        if cd > 0:                                   # segons que falten, a dalt a la dreta (no tapa l'abella)
            cb = pygame.Rect(r.right - 27, r.y + 3, 24, 17)
            pygame.draw.rect(screen, (38, 26, 14), cb, border_radius=4)
            txt(str(int(cd) + 1), cb.centerx, cb.centery, FONT_S, (250, 236, 180), center=True, shadow=False)
        # preu en una pastilla fosca: groc si el pots pagar, vermell si no
        pill = pygame.Rect(r.x + 10, r.y + 58, r.w - 20, 21)
        pygame.draw.rect(screen, (38, 26, 14), pill, border_radius=8)
        txt(str(cost), pill.centerx, pill.centery, FONT, (250, 218, 120) if afford else (255, 110, 90), center=True, shadow=False)

    def draw_battle_ui(self):
        screen.blit(IMG["ui_panel"], (0, UI_Y))
        screen.blit(IMG["icon_honey"], (10, 6))
        txt(f"{int(self.money)} / {int(self.max_money)}", 50, 8, FONT_M, C_GOLD)
        txt(f"+{self.income:.0f}/s", 50 + FONT_M.size(f"{int(self.money)} / {int(self.max_money)}")[0] + 12, 12, FONT_S, (176, 214, 150))
        txt_fit(self.stage["name"],W-12,10,290,(FONT,FONT_S),C_TXT,right=True)
        full_ = len(self.cats) >= self.bee_cap()
        txt("Abelles: %d/%d" % (len(self.cats), self.bee_cap()), 262, 45, FONT_S, (250, 120, 100) if full_ else (176, 214, 150))
        # velocitat i pausa
        if self.stage.get("survival"):
            if self.surv_guardian is not None:
                boss = self.surv_guardian
                name=boss.d["name"];phases=guardians.SPECS[boss.guardian_key]["phases"]
                txt_fit(f"{name} · Fase {self.surv_guardian_phase}/{phases}",W//2+45,49,390,(FONT_S,),C_GOLD,center=True)
                bar(W // 2 + 45, 67, 380, 14, max(0, boss.hp) / boss.max, C_RED)
                txt(f"{max(0, int(boss.hp)):,} / {int(boss.max):,}", W // 2 + 45, 74, FONT_S, C_TXT, center=True)
            else:
                left = max(0,int(self.surv_next_guardian-self.time+0.999))
                txt_fit(f"{guardians.SPECS[guardians.next_key(self.surv_guardians)]['name']} en {left//60}:{left%60:02d}",W//2+45,54,390,(FONT_S,),C_GOLD,center=True)
                if self.surv_guardians:txt(expansion.L("Nivell d’amenaça ","Threat level ")+str(self.surv_guardians+1),W//2+45,72,FONT_S,C_RED,center=True)
            for speed, r in enumerate(self.btn_surv_speeds, 1):
                active = speed == self.speed
                button(r, C_PRI if active else C_BTN)
                if active:
                    pygame.draw.rect(screen, (255, 222, 125), r, 2)
                txt(f"x{speed}", r.centerx, r.centery, FONT_S, (252, 250, 236) if active else C_DARK, center=True, shadow=False)
            controls = ((self.btn_pause, "II"),)
        else:
            controls = ((self.btn_speed, f"x{self.speed}"), (self.btn_pause, "II"))
        for r, label in controls:
            button(r, C_BTN)
            txt(label, r.centerx, r.centery, FONT, C_DARK, center=True, shadow=False)
        for i, (r, lab, tot) in enumerate(((self.btn_abil[0], "[Q] Eixam", self.swarm_cd()), (self.btn_abil[1], "[E] Cura", self.heal_cd()))):
            cd = self.abil_cd[i]
            button(r, C_BTN if cd <= 0 else C_BTN_OFF)
            if cd > 0:
                sf = pygame.Surface((int(r.w * cd / tot) + 1, r.h), pygame.SRCALPHA)
                sf.fill((16, 10, 4, 150))
                screen.blit(sf, (r.x, r.y))
            txt(lab if cd <= 0 else f"{lab[4:]} {int(cd) + 1}s", r.centerx, r.centery, FONT_S, C_DARK if cd <= 0 else C_TXT, center=True, shadow=False)
        nxt = self.next_event()
        if self.stage["boss"] and self.phase < 2:
            pass
        elif nxt and nxt[0] <= 25:
            txt(f"Proper: {nxt[1]}  ({int(nxt[0])} s)", W // 2, 44, FONT_S, (250, 200, 130), center=True)
        mp = pygame.mouse.get_pos()
        tip = None
        for i, d in enumerate(self.deck):
            r = self.btn_units[i]
            hov = r.collidepoint(mp)
            bd = expansion.enhance(self.sv,evolution.permanent(d,self.sv["owned"].get(d["key"],1),self.sv,MUTATIONS,EVO_MULT))
            total_cd = bd["cd"] * (1 - 0.03 * self.hive_lv("cdr")) * self.wallet_cd() * (1-self.skin_bonus("bee_cd")) * (1-self.relic_bonus("cd"))
            icon=evolution_art.icon(IMG,self.sv,d["key"])
            if bd.get("legend_power"):icon=legend_art.frame(icon,d["key"],bd.get("legend_path",-1))
            self.unit_slot(r, fit(icon, 72, 40), str(i + 1), self.bee_price(d), self.cds[i],
                           self.cds[i] / max(0.01, total_cd), hov)
            if bd.get("branch"):
                col=evolution.BRANCHES[d["key"]][bd["branch"]]["color"]
                pygame.draw.line(screen,col,(r.x+24,r.y+4),(r.right-8,r.y+4),3)
            if bd.get("legend_power"):
                pygame.draw.rect(screen,RAR_COL["mythic"],r,2,border_radius=5)
                rar_icon(r.right-12,r.y+12,"mythic",5)
            if hov:
                tip = (d, r)
        wd = self.wild
        if wd:
            r = self.btn_wild
            sp = wd.get("sprite", wd["id"])
            frames_ = IMG.get("tamed_" + sp) or IMG["enemy_" + sp]
            self.unit_slot(r, fit(frames_[0], 72, 44), "7", wd["cost"], self.wild_cd, self.wild_cd / max(0.01, wd["cd"]),
                           r.collidepoint(mp), base=(150, 110, 190))
        r = self.btn_wallet
        maxed = self.wallet >= WALLET_MAX
        can = not maxed and self.money >= self.wallet_cost
        hov = r.collidepoint(mp)
        button(r, (_mix(C_BTN, (255, 255, 255), 0.18) if hov else C_BTN) if can else _mix(C_BTN, (40, 30, 20), 0.45))
        kb = pygame.Rect(r.x + 3, r.y + 3, 20, 17)
        pygame.draw.rect(screen, (38, 26, 14), kb, border_radius=4)
        txt("W", kb.centerx, kb.centery, FONT_S, (236, 222, 190), center=True, shadow=False)
        txt("Rusc", r.centerx + 8, r.y + 12, FONT_S, C_DARK, center=True, shadow=False)
        txt(f"Nivell {self.wallet}", r.centerx, r.y + 36, FONT, C_DARK, center=True, shadow=False)
        pill = pygame.Rect(r.x + 10, r.y + 58, r.w - 20, 21)
        pygame.draw.rect(screen, (38, 26, 14), pill, border_radius=8)
        txt("MÀXIM" if maxed else f"{self.wallet_cost}", pill.centerx, pill.centery, FONT,
            (176, 214, 150) if maxed else ((250, 218, 120) if can else (255, 110, 90)), center=True, shadow=False)
        r = self.btn_cannon
        ready = self.cannon >= self.cannon_time
        button(r, (176, 100, 60) if ready else (92, 62, 50))
        ic = fit(IMG["hive_cannon"], 60, 42)
        screen.blit(ic, (r.x + 6, r.y + 22))
        txt("[ESPAI]", r.x + 68, r.y + 10, FONT_S, C_TXT)
        txt("PREPARAT!" if ready else f"{int(self.cannon / self.cannon_time * 100)}%", r.x + 70, r.y + 44, FONT, C_TXT)
        pygame.draw.rect(screen, (30, 18, 8), (r.x + 8, r.bottom - 12, r.w - 16, 6))
        pygame.draw.rect(screen, C_GOLD, (r.x + 8, r.bottom - 12, (r.w - 16) * self.cannon / self.cannon_time, 6))
        # No bee deployment hover card: keep the battlefield visible on touch and desktop.
        if self.btn_wallet.collidepoint(mp) and not self.paused and self.state == "play":
            w = self.wallet
            lines = [f"Moneder nivell {w}/{WALLET_MAX}", f"Ingressos: {self.income:.0f}/s   Màxim: {int(self.max_money)}",
                     f"Recàrrega de les abelles: -{3 * (w - 1)}%   Botí: +{4 * (w - 1)}%",
                     "Següent nivell: +6/s, +150 màxim, -3% recàrrega, +4% botí" if w < WALLET_MAX else "Nivell màxim"]
            tw = 16 + max(FONT_S.size(ln)[0] for ln in lines)
            th = 10 + 18 * len(lines)
            r = self.btn_wallet
            x, y = max(4, min(W - tw - 4, r.x - tw // 2)), r.y - th - 6
            pygame.draw.rect(screen, C_BORDER, (x - 2, y - 2, tw + 4, th + 4))
            pygame.draw.rect(screen, (40, 34, 30), (x, y, tw, th))
            for i, ln in enumerate(lines):
                txt(ln, x + 8, y + 6 + i * 18, FONT_S, C_GOLD if i == 0 else C_TXT, shadow=False)

    def draw_world_bg(self):
        nm, t = self.stage["bg"], self.anim
        screen.blit(IMG[nm + "_sky"], (0, 0))
        amb = self.stage["amb"]
        if amb == "stars":
            for x, y, ph, sp in self.amb:
                if y < 300 and math.sin(t * sp * 2 + ph) > 0.5:
                    pygame.draw.rect(screen, (255, 255, 255), (int(x), int(y * 0.75), 2, 2))
        if self.stage["clouds"]:
            for i in range(3):
                screen.blit(IMG["cloud_%d" % i], (((t * (6 + i * 4) + i * 420) % (W + 380)) - 190, 26 + i * 46))
        screen.blit(IMG[nm + "_mid"], (0, 0))
        screen.blit(IMG[nm + "_ground"], (0, 0))
        if amb == "pollen":
            for x, y, ph, sp in self.amb:
                pygame.draw.rect(screen, (244, 232, 160),
                                 (int((x + t * 10 * sp) % W), int(250 + y % 170 + 8 * math.sin(t * sp + ph)), 2, 2))
        elif amb == "fireflies":
            for x, y, ph, sp in self.amb[:16]:
                a = (math.sin(t * 2 * sp + ph) + 1) / 2
                col = (int(240 * a), int(226 * a), int(110 * a))
                px, py = int(x + 40 * math.sin(t * 0.4 * sp + ph)), int(230 + y % 180 + 14 * math.sin(t * 0.7 * sp + ph * 2))
                pygame.draw.rect(screen, col, (px, py, 3, 3))
                pygame.draw.rect(screen, (int(col[0] * 0.4), int(col[1] * 0.4), int(col[2] * 0.4)), (px - 1, py - 1, 5, 5), 1)
        elif amb == "snow":
            for x, y, ph, sp in self.amb[:34]:
                px = (x + 14 * math.sin(t * 0.6 + ph)) % W
                py = (y * 1.1 + t * 38 * sp) % UI_Y
                pygame.draw.rect(screen, (240, 246, 252), (int(px), int(py), 2, 2))
        elif amb == "spores":
            for x, y, ph, sp in self.amb[:22]:
                a = (math.sin(t * sp + ph) + 1) / 2
                col = (int(176 * a), int(130 * a), int(232 * a))
                py = 60 + (y - t * 14 * sp) % 340
                pygame.draw.rect(screen, col, (int(x + 12 * math.sin(t * 0.5 + ph)), int(py), 3, 3))
        elif amb == "embers":
            for x, y, ph, sp in self.amb[:26]:
                py = 430 - ((t * 36 * sp + y) % 380)
                a = max(0.0, min(1.0, (py - 40) / 200))
                col = (int(255 * a), int(150 * a), int(60 * a))
                pygame.draw.rect(screen, col, (int(x + 16 * math.sin(t * 0.7 + ph)), int(py), 2, 2))
        elif amb == "rain":
            for x, y, ph, sp in self.amb[:34]:
                for k in range(2):
                    px = (x + k * 470 - t * 160 * sp) % W
                    py = (y * 1.2 + t * 520 * sp + k * 200) % UI_Y
                    pygame.draw.line(screen, (150, 168, 200), (px, py), (px - 4, py + 11))
        elif amb == "dust":
            for x, y, ph, sp in self.amb[:18]:
                pygame.draw.rect(screen, (222, 196, 154), (int((x + t * 70 * sp) % W), int(360 + y % 60), 3, 1))

    def draw_weather(self):
        w = self.weather
        if not w or self.headless:
            return
        a = self.anim
        if w["kind"] in ("rain", "storm"):
            ov = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
            ov.fill((30, 40, 70, 70 if w["kind"] == "rain" else 110))
            screen.blit(ov, (0, 0))
            for x, y, ph, sp in self.amb[:34]:
                for k in range(2):
                    px = (x + k * 470 - a * 140 * sp) % W
                    py = (y * 1.2 + a * 560 * sp + k * 200) % UI_Y
                    pygame.draw.line(screen, (170, 190, 230), (px, py), (px - 4, py + 12))
            if w["kind"] == "storm" and (a % 6.0) < 0.15 and self.sv["opts"].get("flashes", True):
                fl = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
                fl.fill((255, 255, 255, 90))
                screen.blit(fl, (0, 0))
        else:
            for k in range(7):
                fog = pygame.Surface((420, 130), pygame.SRCALPHA)
                pygame.draw.ellipse(fog, (225, 230, 236, 60), (0, 0, 420, 130))
                screen.blit(fog, (int((k * 190 + a * 22) % (W + 420)) - 420, 220 + (k * 37) % 150))
        lab = {"rain": "Pluja: " + ("abelles" if w["side"] == 0 else "enemics") + " -30% de velocitat", "storm": "Tempesta: llamps i pluja",
               "fog": "Boira: menys abast a distància"}[w["kind"]]
        txt("%s (%d s)" % (lab, max(0, int(w["dur"] - w["t"]))), W // 2, 80, FONT_S, (190, 210, 250), center=True)

    def draw_night(self):
        if not self.night_allowed():
            return
        n = 0.0 if self.headless else night_amount(self.time)
        if self.stage.get("night") and not self.headless:
            n = max(n, 0.9)
        if n <= 0.01:
            return
        ov = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
        ov.fill((6, 10, 46, int(150 * n)))
        screen.blit(ov, (0, 0))
        if n > 0.3:
            for x, y, ph, sp in self.amb[:26]:
                if y * 0.6 < 200:
                    c = int(255 * n * (0.5 + 0.5 * math.sin(self.anim * sp * 2 + ph)))
                    pygame.draw.rect(screen, (c, c, min(255, c + 30)), (int(x), int(y * 0.6), 2, 2))
            moon = pygame.Surface((120, 120), pygame.SRCALPHA)
            pygame.draw.circle(moon, (240, 240, 214, int(60 * n)), (60, 60), 56)
            pygame.draw.circle(moon, (240, 240, 214, int(230 * n)), (60, 60), 24)
            pygame.draw.circle(moon, (200, 200, 180, int(160 * n)), (52, 54), 5)
            pygame.draw.circle(moon, (200, 200, 180, int(160 * n)), (68, 66), 4)
            screen.blit(moon, (820, 20))

    def draw_play(self):
        self.draw_world_bg()
        self.draw_bases()
        if self.stage.get("defense"):
            remaining=max(0,math.ceil(self.stage["defense"]-self.time))
            lab=expansion.L("Caça: ","Hunt: ")+str(self.kills)+"/"+str(self.stage["hunt_goal"])+" · " if self.stage.get("hunt_goal") else expansion.L("Defensa: ","Defense: ")
            txt(lab+str(remaining)+" s",W//2,72,FONT_M,C_GOLD,center=True)
        elif self.stage.get("hunt_goal"):
            txt(expansion.L("Objectiu: ","Objective: ")+str(self.kills)+"/"+str(self.stage["hunt_goal"]),W//2,72,FONT_M,C_GOLD,center=True)
        for u in sorted(self.cats + self.enemies, key=lambda u: u.y):
            u.draw(self)
            empire_fx.status(self,u,globals())
            if self.stage.get("empire_level")==33 and u.d.get("id")=="empire_spore" and self.time%8<3:
                pygame.draw.ellipse(screen,(91,220,220),(int(u.x-u.r),int(u.y-4),u.r*2,9),2)
            if getattr(u,"empire_factory_until",0)>self.time:
                pygame.draw.ellipse(screen,(240,124,186),(int(u.x-u.r),int(u.y-4),u.r*2,9),2)
        for s in self.shots:
            t = s["t"] / s["dur"]
            x = s["x0"] + (s["x1"] - s["x0"]) * t
            y = s["y0"] + (s["y1"] - s["y0"]) * t - math.sin(t * math.pi) * 18
            screen.blit(s["img"], s["img"].get_rect(center=(x, y)))
        for dd in self.dying:
            if dd.get("titan"):
                titan_art.draw_death(dd,self,globals());continue
            if dd.get("guardian"):
                guardian_art.draw_death(dd,self,globals());continue
            im = pygame.transform.rotate(dd["img"], dd["rot"])
            im.set_alpha(max(0, int(255 * (1 - dd["t"] / 0.75))))
            screen.blit(im, im.get_rect(center=(dd["x"], dd["y"])))
        if self.expl:
            et = self.expl["t"]
            ox, oy = self.expl["x"], self.expl["y"] - 30
            for k in range(5):
                rr = int((et * 1.5 - k * 0.16) * 1200)
                if rr > 0:
                    pygame.draw.circle(screen, (255, max(40, 220 - k * 45), max(20, 90 - k * 18)), (int(ox), int(oy)), rr, max(2, 16 - k * 2))
            self._glow(ox, oy, 260 + et * 500, (255, 170, 60), 140 * max(0.0, 1 - et / 2.0))
            for k in range(140):
                ang = k * 0.2
                sp_ = 200 + (k * 37) % 700
                px = ox + math.cos(ang) * sp_ * et
                py = oy + math.sin(ang) * sp_ * et * 0.7 + 380 * et * et
                pygame.draw.circle(screen, ((255, 230, 120), (255, 140, 50), (250, 250, 240))[k % 3], (int(px), int(py)), max(1, int(7 * max(0.0, 1 - et / 2.2))))
            fl = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
            fl.fill((255, 250, 235, int(255 * max(0.0, 1 - et / 1.0))))
            screen.blit(fl, (0, 0))
        if self.shield_fx > 0:
            sf_ = self.shield_fx
            hx_, hy_ = CAT_BASE_X, GROUND - 70
            rad = int(110 + (2.0 - sf_) * 60)
            gs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(gs, (110, 210, 255, int(70 * min(1.0, sf_))), (rad + 4, rad + 4), rad)
            pygame.draw.circle(gs, (190, 240, 255, int(200 * min(1.0, sf_))), (rad + 4, rad + 4), rad, 4)
            screen.blit(gs, (hx_ - rad - 4, hy_ - rad - 4))
            wr = int((2.0 - sf_) * 700)
            if wr > 0:
                pygame.draw.circle(screen, (190, 240, 255), (int(self.meta["x"] if self.meta else ENEMY_BASE_X - 200), GROUND - 60), wr, 3)
        if self.meta:
            mt = self.meta["t"]
            mx_, my_ = self.meta["x"], self.meta["y"] - 20
            if mt < 2.4:
                shk = math.sin(mt * 40) * (2 + mt * 3)
                self._glow(mx_, my_ - 20, 90 + 20 * math.sin(mt * 8), (255, 120, 220), 70)
                pygame.draw.ellipse(screen, (236, 232, 244), (mx_ - 36 + shk, my_ - 90, 72, 120))
                pygame.draw.ellipse(screen, (150, 140, 170), (mx_ - 36 + shk, my_ - 90, 72, 120), 3)
                for k in range(1, 6):
                    pygame.draw.line(screen, (190, 180, 210), (mx_ - 34 + shk, my_ - 90 + k * 20), (mx_ + 34 + shk, my_ - 84 + k * 20), 2)
                for k in range(min(4, int(mt * 2))):
                    pygame.draw.line(screen, (255, 80, 120), (mx_ - 10 + shk + k * 6, my_ - 70 + k * 14), (mx_ + 6 + shk + k * 4, my_ - 52 + k * 16), 3)
            else:
                self._glow(mx_, my_ - 40, 160, (255, 200, 250), 120 * max(0.0, 1 - (mt - 2.4)))
        for f in self.fx:
            frs = IMG[f["name"]]
            im = frs[min(int(f["t"] * f["fps"]), len(frs) - 1)]
            if f["flip"]:
                key=(f["name"],min(int(f["t"]*f["fps"]),len(frs)-1))
                if key not in _FLIP_FX:
                    _FLIP_FX[key]=pygame.transform.flip(im,True,False)
                im=_FLIP_FX[key]
            screen.blit(im, im.get_rect(center=(f["x"], f["y"])))
        screen.blit(IMG[self.stage["bg"] + "_fg"], (0, 0))
        self.draw_night()
        self.draw_weather()
        for m in self.haz:
            k = m["kind"]
            col = {"lava": (255, 150, 60), "lightning": (214, 226, 255), "sting": (232, 70, 56),
                   "rock": (190, 164, 130), "ice": (150, 210, 255)}[k]
            pulse = 0.5 + 0.5 * math.sin(self.anim * 14)
            w_ = 110 - int(34 * (1 - m["t"] / m["t0"]))
            pygame.draw.ellipse(screen, col, (m["x"] - w_ // 2, GROUND + 4, w_, 24), 2 if pulse > 0.4 else 3)
            txt("!", m["x"], GROUND - 22 - int(6 * pulse), FONT_M, col, center=True)
        for p in self.parts:
            a = max(0, min(1, p[4] / 0.6))
            sf = part_img(p[6], max(1, int(p[5] * a)), int(220 * a))
            screen.blit(sf, (p[0] - 7, p[1] - 7))
        for f in self.floats:
            col = f[4] if len(f) > 4 else C_GOLD
            txt(f[3], f[0], f[1], FONT if (len(f) <= 4 or f[5]) else FONT_S, col, center=True)
        if self.cannon_vis > 0:
            t = 1 - self.cannon_vis / 0.8
            front = -80 + (W + 340) * t
            screen.blit(cannon_band(), (front - 300, 0))
            for ox, y, sc in self.pollen:
                x = front - ox
                if 0 <= x <= W:
                    screen.blit(pollen_img(sc), (x, y))
        if self.flash > 0 and self.sv["opts"].get("flashes", True):
            fl = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
            fl.fill((255, 255, 255, max(0, min(255, int(190 * self.flash / 0.3)))))
            screen.blit(fl, (0, 0))
        if self.stage.get("survival") and self.surv_guardian is not None and self.surv_guardian_windup > 0:
            boss = self.surv_guardian
            pulse = 0.5 + 0.5 * math.sin(self.anim * 15)
            spec=guardians.SPECS[boss.guardian_key]
            radius=(185,205,225)[self.surv_guardian_phase-1] if boss.guardian_key=="amber" else spec["radius"]+(25*(self.surv_guardian_phase-1) if boss.guardian_key=="dragon" else 0)
            pygame.draw.ellipse(screen,spec.get("color",(255,166,65)),(int(boss.x-radius),GROUND-5,radius*2,45),2+int(pulse*3))
            txt(spec.get("telegraph","ONA D\'ENERGIA!"),boss.x,GROUND-120,FONT,C_GOLD,center=True)
        if self.banner[1] > 0 and self.state == "play":
            a_ = min(1.0, self.banner[1] / 0.8)
            txt(self.banner[0], W // 2, 96, FONT_B if len(self.banner[0]) < 22 else FONT_M,
                (255, int(120 + 100 * a_), int(100 + 90 * a_)), center=True)
        if self.stage.get("empire_level")==40 and not getattr(self,"empire_royal_started",False) and getattr(self,"empire_hatch_remaining",None) is not None:
            self.draw_royal_egg(ENEMY_BASE_X-85,GROUND-55,106,1-self.empire_hatch_remaining/2.4,True)
        eb=getattr(self,"empire_boss_unit",None)
        if eb is not None and eb.hp>0 and self.stage.get("empire_boss"):
            bar(W//2,122,310,9,eb.hp/eb.max,C_RED)
            txt_fit(loc.tr(eb.d["name"])+" · "+expansion.L("Fase ","Phase ")+str(eb.empire_phase)+"/3",W//2,138,420,(FONT_S,),C_GOLD,center=True)
            if eb.empire_windup>0:
                pygame.draw.ellipse(screen,(210,162,100),(int(eb.x-150),GROUND-4,300,32),3)
        tt = self.tutorial_text()
        if tt:
            box = pygame.Rect(W // 2 - 280, 66, 560, 36)
            pygame.draw.rect(screen, C_BORDER, box.inflate(4, 4))
            pygame.draw.rect(screen, (60, 80, 70), box)
            txt(tt, box.centerx, box.centery, FONT_S, C_TXT, center=True, shadow=False)
        self.draw_battle_ui()

    def draw_surv_prompt(self):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 10, 30, 200))
        screen.blit(veil, (0, 0))
        txt("HAS ARRIBAT ALS 20 MINUTS!", W // 2, 100, FONT_B, C_GOLD, center=True)
        for i, ln in enumerate(("Pots sortir ara i reclamar la recompensa,", "o continuar amb una dificultat gradual.",
                                "Minut 30: arriba el Tità de l\'Ambre!", "Si el derrotes, la supervivència continua sense límit.")):
            txt(ln, W // 2, 160 + i * 28, FONT, C_TXT, center=True)
        self.ui_button(pygame.Rect(W // 2 - 220, 290, 440, 58), "Sortir i reclamar la recompensa", self.surv_exit, True, FONT_M)
        self.ui_button(pygame.Rect(W // 2 - 220, 362, 440, 58), "Continuar cap al minut 30", self.surv_continue, True, FONT_M)

    def draw_continue(self):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((20, 0, 0, 190))
        screen.blit(veil, (0, 0))
        txt("HAS CAIGUT!", W // 2, 120, FONT_B, (240, 90, 70), center=True)
        txt("Vols continuar? Els enemics retrocediran i tindràs el moneder ple.", W // 2, 176, FONT, C_TXT, center=True)
        txt("Continuacions restants: %d" % (CONT_MAX - self.continues), W // 2, 204, FONT_S, (250, 220, 130), center=True)
        ok = self.sv["pollen"] >= CONT_COST
        self.ui_button(pygame.Rect(W // 2 - 190, 250, 380, 58), "Continua  (%d pol·len)" % CONT_COST, self.accept_continue, ok, FONT_M, "primary")
        self.ui_button(pygame.Rect(W // 2 - 190, 322, 380, 50), "Abandona", self.decline_continue, True, FONT_M)
        txt("Tens %d pol·len" % self.sv["pollen"], W // 2, 396, FONT, C_GOLD, center=True)

    def draw_bee_epilogue(self):bridge.draw_scene(self,globals(),empire)
    def draw_bee_credits(self):bridge.draw_credits(self,globals())
    def draw_battleants_prologue(self):bridge.draw_scene(self,globals(),empire)

    def draw_royal_egg(self,x,y,size,progress=0.,true_egg=False):
        # Both eggs share their silhouette and shell. The true egg has a cooler rim.
        r=max(10,int(size));w=int(r*.77);h=r
        progress=max(0.,min(1.,progress))
        self._glow(x,y,r*1.35,(200,105,205) if true_egg else (220,74,112),55+35*progress)
        shk=int(math.sin(self.anim*24)*3*progress)
        box=pygame.Rect(int(x-w/2+shk),int(y-h/2),w,h)
        pygame.draw.ellipse(screen,(12,8,20) if true_egg else (10,6,16),box)
        pygame.draw.ellipse(screen,(67,36,82) if true_egg else (60,28,70),box,max(2,r//25))
        pygame.draw.ellipse(screen,(123,81,148) if true_egg else (110,70,130),pygame.Rect(box.x+int(w*.22),box.y+int(h*.12),max(3,int(w*.23)),max(4,int(h*.33))))
        pts=[(x+shk-w*.1,y-h*.39),(x+shk+w*.12,y-h*.15),(x+shk-w*.14,y+h*.06),(x+shk+w*.15,y+h*.29),(x+shk,y+h*.43)]
        for j in range(min(4,int(progress*4.99))):
            pygame.draw.line(screen,(200,145,185) if true_egg else (255,60,70),pts[j],pts[j+1],max(1,r//30))

    def draw_dialogue(self):
        d = self.dlg
        self._bg(d.get("bg", "bg_meadow"))
        if not d.get("royal_egg"):
            bridge.dialogue_cinema(self,globals(),d["lines"],d.get("speakers",[PROTA]*len(d["lines"])),d["i"],d["t"],d.get("full"),d.get("chapter",expansion.L("Cròniques del Gran Rusc","Great Hive chronicles")),self.dlg_advance,self.dlg_skip_all)
            return
        self._veil(0.45, (10, 8, 6))
        a = self.anim
        speaker=d.get("speakers",[PROTA]*len(d["lines"]))[min(d["i"],len(d["lines"])-1)]
        self._glow(190, 330, 150, (255, 214, 90), 60 + 20 * math.sin(a * 2))
        if d.get("royal_egg"):
            if d["i"]==0:self.draw_royal_egg(190,320,138,min(1.,d["t"]/2.4))
            else:self._walker("royal_spawn",190,390,230,165,True,8)
        elif d.get("empire_scene") and speaker not in ("Flor","Melissa","Exploradora","Scout"):
            # Portraits for Formicaria speakers use the ant animation, never a bee portrait.
            key="empire_queen" if speaker in ("Reina de Formicària","Queen of Formicaria") else "empire_guard" if speaker=="Ariadna" else "empire_acid"
            fr=IMG["enemy_"+key]
            im=fit(pygame.transform.flip(fr[int(a*5)%len(fr)],True,False),220,160)
            screen.blit(im,im.get_rect(center=(190,320)))
        else:
            self._walker("queen" if speaker=="Melissa" else "honey", 190, 400 + math.sin(a * 3) * 5, 250, 180, rate=12)
        if d.get("chapter"):
            txt_fit(d["chapter"],W//2,54,W-320,(FONT_B,FONT_M),C_GOLD,center=True)
            txt(str(min(d["i"]+1,len(d["lines"])))+"/"+str(len(d["lines"])),W//2,91,FONT,C_TXT,center=True)
        panel = pygame.Rect(340, 250, 620, 200)
        pygame.draw.rect(screen, C_BORDER, panel.inflate(8, 8), border_radius=14)
        pygame.draw.rect(screen, (252, 246, 228), panel, border_radius=12)
        txt(speaker, panel.x + 20, panel.y + 12, FONT_M, (150, 90, 20), shadow=False)
        line = d["lines"][min(d["i"], len(d["lines"]) - 1)]
        n = len(line) if d.get("full") else int(d["t"] * 30)
        left = n
        for i, ln in enumerate(wrap_text(line, FONT_M, panel.w - 44)[:4]):
            part = ln[:max(0, left)]
            left -= len(ln) + 1
            if part:
                txt(part, panel.x + 20, panel.y + 52 + i * 30, FONT_M, (50, 34, 20), shadow=False)
        done = n >= len(line)
        if done and int(a * 2) % 2 == 0:
            txt("Clica per continuar  >", panel.right - 18, panel.bottom - 24, FONT_S, (150, 90, 20), right=True, shadow=False)
        self.ui_button(pygame.Rect(W - 140, 16, 118, 34), "Salta >>", self.dlg_skip_all, True, FONT_S)

    def dlg_skip_all(self):
        self.dlg["i"] = len(self.dlg["lines"])
        self.dlg_finish()

    def draw_pause(self):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        screen.blit(veil, (0, 0))
        txt("PAUSA", W // 2, 130, FONT_B, C_GOLD, center=True)
        self.ui_button(pygame.Rect(W // 2 - 160, 190, 320, 54), "Continua", self.resume, True, FONT_M, "primary")
        self.ui_button(pygame.Rect(W // 2 - 160, 256, 320, 54), "Velocitat: x%d" % self.speed, self.toggle_speed, True,
                       FONT_M)
        self.ui_button(pygame.Rect(W // 2 - 160, 322, 320, 54),
                       "Sortir i cobrar" if self.stage.get("survival") else ("Rendeix-te (captura)" if self.stage.get("boss") else "Abandona el nivell"), self.abandon, True, FONT_M)
        txt("ESC o P per continuar", W // 2, 406, FONT_S, C_TXT, center=True)

    # =================================================== MENÚS
    def build_logo(self,title="BattleBees"):
        def layered(text, size, top, bot, ow):
            font = _mkfont(size)
            base = font.render(text, True, (255, 255, 255))
            w, h = base.get_size()
            surf = pygame.Surface((w + 2 * ow + 12, h + 2 * ow + 12), pygame.SRCALPHA)
            ox, oy = ow + 4, ow + 4
            sh = font.render(text, True, (22, 12, 4))
            surf.blit(sh, (ox + 6, oy + 7))
            ol = font.render(text, True, (52, 28, 8))
            for dx in range(-ow, ow + 1):
                for dy in range(-ow, ow + 1):
                    if dx * dx + dy * dy <= ow * ow + 1:
                        surf.blit(ol, (ox + dx, oy + dy))
            fill = font.render(text, True, (255, 255, 255))
            grad = pygame.Surface((w, h))
            for yy in range(h):
                t = yy / max(1, h - 1)
                col = _mix(top, bot, t)
                pygame.draw.line(grad, col, (0, yy), (w, yy))
            fill.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(fill, (ox, oy))
            shine = font.render(text, True, (255, 244, 200))
            clip = pygame.Surface((w, h // 3), pygame.SRCALPHA)
            clip.blit(shine, (0, 0))
            clip.set_alpha(110)
            surf.blit(clip, (ox, oy))
            return surf
        the = layered("The", 54, (255, 236, 160), (232, 168, 40), 3)
        bb = layered(title, 104, (255, 232, 110), (224, 90, 38) if title=="BattleAnts" else (230, 130, 20), 5)
        w = max(the.get_width(), bb.get_width()) + 20
        logo = pygame.Surface((w, the.get_height() + bb.get_height() - 18), pygame.SRCALPHA)
        logo.blit(the, (30, 0))
        logo.blit(bb, ((w - bb.get_width()) // 2, the.get_height() - 22))
        return logo

    def draw_language(self):
        screen.blit(self.hexbg("base"),(0,0))
        panel=pygame.Rect(W//2-270,72,540,386)
        self.card(panel)
        txt("THE BATTLEBEES",W//2,132,FONT_B,C_GOLD,center=True)
        txt("Tria el teu idioma",W//2,205,FONT_M,C_TXT,center=True)
        txt("Choose your language",W//2,242,FONT_M,C_TXT,center=True)
        self.ui_button(pygame.Rect(W//2-210,296,200,68),"Català",lambda:self.choose_language("ca"),True,FONT_M,"primary")
        self.ui_button(pygame.Rect(W//2+10,296,200,68),"English",lambda:self.choose_language("en"),True,FONT_M,"primary")
        txt("Opcions / Settings",W//2,407,FONT_S,C_TXT,center=True)

    def choose_language(self,lang):
        self.sv["opts"]["language"]=lang
        loc.set_language(lang)
        self.save()
        if self.state=="language":
            if not self.sv.get("intro_done"):self.start_intro()
            else:self.go("title")

    def draw_title(self):
        st = self.stage
        self.stage = STAGES[0]
        self.draw_world_bg()
        self.stage = st
        # franja de baix: abans no es pintava i s'hi quedava el que hi havia a la pantalla anterior
        pygame.draw.rect(screen, (70, 48, 28), (0, UI_Y, W, H - UI_Y))
        pygame.draw.rect(screen, (52, 34, 20), (0, UI_Y, W, 6))
        for i in range(0, W, 46):
            pygame.draw.circle(screen, (82, 58, 34), (i + 23 + (i // 46 % 2) * 11, UI_Y + 40 + (i // 46 % 3) * 18), 4)
        keys = ["honey", "bumble", "carpenter", "sweat", "orchid", "leafcutter"]
        for i, k in enumerate(keys):
            x = ((self.anim * (46 + i * 9) + i * 190) % (W + 200)) - 100
            y = 90 + (i * 61) % 270 + math.sin(self.anim * 2 + i) * 10
            im = fit(anim_img(IMG["ally_" + k], self.anim + i, 14), 70, 50)
            screen.blit(im, im.get_rect(center=(x, y)))
        if self.logo is None:
            self.logo = self.build_logo()
        if not hasattr(self,"title_glow"):
            self.title_glow=pygame.Surface((760,250),pygame.SRCALPHA)
            pygame.draw.ellipse(self.title_glow,(255,214,90,46),(0,0,760,250))
        screen.blit(self.title_glow,(W//2-380,20))
        screen.blit(self.logo, self.logo.get_rect(center=(W // 2, 128 + math.sin(self.anim * 1.6) * 4)))
        self.ui_button(pygame.Rect(W // 2 - 150, 262, 300, 66), "JUGAR", lambda: self.go("base"), True, FONT_B, "primary")
        self.ui_button(pygame.Rect(W // 2 - 150, 344, 300, 54), "SORTIR", self.quit_game, True, FONT_M)
        self.ui_button(pygame.Rect(W // 2 - 150, 410, 146, 40), "La història", lambda: self.start_intro(True, "title"), True, FONT_S)
        self.ui_button(pygame.Rect(W // 2 + 4, 410, 146, 40), "El tutorial", lambda: self.start_tutorial(True, "title"), True, FONT_S)
        nev = len(self.active_events())
        nb = pygame.Rect(W - 230, 14, 216, 42)
        self.ui_button(nb, "Notícies (%d)" % nev, lambda: self.go("news"), True, FONT)
        if nev:
            pygame.draw.circle(screen, C_RED, (nb.right - 4, nb.y + 4), 11)
            txt(str(nev), nb.right - 4, nb.y + 4, FONT_S, (255, 255, 255), center=True, shadow=False)
        self.icon_button(pygame.Rect(W - 72, H - 72, 58, 58), lambda x, y: draw_gear(x, y, 20, C_DARK),
                         lambda: self.go("options"))
        self.icon_button(pygame.Rect(14, H - 72, 58, 58), lambda x, y: draw_chart(x, y, 15, C_DARK),
                         lambda: self.go("stats"))
        self.icon_button(pygame.Rect(W // 2 - 29, H - 72, 58, 58), lambda x, y: txt("?", x, y, FONT_M, C_DARK, center=True, shadow=False),
                         lambda: self.go("help"))
        bridge.draw_secret(self,globals(),empire)
        if self.toast[1] > 0:
            txt(self.toast[0], W // 2, H - 24, FONT, (250, 236, 180), center=True)

    def draw_conquest(self):expansion.draw_conquest(self,globals())
    def draw_living_hive(self):hive_ui.draw_living(self,globals())
    def draw_laboratory(self):expansion.draw_lab(self,globals())
    def draw_legends(self):expansion.draw_legends(self,globals())
    def draw_chronicles(self):expansion.draw_chronicles(self,globals())

    def launch_conquest(self,key):
        if not expansion.unlocked(self.sv,key) or not self.sv["deck"]:return
        i,stage=expansion.make_stage(self.sv,key,STAGES)
        self.start(i,stage)

    def claim_territory(self,key):
        if self.state=="conquest" and expansion.claim_territory(self.sv,key):
            self.say(expansion.L("Tresor: +24 fragments i +8 pol·len","Treasure: +24 shards and +8 pollen"))
            sfx("levelup");self.save()

    def transfer_worker(self,source,target):
        if self.state=="living_hive" and expansion.transfer_worker(self.sv,source,target):self.save()

    def upgrade_room(self,job):
        if self.state=="living_hive" and expansion.upgrade_room(self.sv,job):
            sfx("levelup");self.save()

    def train_legend(self,key):
        if self.state=="legends" and expansion.train_legend(self.sv,key):
            sfx("levelup");self.save()

    def choose_legend_path(self,key,choice):
        if self.state=="legends" and expansion.choose_path(self.sv,key,choice):
            sfx("click");self.save()

    def research_gene(self,key):
        if self.state=="laboratory" and expansion.research_gene(self.sv,key):
            sfx("levelup");self.save()

    def start_chapter(self,key):
        if key not in self.sv.get("chronicles",[]):return
        def close():
            expansion.read_chapter(self.sv,key)
            self.save()
            self.go("chronicles")
        self.start_dialogue(expansion.chronicle_lines(key),close,STAGES[expansion.LAND[key][1]]["bg"])
        self.dlg["speakers"]=expansion.chronicle_speakers(key)
        self.dlg["chapter"]=expansion.L(*expansion.CHAPTERS[key][0][1:])

    def move_worker(self,job):
        if expansion.job_move(self.sv,job):
            self.sv["hive_active"]=True
            self.save()

    def apply_gene(self,key,gene):
        if expansion.gene(self.sv,key,gene):
            sfx("levelup");self.save()

    def awaken_legend(self,key):
        if self.sv["progress"]<24:return
        if expansion.awaken(self.sv,key,MAX_LV,self.deck_size):
            sfx("levelup");self.save()
            self.say(expansion.L("Abella mítica desbloquejada!","Mythic bee unlocked!"))

    def draw_relics(self):
        relics.draw(self,globals())

    def draw_relic_detail(self):relics.draw_detail(self,globals())

    def open_relic_detail(self,key):
        if key in relics.CAT:
            self.relic_detail=key;self.go("relic_detail")

    def upgrade_relic(self,key):
        if self.state in ("relics","relic_detail") and relics.upgrade(self.sv,key):
            sfx("levelup");self.save()

    def toggle_relic(self,key):
        if self.state in ("relics","relic_detail") and relics.toggle(self.sv,key):
            sfx("click");self.save()

    def draw_base(self):
        self.chrome("Base del Rusc", back=True, theme="base", back_to="title")
        for i, (label, st) in enumerate(((expansion.L("Jugar","Play"), "stages"), ("Millora", "upgrade"), ("Equipa", "equip"), ("Rusc", "hive"), (expansion.L("Laboratori","Laboratory"),"laboratory"))):
            self.ui_button(pygame.Rect(24, 56 + i * 53, 350, 46), label, lambda s=st: self.go(s), font=FONT_M,
                           kind="primary" if st == "stages" else "normal")
        tray = pygame.Rect(24, 326, 360, 146)
        pygame.draw.rect(screen, C_BORDER, tray.inflate(4, 4))
        pygame.draw.rect(screen, C_WOOD, tray)
        pygame.draw.rect(screen, C_WOOD_L, (tray.x, tray.y, tray.w, 3))
        # missions
        r = pygame.Rect(32, 336, 64, 126)
        self.card(r)
        pygame.draw.rect(screen, (214, 204, 170), (r.x + 22, r.y + 14, 38, 48))
        pygame.draw.rect(screen, C_BORDER, (r.x + 22, r.y + 14, 38, 48), 2)
        for k in range(4):
            pygame.draw.rect(screen, (150, 70, 60), (r.x + 27, r.y + 23 + k * 10, 5, 4))
            pygame.draw.rect(screen, (90, 84, 76), (r.x + 36, r.y + 24 + k * 10, 18, 3))
        txt("Missions", r.centerx, r.bottom - 22, FONT_S, C_TXT, center=True)
        self.btn(r, lambda: self.go("missions"))
        n = self.claimable() + self.daily_claimable()
        if n:
            pygame.draw.circle(screen, C_RED, (r.right - 8, r.y + 10), 12)
            txt(str(n), r.right - 8, r.y + 10, FONT_S, (255, 255, 255), center=True, shadow=False)
        for slot, i in enumerate(AMBER_ORDER):
            cap = CAPSULES[i]
            r = pygame.Rect(102 + slot * 70, 336, 64, 126)
            self.card(r, "rare" if i else "common")
            draw_amber(r.centerx, r.y + 50, 23, cap["top"])
            cur, cost = cap["cost"]
            txt_fit(cap["short"], r.centerx, r.bottom - 36, r.w-6, (FONT_S,), C_TXT, center=True)
            txt_fit(f"{cost} {'mel' if cur == 'mel' else 'ambre'}", r.centerx, r.bottom - 16, r.w-6, (FONT_S,), C_GOLD, center=True)
            self.btn(r, lambda: self.go("capsules"))
        r = pygame.Rect(312, 336, 64, 126)
        self.card(r)
        draw_stall(r.centerx, r.y + 50, 26)
        txt("Botiga", r.centerx, r.bottom - 22, FONT_S, C_TXT, center=True)
        self.btn(r, lambda: self.go("shop"))
        nev = len(self.active_events())
        nb = pygame.Rect(560, 56, 400, 40)
        self.ui_button(nb, "NOTÍCIES I ESDEVENIMENTS (%d)" % nev, lambda: self.go("news"), True, FONT)
        if nev:
            pygame.draw.circle(screen, C_RED, (nb.right - 6, nb.y + 4), 11)
            txt(str(nev), nb.right - 6, nb.y + 4, FONT_S, (255, 255, 255), center=True, shadow=False)
        bub = pygame.Rect(560, 108, 400, 112)
        pygame.draw.rect(screen, C_BORDER, bub.inflate(6, 6))
        pygame.draw.rect(screen, (66, 80, 76), bub)
        pygame.draw.rect(screen, (150, 170, 160), bub, 2)
        pygame.draw.polygon(screen, (66, 80, 76), [(700, 220), (760, 220), (750, 246)])
        pygame.draw.lines(screen, (150, 170, 160), False, [(700, 220), (750, 246), (760, 220)], 2)
        for i, line in enumerate(TIPS[self.tip]):
            txt(line, bub.centerx, bub.y + 24 + i * 29, FONT, C_TXT, center=True)
        key = "queen" if "queen" in self.sv["owned"] else "honey"
        frames = evolution_art.frames(IMG,key,evolution.active(self.sv,key),self.sv.get("mut",{}).get(key))
        frame=anim_img(frames,self.anim,6)
        big=bridge.fit_sprite(self,frame,400,202)
        queen_rect=big.get_rect(center=(760,350+int(math.sin(self.anim*2)*4)))
        screen.blit(big,queen_rect)
        available=great_hive.unlocked(self.sv)
        def open_great_hive():
            if available:self.go("great_hive")
            else:self.say(expansion.L("Supera el nivell 30 per desbloquejar el Gran Rusc","Clear level 30 to unlock the Great Hive"))
        self.btn(queen_rect.clip(pygame.Rect(400,248,680,216)),open_great_hive)
        txt_fit(expansion.L("Clica l’abella per entrar al Gran Rusc","Click the bee to enter the Great Hive") if available else expansion.L("Gran Rusc · desbloqueja’l al nivell 30","Great Hive · unlock at level 30"),760,466,550,(FONT,FONT_S),C_GOLD,center=True)
        bx = 98
        extra = [(lambda x, y: draw_house(x, y, 13), lambda: self.go("skins"), 0)]
        if self.sv["captured"]:
            extra.append((lambda x, y: draw_cage(x, y, 13), lambda: self.go("rescue"), len(self.sv["captured"])))
        if self.sv["progress"] >= MAIN_STAGES:
            extra.append((lambda x, y: draw_paw(x, y, 13), lambda: self.go("tame"), 0))
        if self.sv["progress"] >= 24:
            extra.append((lambda x,y: (draw_star(x,y-7,10,True),txt(expansion.L("Mítiques","Mythics"),x,y+11,FONT_S,C_DARK,center=True,shadow=False)),lambda:self.go("legends"),0))
        for fn, act, bd in ((lambda x, y: draw_book(x, y, 13, C_DARK), lambda: self.go("bestiary"), 0),
                            (lambda x, y: draw_gift(x, y, 12), self.claim_gift, 1 if self.gift_ready() else 0)) + tuple(extra):
            self.icon_button(pygame.Rect(bx,H-45,80,42), fn, act, bd)
            bx += 88

    def draw_battle_menu(self):hive_ui.draw_group(self,globals(),"battle_menu")
    def draw_army_menu(self):hive_ui.draw_group(self,globals(),"army_menu")
    def draw_hive_menu(self):hive_ui.draw_group(self,globals(),"hive_menu")
    def draw_market_menu(self):hive_ui.draw_group(self,globals(),"market_menu")


    def draw_stages(self):
        self.chrome("Comença: tria nivell", theme="stages")
        unlocked = min(self.sv["progress"], len(STAGES) - 1)
        pg_ = self.page_ctl("spage", (len(STAGES) + 5) // 6)
        for j, s in enumerate(STAGES[pg_ * 6:(pg_ + 1) * 6]):
            i = pg_ * 6 + j
            col, row = j % 2, j // 2
            r = pygame.Rect(20 + col * 490, 56 + row * 100, 470, 92)
            ok = i <= unlocked
            cleared = self.sv["progress"] > i
            nxt_lv = ok and not cleared                       # el nivell que toca jugar
            self.ui_button(r, "", (lambda i=i: self.begin_level(i)), ok)
            if nxt_lv:
                pl = 0.5 + 0.5 * math.sin(self.anim * 4)
                pygame.draw.rect(screen, _mix((255, 214, 90), (255, 250, 220), pl), r.inflate(8, 8), 3, border_radius=4)
            if ok:                                            # etiqueta a la cantonada: NOU! o SUPERAT
                lab, bg = ("NOU!", (196, 64, 52)) if nxt_lv else ("SUPERAT", (70, 128, 62))
                tw = FONT_S.size(lab)[0] + 16
                tag = pygame.Rect(r.right - tw - 6, r.y + 6, tw, 18)
                pygame.draw.rect(screen, bg, tag, border_radius=8)
                txt(lab, tag.centerx, tag.centery, FONT_S, (255, 250, 236), center=True, shadow=False)
            fcol = C_DARK if ok else (126, 114, 100)
            if ok:
                bi = IMG[s["base"]]
                bi = bi[0] if isinstance(bi, list) else bi
                bi = fit(bi, 100, 70)
                screen.blit(bi, bi.get_rect(center=(r.x + 56, r.centery)))
            txt(s["name"] if ok else "Bloquejat", r.x + 120, r.y + 8, FONT_M if len(s["name"]) <= 22 else FONT, fcol,
                shadow=False)
            if ok:
                st_n = self.sv["stars"].get(str(i), 0)
                for k in range(3):
                    draw_star(r.x + 132 + k * 22, r.y + 48, 8, k < st_n)
                txt(f"Nivell recomanat: {s['rec']}", r.x + 120, r.y + 62, FONT_S, fcol, shadow=False)
                mel, pol = STAGE_REWARD[i]
                sub = f"Repetir: +{mel} mel" if cleared else f"1a vegada: +{pol} pol·len  +{mel} mel"
                txt(sub, r.x + 120, r.y + 77, FONT_S, fcol, shadow=False)
                for q, eid in enumerate(stage_enemy_ids(s)[:4]):
                    ic = fit(IMG["enemy_" + ENEMIES[eid].get("sprite", eid)][0], 36, 36)
                    screen.blit(ic, ic.get_rect(center=(r.x + 330 + q * 40, r.y + 56)))
        hov = None
        mp_ = pygame.mouse.get_pos()
        for j, s_ in enumerate(STAGES[pg_ * 6:(pg_ + 1) * 6]):
            if pygame.Rect(20 + (j % 2) * 490, 56 + (j // 2) * 100, 470, 92).collidepoint(mp_):
                hov = pg_ * 6 + j
        # estrelles del nivell assenyalat o, si no n'hi ha cap, del que toca jugar (així també es veu al mòbil)
        show = hov if (hov is not None and hov <= unlocked) else unlocked
        c2_, c3_ = stage_star_conds(show)
        txt(f"Estrelles del nivell {show + 1}:", 20, 362, FONT_S, C_TXT)
        txt("2a: " + star_text(show, c2_) + "     3a: " + star_text(show, c3_), 20, 380, FONT_S, (250, 220, 130))
        txt("Equip actual:", 20, 404, FONT, C_TXT)
        for i, k in enumerate(self.sv["deck"]):
            rr = pygame.Rect(20 + i * 86, 426, 80, 56)
            self.card(rr, BEE_BY_KEY[k]["rarity"])
            ic = fit(evolution_art.icon(IMG,self.sv,k), 70, 40)
            screen.blit(ic, ic.get_rect(center=rr.center))
        sr = pygame.Rect(884, 410, 106, 50)
        okS = self.sv["progress"] >= 3
        self.ui_button(sr, "Supervivència" if okS else "Bloquejat", self.begin_survival, okS, FONT_S)
        best = int(self.sv.get("surv_best", 0))
        txt("Rècord %d:%02d" % (best // 60, best % 60) if okS else "Supera 3 nivells", sr.centerx, sr.bottom + 12, FONT_S, C_TXT, center=True)
        txt("Consumibles:", 540, 404, FONT, C_TXT)
        for i, it in enumerate(SHOP_ITEMS):
            rr = pygame.Rect(540 + i * 112, 426, 106, 56)
            have = self.sv["items"].get(it["id"], 0)
            on = self.sv["armed"].get(it["id"], False) and have > 0
            self.card(rr, hl=on)
            txt_fit(it["name"], rr.centerx, rr.y + 16, rr.w - 8, (FONT_S,), C_GOLD if on else C_TXT, center=True)
            txt(("ACTIU  " if on else "") + f"x{have}", rr.centerx, rr.y + 38, FONT_S, C_TXT, center=True)
            self.btn(rr, (lambda k=it["id"]: self.toggle_armed(k)), have > 0)

    def bee_stats(self, key, lv):
        d = expansion.enhance(self.sv,evolution.permanent(BEE_BY_KEY[key],lv,self.sv,MUTATIONS,EVO_MULT))
        return int(d["hp"]), int(d["atk"])

    def owned_bees(self):
        return [b for b in BEE_UNITS if b["key"] in self.sv["owned"]]

    def draw_upgrade(self):
        self.chrome("Taller: millora les abelles", theme="upgrade")
        own = self.owned_bees()
        pg_ = self.page_ctl("upage", (len(own) + 8) // 9)
        for idx, b in enumerate(own[pg_ * 9:(pg_ + 1) * 9]):
            k = b["key"]
            col, row = idx % 3, idx // 3
            r = pygame.Rect(16 + col * 350, 58 + row * 143, 338, 136)
            self.card(r, expansion.rarity(self.sv,k,b["rarity"]))
            lv = self.sv["owned"][k]
            branch = evolution.active(self.sv,k)
            frames = evolution_art.frames(IMG,k,branch,self.sv.get("mut",{}).get(k))
            ic = fit(frames[0], 132, 65)
            screen.blit(ic, ic.get_rect(center=(r.x + 73, r.y + 46)))
            if k in evolution.BRANCHES:
                txt_fit(expansion.mythic_name(self.sv,k,b["name"]),r.x+8,r.y+6,r.w-73,(FONT_S,),C_TXT)
                self.ui_button(pygame.Rect(r.right-61,r.y+3,56,22),"Arbre",lambda k=k:evolution_ui.open_tree(self,k),True,FONT_S)
            else:
                txt(expansion.mythic_name(self.sv,k,b["name"]), r.x + 8, r.y + 6, FONT_S, C_TXT)
            txt(f"Nv {lv}/{MAX_LV}", r.x + 150, r.y + 26, FONT, C_GOLD)
            txt(b["role"] + (" - antiaèria" if b["air"] else ""), r.x + 8, r.y + 70, FONT_S, C_GOLD)
            spec = evolution.BRANCHES.get(k,{}).get(branch,{})
            txt_fit(spec.get("name",STYLE_NAME[b["style"]]),r.x+8,r.y+84,r.w-16,(FONT_S,),spec.get("color",(176,166,140)))
            hp, atk = self.bee_stats(k, lv)
            nhp, natk = self.bee_stats(k, lv + 1) if lv < MAX_LV else (hp, atk)
            for row_, (lab_, a_, b_) in enumerate((("PV", hp, nhp), ("ATQ", atk, natk))):
                yy_ = r.y + 46 + row_ * 13
                txt(f"{lab_} {a_}", r.x + 150, yy_, FONT_S, C_TXT)
                if b_ > a_:                                       # què guanyes amb la millora
                    ax_ = r.x + 150 + FONT_S.size(f"{lab_} {a_}")[0] + 5      # fletxa dibuixada: la lletra del navegador no la té
                    ay_ = yy_ + FONT_S.get_height() // 2
                    pygame.draw.line(screen, (150, 230, 140), (ax_, ay_), (ax_ + 7, ay_), 2)
                    pygame.draw.polygon(screen, (150, 230, 140), [(ax_ + 6, ay_ - 3), (ax_ + 10, ay_), (ax_ + 6, ay_ + 3)])
                    txt(str(b_), ax_ + 14, yy_, FONT_S, (150, 230, 140))
            if lv >= MAX_LV and self.sv["evo"].get(k):
                mname = MUTATIONS[self.sv["mut"][k]]["name"] if self.sv["mut"].get(k) in MUTATIONS else "tria"
                self.ui_button(pygame.Rect(r.x + 8, r.y + 100, r.w - 16, 28), "Mutació: " + mname,
                               (lambda k=k: setattr(self, "mut_sel", k)), True, FONT_S)
                if k not in evolution.BRANCHES:draw_star(r.right - 14, r.y + 14, 8, True)
            elif lv >= MAX_LV and k in evolution.BRANCHES:
                self.ui_button(pygame.Rect(r.x+8,r.y+100,r.w-16,28),"Tria evolució",lambda k=k:evolution_ui.open_tree(self,k),True,FONT_S)
            elif lv >= MAX_LV:
                self.ui_button(pygame.Rect(r.x + 8, r.y + 100, r.w - 16, 28), f"Evoluciona {EVO_MEL} mel+{EVO_POLLEN} pol",
                               (lambda k=k: self.evolve(k)), self.sv["mel"] >= EVO_MEL and self.sv["pollen"] >= EVO_POLLEN, FONT_S)
            else:
                c = self.upg_cost(k)
                self.ui_button(pygame.Rect(r.x + 8, r.y + 100, r.w - 16, 28), f"Millora   {c} mel",
                               (lambda k=k: self.upgrade_bee(k)), self.sv["mel"] >= c, FONT)
        if self.mut_sel:
            self.draw_mut_panel()
        if getattr(self,"evo_tree",None):
            evolution_ui.draw(self,globals())

    def draw_mut_panel(self):
        k = self.mut_sel
        self.btn(pygame.Rect(0, 0, W, H), lambda: None)           # bloqueja els botons de sota
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        screen.blit(veil, (0, 0))
        panel = pygame.Rect(W // 2 - 340, 100, 680, 330)
        self.card(panel, "legend", hl=True)
        txt("Mutació de " + BEE_BY_KEY[k]["name"], panel.centerx, panel.y + 24, FONT_M, C_GOLD, center=True)
        txt("Cost: %d mel + %d pol·len (cada canvi)" % (MUT_MEL, MUT_POLLEN), panel.centerx, panel.y + 56, FONT_S, C_TXT, center=True)
        can = self.sv["mel"] >= MUT_MEL and self.sv["pollen"] >= MUT_POLLEN
        for i, (mk, mv) in enumerate(MUTATIONS.items()):
            r = pygame.Rect(panel.x + 20 + i * 214, panel.y + 90, 204, 160)
            self.card(r, hl=(self.sv["mut"].get(k) == mk))
            txt(mv["name"], r.centerx, r.y + 22, FONT, C_GOLD, center=True)
            for j, ln in enumerate(wrap_text(mv["desc"], FONT_S, r.w - 20)[:3]):
                txt(ln, r.centerx, r.y + 56 + j * 18, FONT_S, C_TXT, center=True)
            cur = self.sv["mut"].get(k) == mk
            self.ui_button(pygame.Rect(r.x + 14, r.bottom - 46, r.w - 28, 34), "ACTIVA" if cur else "Escull",
                           (lambda mk=mk: self.set_mutation(k, mk)), can and not cur, FONT_S)
        self.ui_button(pygame.Rect(panel.centerx - 80, panel.bottom - 54, 160, 40), "Tanca", lambda: setattr(self, "mut_sel", None), True, FONT_S)

    def draw_equip(self):
        self.chrome("Equip de batalla", theme="equip")
        own = self.owned_bees()
        pg_ = self.page_ctl("epage", (len(own) + 11) // 12)
        deck = self.sv["deck"]
        display_deck=[]
        for key in deck:
            display_deck.append(key)
            if expansion.weight(self.sv,key)==2:display_deck.append(None)
        n = self.deck_size
        txt(f"Abelles que lluitaran ({expansion.deck_used(self.sv)}/{n})", 24, 54, FONT, C_TXT)
        for i in range(n):
            cx = W // 2 + (i - (n - 1) / 2) * 160
            cy = 120
            pts = [(cx + 56 * math.cos(math.radians(60 * k - 30)), cy + 56 * math.sin(math.radians(60 * k - 30))) for k in range(6)]
            if i < len(display_deck) and display_deck[i] is not None:
                k = display_deck[i]
                pygame.draw.polygon(screen, C_CARD, pts)
                pygame.draw.polygon(screen, RAR_COL[expansion.rarity(self.sv,k,BEE_BY_KEY[k]["rarity"])], pts, 3)
                ic = fit(evolution_art.icon(IMG,self.sv,k), 84, 52)
                screen.blit(ic, ic.get_rect(center=(cx, cy - 4)))
                rar_icon(int(cx), int(cy - 44), expansion.rarity(self.sv,k,BEE_BY_KEY[k]["rarity"]), 6)
                if expansion.weight(self.sv,k)==2:txt("2x",cx+35,cy-36,FONT_S,C_GOLD,center=True)
                draw_role(int(cx - 40), int(cy - 28), BEE_BY_KEY[k]["role"], 7)
                txt_fit(f"Nv{self.sv['owned'][k]} {expansion.mythic_name(self.sv,k,BEE_BY_KEY[k]['name'])}", cx, cy + 68, 154, (FONT_S,), C_TXT, center=True)
                self.btn(pygame.Rect(int(cx - 52), int(cy - 52), 104, 104), lambda k=k: self.toggle_deck(k))
            elif i<len(display_deck):
                pygame.draw.polygon(screen,(62,46,26),pts)
                pygame.draw.polygon(screen,C_GOLD,pts,2)
                txt(expansion.L("Reservada","Reserved"),cx,cy-7,FONT_S,C_GOLD,center=True)
                txt(expansion.L("Mítica","Mythic"),cx,cy+12,FONT_S,C_TXT,center=True)
            else:
                pygame.draw.polygon(screen, (40, 66, 70), pts)
                pygame.draw.polygon(screen, (80, 120, 120), pts, 2)
                txt("buit", cx, cy, FONT_S, (110, 140, 140), center=True)
        preset_hov = None
        for i in range(3):
            rs_ = pygame.Rect(280 + i * 190, H - 42, 80, 36)
            rl_ = pygame.Rect(364 + i * 190, H - 42, 100, 36)
            self.ui_button(rs_, f"Desa {i + 1}", (lambda i=i: self.save_preset(i)), True, FONT_S)
            self.ui_button(rl_, f"Carrega {i + 1}", (lambda i=i: self.load_preset(i)), bool(self.sv["presets"][i]), FONT_S)
            if rs_.collidepoint(pygame.mouse.get_pos()) or rl_.collidepoint(pygame.mouse.get_pos()):
                preset_hov = i
        txt("Les teves abelles (clica per afegir / treure)", 24, 196, FONT, C_TXT)
        roles = {BEE_BY_KEY[k]["role"] for k in deck}
        lab_ = "Equip equilibrat: +8% de vida" if len(roles) >= 3 else "Combina 3 rols diferents: +8% de vida"
        txt(lab_, W - 20, 198, FONT_S, C_GOLD if len(roles) >= 3 else (170, 160, 140), right=True)
        rx_ = W - 30 - FONT_S.size(lab_)[0]
        for j_, ro_ in enumerate(sorted(roles)):                  # els rols que ja tens, en icones
            draw_role(rx_ - 12 - j_ * 24, 205, ro_, 7)
        mp = pygame.mouse.get_pos()
        info = None
        for idx, b in enumerate(own[pg_ * 12:(pg_ + 1) * 12]):
            k = b["key"]
            col, row = idx % 6, idx // 6
            r = pygame.Rect(20 + col * 160, 222 + row * 124, 150, 114)
            owned = True
            self.card(r, expansion.rarity(self.sv,k,b["rarity"]), hl=(k in deck))
            if owned:
                if k in deck:
                    pygame.draw.rect(screen, (252, 236, 180), r.inflate(2, 2), 3)
                ic = fit(evolution_art.icon(IMG,self.sv,k), 130, 56)
                screen.blit(ic, ic.get_rect(center=(r.centerx, r.y + 40)))
                draw_role(r.x + 14, r.y + 14, b["role"], 7)
                spec=evolution.BRANCHES.get(k,{}).get(evolution.active(self.sv,k),{})
                txt_fit(expansion.mythic_name(self.sv,k,spec.get("name",b["name"])),r.centerx,r.y+80,r.w-10,(FONT_S,),spec.get("color",C_TXT),center=True)
                txt(f"Nv {self.sv['owned'][k]}", r.x + 10, r.y + 92, FONT_S, C_GOLD)
                if k in deck:
                    pill = pygame.Rect(r.right - 84, r.y + 92, 76, 16)
                    pygame.draw.rect(screen, (70, 128, 62), pill, border_radius=7)
                    txt("EQUIPADA", pill.centerx, pill.centery, FONT_S, (255, 250, 236), center=True, shadow=False)
                self.btn(r, lambda k=k: self.toggle_deck(k))
                if r.collidepoint(mp):
                    info = k
            else:
                sil = fit(IMG["sil_" + k], 130, 56)
                screen.blit(sil, sil.get_rect(center=(r.centerx, r.y + 40)))
                txt("???", r.centerx, r.y + 90, FONT, (120, 110, 96), center=True)
        if preset_hov is not None:
            p_ = [k for k in self.sv["presets"][preset_hov] if k in BEE_BY_KEY]
            txt(f"Equip {preset_hov + 1}:" + ("" if p_ else "  buit (Desa per guardar-hi l'equip actual)"), 20, 470, FONT_S, C_GOLD)
            for j_, k in enumerate(p_):
                ic = fit(evolution_art.icon(IMG,self.sv,k), 34, 20)
                screen.blit(ic, ic.get_rect(center=(100 + j_ * 40, 476)))
        elif info:
            b = BEE_BY_KEY[info]
            lv = self.sv["owned"][info]
            hp, atk = self.bee_stats(info, lv)
            txt(f"{expansion.mythic_name(self.sv,info,b['name'])} [{loc.tr(RAR_NAME[expansion.rarity(self.sv,info,b['rarity'])])}] - {b['role']}: {ROLE_INFO[b['role']]}  Cost {b['cost']}  PV {hp}  ATQ {atk}",
                20, 464, FONT_S, C_GOLD)
            txt("Atac: " + STYLE_NAME[b["style"]] + "  -  " + b["desc"], 20, 480, FONT_S, C_TXT)

    def draw_missions(self):
        self.chrome("Missions", theme="missions")
        tabs = [("Diàries", "daily", self.daily_claimable()), ("Setmanals", "weekly", self.weekly_claimable()),
                ("Històriques", "hist", self.claimable())]
        if self.mtab == "rescue":
            self.mtab = "daily"
        for i, (lab, key, nn) in enumerate(tabs):
            r = pygame.Rect(20 + i * 180, 56, 172, 34)
            self.tab_button(r, lab + (f" ({nn})" if nn else ""), (lambda k=key: setattr(self, "mtab", k)), self.mtab == key, FONT)
        if self.mtab == "daily":
            dm = self.sv["dm"]
            def drank(mid):
                m_ = DAILY_POOL_BY_ID[mid]
                return 2 if mid in dm["claimed"] else (0 if self.daily_prog(m_) >= m_["val"] else 1)
            for i, mid in enumerate(sorted(dm["ids"], key=drank)):
                m = DAILY_POOL_BY_ID[mid]
                r = pygame.Rect(16, 104 + i * 62, 968, 54)
                self.card(r, hl=mid not in dm["claimed"] and self.daily_prog(m) >= m["val"])
                claimed = mid in dm["claimed"]
                txt(m["text"], r.x + 12, r.y + 17, FONT, C_TXT if not claimed else (130, 124, 110))
                txt(f"{self.daily_prog(m)}/{m['val']}", r.x + 340, r.y + 17, FONT, C_GOLD)
                rew = f"{m['mel']} mel" if m.get("mel") else f"{m['pollen']} pol·len"
                txt("Premi: " + rew, r.x + 450, r.y + 19, FONT_S, C_TXT)
                br = pygame.Rect(r.right - 124, r.y + 10, 112, 34)
                if claimed:
                    self.ui_button(br, "FET", lambda: None, False, FONT)
                elif self.daily_prog(m) >= m["val"]:
                    self.ui_button(br, "COBRA", (lambda mid=mid: self.claim_daily(mid)), True, FONT, "primary")
                else:
                    self.progress_box(br, self.daily_prog(m), m["val"])
            r = pygame.Rect(16, 304, 968, 78)
            self.card(r)
            draw_gift(r.x + 46, r.y + 40, 22)
            txt("Regal diari gratuït", r.x + 90, r.y + 14, FONT_M, C_TXT)
            txt(f"Ratxa: {self.sv.get('streak', 0)} dia(es). Com més dies seguits, més gran és el premi.", r.x + 90, r.y + 48, FONT_S, C_TXT)
            ready = self.gift_ready()
            self.ui_button(pygame.Rect(r.right - 190, r.y + 18, 176, 42), "RECULL" if ready else "JA RECOLLIT", self.claim_gift, ready, FONT, "primary")
            txt("Les missions diàries es renoven cada dia.", W // 2, 420, FONT_S, C_TXT, center=True)
            return
        if self.mtab == "rescue":
            txt("Derrota enemics a les batalles per rescatar-les", 560, 62, FONT_S, C_TXT)
            for i, (k, prog) in enumerate(list(self.sv["captured"].items())[:6]):
                b = BEE_BY_KEY[k]
                need = RESCUE_NEED[b["rarity"]]
                r = pygame.Rect(16, 104 + i * 62, 968, 54)
                self.card(r, b["rarity"])
                sl = fit(IMG["sil_" + k], 70, 44)
                screen.blit(sl, sl.get_rect(center=(r.x + 46, r.centery)))
                txt(b["name"], r.x + 94, r.y + 6, FONT, C_TXT)
                pygame.draw.rect(screen, (40, 14, 10), (r.x + 94, r.y + 32, 520, 14))
                pygame.draw.rect(screen, (170, 90, 220), (r.x + 94, r.y + 32, int(520 * min(1.0, prog / need)), 14))
                txt(f"{min(prog, need)}/{need} enemics derrotats", r.x + 640, r.y + 16, FONT, C_GOLD)
            return
        if self.mtab == "weekly":
            wk = self.sv["wk"]
            txt("Es renoven cada setmana", 440, 62, FONT_S, C_TXT)
            def wrank(mid):
                m_ = WEEKLY_BY_ID[mid]
                return 2 if mid in wk["claimed"] else (0 if self.weekly_prog(m_) >= m_["val"] else 1)
            for i, mid in enumerate(sorted(wk["ids"], key=wrank)):
                m = WEEKLY_BY_ID[mid]
                r = pygame.Rect(16, 104 + i * 62, 968, 54)
                done = self.weekly_prog(m) >= m["val"]
                self.card(r, hl=mid not in wk["claimed"] and done)
                claimed = mid in wk["claimed"]
                txt(m["text"], r.x + 12, r.y + 17, FONT, C_TXT if not claimed else (130, 124, 110))
                txt(f"{self.weekly_prog(m)}/{m['val']}", r.x + 340, r.y + 17, FONT, C_GOLD)
                txt("Premi: " + (f"{m['mel']} mel" if m.get("mel") else f"{m['pollen']} pol·len"), r.x + 450, r.y + 19, FONT_S, C_TXT)
                br = pygame.Rect(r.right - 124, r.y + 10, 112, 34)
                if claimed:
                    self.ui_button(br, "FET", lambda: None, False, FONT)
                elif done:
                    self.ui_button(br, "COBRA", (lambda mid=mid: self.claim_weekly(mid)), True, FONT, "primary")
                else:
                    self.progress_box(br, self.weekly_prog(m), m["val"])
            ev = current_event()
            r = pygame.Rect(16, 304, 968, 78)
            self.card(r, "rare")
            txt("Esdeveniment d'aquesta setmana", r.x + 14, r.y + 10, FONT, C_GOLD)
            txt(ev["name"] + ": " + ev["desc"], r.x + 14, r.y + 44, FONT, C_TXT)
            return
        pages = (len(MISSIONS) + MISS_PER_PAGE - 1) // MISS_PER_PAGE
        self.mpage = max(0, min(self.mpage, pages - 1))
        def hrank(m_):
            if m_["id"] in self.sv["claimed"]:
                return 2
            return 0 if self.mission_done(m_) else 1
        ordered = sorted(MISSIONS, key=hrank)          # sorted és estable: es manté l'ordre original dins de cada grup
        chunk = ordered[self.mpage * MISS_PER_PAGE:(self.mpage + 1) * MISS_PER_PAGE]
        for i, m in enumerate(chunk):
            r = pygame.Rect(16, 98 + i * 54, 968, 48)
            self.card(r)
            done = self.mission_done(m)
            claimed = m["id"] in self.sv["claimed"]
            txt(m["text"], r.x + 12, r.y + 14, FONT, C_TXT if not claimed else (130, 124, 110))
            txt(f"{self.mission_progress(m)}/{m['val']}", r.x + 340, r.y + 14, FONT, C_GOLD)
            rew = []
            if m.get("bee"):
                rew.append(BEE_BY_KEY[m["bee"]]["name"])
            if m.get("mel"):
                rew.append(f"{m['mel']} mel")
            if m.get("pollen"):
                rew.append(f"{m['pollen']} pol·len")
            txt("Premi: " + " + ".join(rew), r.x + 440, r.y + 16, FONT_S, C_TXT)
            br = pygame.Rect(r.right - 120, r.y + 8, 112, 32)
            if claimed:
                self.ui_button(br, "FET", lambda: None, False, FONT)
            elif done:
                self.ui_button(br, "COBRA", (lambda m=m: self.claim(m)), True, FONT, "primary")
            else:
                self.progress_box(br, self.mission_progress(m), m["val"])
        self.ui_button(pygame.Rect(W // 2 - 150, H - 42, 60, 36), "<", lambda: self.set_mpage(-1), self.mpage > 0, FONT_B)
        txt(f"Pàgina {self.mpage + 1}/{pages}", W // 2, H - 24, FONT, C_TXT, center=True)
        self.ui_button(pygame.Rect(W // 2 + 90, H - 42, 60, 36), ">", lambda: self.set_mpage(1), self.mpage < pages - 1, FONT_B)

    def progress_box(self, r, cur, need):
        """En lloc d'un botó gris «...»: una barra que diu quant falta."""
        pygame.draw.rect(screen, C_BORDER, r.inflate(4, 4))
        pygame.draw.rect(screen, (30, 24, 18), r)
        frac = max(0.0, min(1.0, cur / max(1, need)))
        if frac > 0:
            pygame.draw.rect(screen, (118, 96, 52), (r.x, r.y, max(3, int(r.w * frac)), r.h))
        txt("%d%%" % int(frac * 100), r.centerx, r.centery, FONT_S, (236, 222, 190), center=True, shadow=False)

    def set_mpage(self, d):
        self.mpage += d

    # --- CÀPSULES
    def draw_capsules(self):
        self.chrome("Boles d'ambre", theme="capsules")
        for slot, i in enumerate(AMBER_ORDER):
            cap = CAPSULES[i]
            r = pygame.Rect(27 + slot * 345, 62, 336, 420)
            self.card(r, "rare" if i else "common")
            draw_amber(r.centerx, r.y + 90, 60, cap["top"], 0,
                       (math.sin(self.anim * 2.4 + i)*2, math.cos(self.anim*3+i)*1.5),
                       .6+.4*math.sin(self.anim*2+i))
            txt_fit(cap["name"], r.centerx, r.y+165, r.w-18, (FONT_M,FONT), C_TXT, center=True)
            for j,(rarity,p) in enumerate(cap["odds"]):
                label={"common":"Comuna","rare":"Rara","legend":"Llegendària"}[rarity]
                txt(f"{int(round(p*100))}% {loc.tr(label)}", r.centerx, r.y+204+j*23, FONT_S,
                    (C_GOLD if rarity=="legend" else C_TXT), center=True)
            txt_fit(f"Garantia llegendària: {self.sv['pity'].get(str(i),0)}/{cap['pity']}",
                    r.centerx, r.y+282, r.w-16, (FONT_S,), C_GOLD, center=True)
            costs=[cap["cost"]]+([cap["alternate"]] if "alternate" in cap else [])
            for row,(cur,cost) in enumerate(costs):
                unit=loc.tr("mel" if cur=="mel" else "ambre")
                y=r.y+310+row*49
                for col,n in enumerate((1,10)):
                    label=(loc.tr("OBRE") if n==1 else "x10")+f" {cost*n} {unit}"
                    self.ui_button(pygame.Rect(r.x+10+col*160,y,156,42), label,
                                   lambda i=i,n=n,cur=cur:self.open_capsules(i,n,cur),
                                   self.sv[cur]>=cost*n,FONT_S)

    def amber_scene(self, c):
        """Bola d'ambre que el fibló esquerda a cada clic. Torna True quan ja és trencada."""
        cap = CAPSULES[c["ci"]]
        cx, cy, r = W // 2, 250, 98
        bt = c.get("bt")
        if bt is None:
            hits, need, ht = c["hits"], c["need"], c["hit_t"]
            sh = (0, 0)
            if ht < 0.25:
                k = 1 - ht / 0.25
                sh = (random.uniform(-9, 9) * k, random.uniform(-6, 6) * k)
            cracks = 0 if hits == 0 else min(3, max(1, round(hits * 3 / need)))
            glow = (0.4 + 0.15 * hits) if need <= 3 else (0.5 + 0.25 * hits)
            draw_amber(cx, cy, r, cap["top"], cracks, sh, glow)
            if hits > 0 and ht < 0.4:
                if ht < 0.1:
                    x = cx + r + 170 - 100 * (ht / 0.1) ** 2
                else:
                    x = cx + r + 70 + 120 * min(1.0, (ht - 0.1) / 0.3)
                draw_stinger(int(x - 36), cy - 24 + ((hits - 1) % 3) * 24, 130)
            return False
        tt = bt
        if tt < 0.25:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((255, 244, 210, int(220 * (1 - tt / 0.25))))
            screen.blit(fl, (0, 0))
        for ang, spd, size, rs in c["shards"]:
            if tt > 0.9:
                continue
            px = cx + math.cos(ang) * spd * tt
            py = cy + math.sin(ang) * spd * tt + 520 * tt * tt
            sz = size * (1 - tt / 0.9)
            a2 = tt * rs * 6
            pts = [(px + math.cos(a2 + k * 2.1) * sz, py + math.sin(a2 + k * 2.1) * sz) for k in range(3)]
            pygame.draw.polygon(screen, _mix(cap["top"], (255, 236, 170), (size % 7) / 10), pts)
            pygame.draw.polygon(screen, (70, 36, 8), pts, 1)
        return True

    def draw_fragment_icon(self,x,y,size=12):
        p=[(x,y-size),(x+size*.7,y-size*.25),(x+size*.45,y+size*.8),(x-size*.45,y+size),(x-size*.8,y-size*.15)]
        pygame.draw.polygon(screen,(191,113,35),p)
        pygame.draw.polygon(screen,(248,188,71),p,2)
        pygame.draw.polygon(screen,(255,221,132),[(x,y-size+2),(x+size*.5,y-size*.2),(x-2,y+2),(x-size*.5,y-size*.15)])

    def draw_fragment_count(self):
        r=pygame.Rect(W-238,H-43,228,38)
        pygame.draw.rect(screen,(58,40,22),r,border_radius=5)
        pygame.draw.rect(screen,(205,156,76),r,1,border_radius=5)
        self.draw_fragment_icon(r.x+22,r.centery,11)
        txt(expansion.L("Fragments","Shards"),r.x+42,r.y+10,FONT_S,C_TXT)
        txt(str(self.sv["frag"]),r.right-12,r.y+7,FONT_M,C_GOLD,right=True)

    def draw_reveal_card(self, key, res, label, action, fragments=0):
        b = BEE_BY_KEY[key]
        r = pygame.Rect(W // 2 - 190, 60, 380, 400)
        if b["rarity"] != "common":
            col = RAR_COL[b["rarity"]]
            pulse = 0.5 + 0.5 * math.sin(self.anim * 5)
            for k in range(4):
                rad = 260 + k * 28 + int(pulse * 12)
                gl = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
                pygame.draw.circle(gl, col + (22 + (10 if b["rarity"] == "legend" else 0),), (rad, rad), rad)
                screen.blit(gl, (W // 2 - rad, 260 - rad))
        self.card(r, b["rarity"], hl=True)
        txt(RAR_NAME[b["rarity"]].upper(), r.centerx, r.y + 26, FONT_M, RAR_COL[b["rarity"]], center=True)
        big = fit(anim_img(IMG["ally_" + b["key"]], self.anim, 6), 300, 135)
        screen.blit(big, big.get_rect(center=(r.centerx, r.y + 110)))
        txt_fit(b["name"],r.centerx,r.y+191,r.w-24,(FONT_M,FONT),C_TXT,center=True)
        msg = {"new": "NOVA ABELLA!", "up": f"Ja la tenies: nivell {self.sv['owned'][b['key']]}",
               "max": "Nivell màxim: +150 mel"}[res]
        txt(msg,r.centerx,r.y+220,FONT,C_GOLD,center=True)
        txt_fit(b["role"]+" - "+STYLE_NAME[b["style"]],r.centerx,r.y+242,r.w-24,(FONT_S,),C_GOLD,center=True)
        for j,line in enumerate(wrap_text(b["desc"],FONT_S,r.w-32)[:2]):
            txt(line,r.centerx,r.y+265+j*17,FONT_S,C_TXT,center=True)
        if fragments:
            badge=pygame.Rect(r.x+24,r.y+302,r.w-48,32)
            pygame.draw.rect(screen,(75,47,19),badge,border_radius=5)
            pygame.draw.rect(screen,(222,174,79),badge,1,border_radius=5)
            self.draw_fragment_icon(badge.x+22,badge.centery,10)
            txt(expansion.L(f"+{fragments} fragments d’ambre",f"+{fragments} amber shards"),badge.centerx+10,badge.centery,FONT,C_GOLD,center=True)
        self.ui_button(pygame.Rect(r.x + 80, r.bottom - 52, r.w - 160, 40), label, action, True, FONT)

    def draw_capsule_open(self):
        c = self.cap
        screen.blit(self.hexbg("capsules"), (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 8, 6, 190))
        screen.blit(veil, (0, 0))
        self.amber_scene(c)
        if c["bt"] is None:
            txt("Clica per picar la bola!", W // 2, 412, FONT_M, C_TXT, center=True)
            if c["hits"] >= 3 and c["need"] > 3:
                txt("Sembla que és especial...", W // 2, 444, FONT, (250, 220, 130), center=True)
        elif c["bt"] >= 0.25:
            self.draw_reveal_card(c["key"],c["res"],"Continua",lambda:self.go("capsules"),c.get("fragment_gains",[0])[0])
            self.draw_capsule_relics(c)

    def draw_capsule_relics(self,c):
        found=c.get("relics",[]);dust=c.get("relic_dust",0)
        if found or dust:
            label=("Relíquies noves: "+", ".join(loc.tr(relics.CAT[k]["name"]) for k in found)) if found else "Pols de relíquia: +"+str(dust)
            txt_fit(label,W//2,510,W-32,(FONT_S,),C_GOLD,center=True)

    def draw_capsule_multi(self):
        c = self.cap
        screen.blit(self.hexbg("capsules"), (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 8, 6, 190))
        screen.blit(veil, (0, 0))
        n = len(c["results"])
        if c["idx"] < n:
            it = c["it"]
            th = (0.12, 0.26, 0.40)
            c["hits"] = sum(1 for x in th if it >= x)
            c["need"] = 4
            c["hit_t"] = it - th[c["hits"] - 1] if c["hits"] else 9.9
            c["bt"] = it - 0.5 if it >= 0.5 else None
            self.amber_scene(c)
            txt("Bola d'ambre %d/%d" % (c["idx"] + 1, n), W // 2, 30, FONT_M, C_GOLD, center=True)
            if it >= 0.75:
                key, res = c["results"][c["idx"]]
                self.draw_reveal_card(key, res, "Següent (%d/%d)" % (c["idx"] + 1, n) if c["idx"] + 1 < n else "Veure el resum",self.cap_next,c.get("fragment_gains",[0]*n)[c["idx"]])
            self.ui_button(pygame.Rect(W - 150, 14, 130, 32), "Salta tot", self.cap_skip_all, True, FONT_S)
            return
        txt("Resum de l'obertura", W // 2, 30, FONT_M, C_GOLD, center=True)
        for i, (key, res) in enumerate(c["results"]):
            b = BEE_BY_KEY[key]
            r = pygame.Rect(40 + (i % 5) * 188, 62 + (i // 5) * 172, 176, 160)
            self.card(r, b["rarity"], hl=(res == "new"))
            ic = fit(evolution_art.icon(IMG,self.sv,key), 140, 70)
            screen.blit(ic,ic.get_rect(center=(r.centerx,r.y+44)))
            txt_fit(b["name"],r.centerx,r.y+94,r.w-12,(FONT_S,),C_TXT,center=True)
            lab={"new":"NOVA!","up":"+1 nivell","max":"+150 mel"}[res]
            txt(lab,r.centerx,r.y+116,FONT_S,C_GOLD if res=="new" else (170,160,140),center=True)
            gained=c.get("fragment_gains",[0]*n)[i]
            if gained:txt(expansion.L(f"+{gained} fragments",f"+{gained} shards"),r.centerx,r.y+139,FONT_S,C_GOLD,center=True)
        self.draw_capsule_relics(c)
        cnt = {"common": 0, "rare": 0, "legend": 0}
        for key, _res in c["results"]:
            cnt[BEE_BY_KEY[key]["rarity"]] += 1
        txt(f"Comunes: {cnt['common']}   Rares: {cnt['rare']}   Llegendàries: {cnt['legend']}", W // 2, 420, FONT,
            C_TXT, center=True)
        total=sum(c.get("fragment_gains",[]))
        txt(expansion.L(f"Fragments obtinguts: +{total}",f"Shards earned: +{total}"),W//2,440,FONT,C_GOLD,center=True)
        self.ui_button(pygame.Rect(W // 2 - 110, 454, 220, 44), "Continua", lambda: self.go("capsules"), True, FONT, "primary")

    # --- BESTIARI, ESTADÍSTIQUES, OPCIONS
    def draw_bestiary(self):
        codex_ui.draw(self,globals())

    def set_btab(self, key):
        self.btab = key
        self.bpage = 0
        self.codex_filter = 0
        self.codex_detail = None

    def draw_stats(self):
        self.chrome("Estadístiques", theme="stats", back_to="title")
        st = self.sv["stats"]
        secs = int(st.get("time", 0))
        lines = [
            ("Temps de batalla", f"{secs // 3600}h {(secs % 3600) // 60:02d}m {secs % 60:02d}s"),
            ("Nivells superats", f"{min(self.sv['progress'], len(STAGES))}/{len(STAGES)}"),
            ("Victòries / derrotes", f"{st.get('wins', 0)} / {st.get('losses', 0)}"),
            ("Estrelles", f"{sum(self.sv['stars'].values())}/{len(STAGES) * 3}"),
            ("Enemics derrotats", f"{st['kills']}"),
            ("Abelles generades", f"{st['spawned']}"),
            ("Dany total de les abelles", f"{int(st.get('dmg', 0))}"),
            ("Trompa disparada", f"{st['cannons']} cops"),
            ("Millores fetes", f"{st['upgrades']}"),
            ("Boles d'ambre obertes", f"{st['capsules']}"),
            ("Abelles col·leccionades", f"{len(self.sv['owned'])}/{len(BEE_UNITS)}"),
            ("Bestiari", f"{len(self.sv['seen'])}/{len(bestiary_order())}"),
            ("Rècord de supervivència", "%d:%02d  (%d enemics)" % (int(self.sv.get("surv_best", 0)) // 60, int(self.sv.get("surv_best", 0)) % 60, self.sv.get("surv_kills", 0))),
            ("Abelles evolucionades", f"{sum(1 for v in self.sv['evo'].values() if v)}"),
            ("Missions cobrades", f"{len(self.sv['claimed'])}/{len(MISSIONS)}"),
        ]
        for i, (k, v) in enumerate(lines):
            y = 56 + i * 29
            txt(k, 60, y, FONT, C_TXT)
            txt(v, 520, y, FONT, C_GOLD, right=True)
        txt("Abelles preferides", 620, 66, FONT_M, C_TXT)
        fav = sorted(st.get("by_bee", {}).items(), key=lambda kv: -kv[1])[:5]
        for i, (k, n) in enumerate(fav):
            if k not in BEE_BY_KEY:
                continue
            y = 110 + i * 62
            ic = fit(evolution_art.icon(IMG,self.sv,k), 80, 44)
            screen.blit(ic, ic.get_rect(center=(660, y + 22)))
            txt_fit(BEE_BY_KEY[k]["name"], 720, y + 6, W - 730, (FONT_S,), C_TXT)
            txt(f"{n} generades", 720, y + 26, FONT_S, C_GOLD)

    def draw_options(self):
        self.chrome("Opcions", theme="options", back_to="title")
        o = self.sv["opts"]
        txt("Idioma",870,84,FONT,C_GOLD,center=True)
        self.ui_button(pygame.Rect(784,114,172,46),"Català",lambda:self.choose_language("ca"),o.get("language")!="ca",FONT)
        self.ui_button(pygame.Rect(784,174,172,46),"English",lambda:self.choose_language("en"),o.get("language")!="en",FONT)
        rows = [("Pantalla completa  (F11)", "fullscreen"), ("Efectes de so", "sfx"), ("Música", "music"),
                ("Flaixos de llum (llamps, cap final)", "flashes"), ("Lletra gran", "bigfont")]
        for i, (label, key) in enumerate(rows):
            r = pygame.Rect(240, 66 + i * 60, 520, 50)
            self.ui_button(r, "", (lambda key=key: self.toggle_opt(key)), True, FONT)
            txt(label, r.x + 20, r.centery - FONT.get_height() // 2, FONT, C_DARK, shadow=False)
            on = bool(o[key])                                   # interruptor: verd SÍ / gris NO
            sw = pygame.Rect(r.right - 104, r.y + 11, 84, 28)
            pygame.draw.rect(screen, (38, 26, 14), sw.inflate(4, 4), border_radius=16)
            pygame.draw.rect(screen, C_PRI if on else (92, 84, 74), sw, border_radius=14)
            kx = sw.right - 15 if on else sw.x + 15
            pygame.draw.circle(screen, (250, 246, 230), (kx, sw.centery), 11)
            txt("SÍ" if on else "NO", sw.x + 26 if on else sw.right - 26, sw.centery, FONT_S, (252, 250, 236), center=True, shadow=False)
        y = 66 + len(rows) * 60
        for i, (label, key) in enumerate((("Volum de la música", "music_volume"), ("Volum dels efectes", "sfx_volume"))):
            yy = y + i*40
            val = o.get(key, o.get("volume", .6))
            txt(f"{label}: {int(val*100)}%", 260, yy+9, FONT, C_TXT)
            self.ui_button(pygame.Rect(600,yy,58,35), "-", lambda k=key: self.vol_step(-.1,k), val > .05, FONT_B)
            self.ui_button(pygame.Rect(670,yy,58,35), "+", lambda k=key: self.vol_step(.1,k), val < .99, FONT_B)
        if self.sv["empire"].get("ants_revealed") and empire.can_enter(self.sv):
            txt(expansion.L("Bàndol","Faction"),870,257,FONT_M,C_GOLD,center=True)
            self.ui_button(pygame.Rect(784,284,172,46),expansion.L("Abelles","Bees"),lambda:None,False,FONT)
            self.ui_button(pygame.Rect(784,340,172,46),expansion.L("Formigues","Ants"),lambda:bridge.switch(self,empire,"ants"),True,FONT,"primary")
        lab = "Segur? Clica de nou per esborrar" if self.confirm_reset else "Esborrar partida"
        self.ui_button(pygame.Rect(240, y+85, 520, 42), lab, self.reset_save, True, FONT, "danger")
        if not AUDIO["ok"]:
            txt("(No s'ha pogut iniciar l'àudio en aquest equip)", W//2, 508, FONT_S, (200,160,120), center=True)

    # --- BOTIGA (tot es paga amb pol·len)
    def shelf(self, y, h, label, icon=None):
        pygame.draw.rect(screen, C_BORDER, (8, y - 2, W - 16, h + 4))
        pygame.draw.rect(screen, (92, 64, 34), (10, y, W - 20, h))
        pygame.draw.rect(screen, (150, 108, 56), (10, y, W - 20, 3))
        pygame.draw.rect(screen, (60, 40, 20), (10, y + h - 5, W - 20, 5))
        tab = pygame.Rect(10, y, 124, h)
        pygame.draw.rect(screen, (66, 44, 22), tab)
        pygame.draw.rect(screen, (150, 108, 56), tab, 2)
        txt(label, tab.centerx, tab.centery + 22, FONT_S, C_GOLD, center=True)
        if icon:
            icon(tab.centerx, tab.centery - 14)

    def draw_shop(self):
        self.chrome("Botiga", theme="shop")
        self.shop_check()
        sh = self.sv["shop"]
        ph = self.sv["pollen"]
        # --- categoria 1: abelles
        y = 54
        self.shelf(y, 104, "ABELLES", lambda x, yy: draw_book(x, yy, 14))
        for i, of in enumerate((self.shop_offer(), self.shop_offer2())):
            r = pygame.Rect(142 + i * 424, y + 8, 414, 88)
            self.card(r, BEE_BY_KEY[of["key"]]["rarity"])
            b = BEE_BY_KEY[of["key"]]
            ic = fit(anim_img(IMG["ally_" + of["key"]], self.anim, 6), 100, 58)
            screen.blit(ic, ic.get_rect(center=(r.x + 58, r.y + 40)))
            txt_fit(b["name"], r.x + 116, r.y + 8, r.w - 126, (FONT_S,), C_TXT)
            maxed = of["kind"] == "max"
            txt({"new": "Abella nova", "lvl": "+1 nivell", "max": "Totes al màxim"}[of["kind"]] + f"  |  {b['role']}",
                r.x + 116, r.y + 28, FONT_S, C_GOLD)
            txt("Canvia en " + self.shop_timer(), r.x + 116, r.y + 48, FONT_S, (176, 166, 140))
            done = sh["bee_bought"] if i == 0 else sh["lvl_bought"]
            lab = "COMPRADA" if done else ("AL MÀXIM" if maxed else f"{of['cost']} pol·len")
            self.ui_button(pygame.Rect(r.right - 150, r.y + 44, 140, 38), lab,
                           (self.buy_offer if i == 0 else self.buy_offer2), (not done) and not maxed and ph >= of["cost"], FONT_S)
        # --- categoria 2: mel
        y += 110
        self.shelf(y, 104, "MEL", lambda x, yy: screen.blit(IMG["icon_honey"], (x - 16, yy - 16)))
        for i, (pol, mel, lim) in enumerate(SHOP_MEL):
            r = pygame.Rect(142 + i * 282, y + 8, 274, 88)
            self.card(r)
            used = sh["mel"].get(str(i), 0)
            txt(f"{mel} mel", r.x + 12, r.y + 8, FONT_M, C_GOLD)
            txt(f"Avui: {used}/{lim}", r.x + 12, r.y + 40, FONT_S, (176, 166, 140))
            self.ui_button(pygame.Rect(r.x + 12, r.y + 54, r.w - 24, 28), f"{pol} pol·len", (lambda i=i: self.buy_mel(i)),
                           used < lim and ph >= pol, FONT_S)
        # --- categoria 3: consumibles
        y += 110
        self.shelf(y, 104, "CONSUMIBLES", lambda x, yy: draw_gift(x, yy, 13, (190, 110, 50)))
        for i, it in enumerate(SHOP_ITEMS):
            r = pygame.Rect(142 + i * 282, y + 8, 274, 88)
            self.card(r)
            txt(it["name"], r.x + 12, r.y + 6, FONT_S, C_GOLD)
            txt_fit(it["desc"], r.x + 12, r.y + 24, r.w - 24, (FONT_S,), C_TXT)
            txt(f"Tens: {self.sv['items'].get(it['id'], 0)}", r.x + 12, r.y + 40, FONT_S, (176, 166, 140))
            self.ui_button(pygame.Rect(r.x + 12, r.y + 56, r.w - 24, 26), f"x{it['n']}  {it['cost']} pol·len",
                           (lambda k=it["id"]: self.buy_item(k)), ph >= it["cost"], FONT_S)
        # --- categoria 4: equip
        y += 110
        self.shelf(y, 104, "EQUIP", lambda x, yy: draw_gear(x, yy, 14))
        r = pygame.Rect(142, y + 8, 414, 88)
        self.card(r)
        txt("6a abella a la batalla", r.x + 12, r.y + 8, FONT, C_GOLD)
        txt("Porta una abella més a l'equip", r.x + 12, r.y + 34, FONT_S, C_TXT)
        self.ui_button(pygame.Rect(r.right - 190, r.y + 44, 178, 38), "DESBLOQUEJADA" if self.sv["slot6"] else f"{SHOP_SLOT_COST} pol·len",
                       self.buy_slot, (not self.sv["slot6"]) and ph >= SHOP_SLOT_COST, FONT_S)
        r = pygame.Rect(566, y + 8, 414, 88)
        self.card(r)
        txt(f"Fragments d'ambre: {self.sv['frag']}  (s'obtenen amb abelles duplicades)", r.x + 12, r.y + 8, FONT_S, C_GOLD)
        for i, (rar, nm) in enumerate((("common", "Comuna"), ("rare", "Rara"), ("legend", "Llegend."))):
            self.ui_button(pygame.Rect(r.x + 10 + i * 133, r.y + 36, 126, 44), f"{nm} {FRAG_COST[rar]}", (lambda rr=rar: self.craft_bee(rr)),
                           self.sv["frag"] >= FRAG_COST[rar], FONT_S)

    # --- MILLORES DEL RUSC
    def draw_hive(self):
        self.chrome("Millores del Rusc", theme="hive")
        cards = [dict(id="cannon", name="Trompa de pol·len", desc="Més dany i menys recàrrega", mx=MAX_CANNON)] + \
                [dict(id=u["id"], name=u["name"], desc=u["desc"], mx=HIVE_MAX) for u in HIVE_UPG]
        for i, cd in enumerate(cards):
            col, row = i % 3, i // 3
            r = pygame.Rect(14 + col * 326, 56 + row * 104, 318, 96)
            self.card(r)
            lv = self.sv["cannon"] if cd["id"] == "cannon" else self.hive_lv(cd["id"])
            txt(cd["name"], r.x + 10, r.y + 6, FONT, C_GOLD)
            txt(cd["desc"], r.x + 10, r.y + 30, FONT_S, C_TXT)
            for k in range(cd["mx"]):
                pw = (r.w - 140) // cd["mx"]
                pygame.draw.rect(screen, C_GOLD if k < lv else (60, 50, 40), (r.x + 10 + k * pw, r.y + 54, pw - 3, 10))
            txt(f"Nv {lv}/{cd['mx']}", r.x + 10, r.y + 70, FONT_S, C_TXT)
            if cd["id"] == "swarm" and self.sv["deck"]:
                sk = self.sv.get("swarm_key")
                sk = sk if sk in self.sv["deck"] else min(self.sv["deck"], key=lambda k: BEE_BY_KEY[k]["cost"])
                self.ui_button(pygame.Rect(r.x + 74, r.y + 68, 104, 22), ellipsize(BEE_BY_KEY[sk]["name"], FONT_S, 96),
                               self.cycle_swarm, True, FONT_S)
            if lv >= cd["mx"]:
                self.ui_button(pygame.Rect(r.right - 122, r.y + 50, 110, 38), "MÀXIM", lambda: None, False, FONT_S)
            else:
                cost = self.cannon_cost() if cd["id"] == "cannon" else self.hive_cost(cd["id"])
                self.ui_button(pygame.Rect(r.right - 122, r.y + 50, 110, 38), f"{cost} mel", (lambda k=cd["id"]: self.buy_hive(k)),
                               self.sv["mel"] >= cost, FONT_S)

        tier = hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
        xp=hive_evolution.points(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
        txt("Rusc Nv "+str(tier+1)+" · "+str(xp)+" XP",W-320,H-32,FONT_S,C_GOLD,center=True)
        txt("Guanya XP i potencia l’avantatge del rusc",W-320,H-15,FONT_S,C_TXT,center=True)
        self.ui_button(pygame.Rect(W-170,H-42,154,36),"Evolució visual",lambda:self.go("hive_evolution"),True,FONT_S)

    def draw_great_hive(self):great_hive.draw(self,globals())

    def draw_hive_evolution(self):
        hive_evolution.draw(self,globals())

    def draw_newbee(self):
        key, back = self.newbee
        b = BEE_BY_KEY[key]
        screen.blit(self.hexbg("capsules"), (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 8, 6, 170))
        screen.blit(veil, (0, 0))
        col = RAR_COL[b["rarity"]]
        for k in range(4):
            rad = 250 + k * 26 + int((0.5 + 0.5 * math.sin(self.anim * 4)) * 10)
            gl = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            pygame.draw.circle(gl, col + (24,), (rad, rad), rad)
            screen.blit(gl, (W // 2 - rad, 260 - rad))
        r = pygame.Rect(W // 2 - 200, 50, 400, 410)
        self.card(r, b["rarity"], hl=True)
        txt("NOVA ABELLA!", r.centerx, r.y + 28, FONT_M, C_GOLD, center=True)
        big = fit(anim_img(IMG["ally_" + key], self.anim, 6), 320, 180)
        screen.blit(big, big.get_rect(center=(r.centerx, r.y + 150 + math.sin(self.anim * 3) * 6)))
        txt(b["name"], r.centerx, r.y + 262, FONT_M, C_TXT, center=True)
        txt(f"{RAR_NAME[b['rarity']]}  |  {b['role']}", r.centerx, r.y + 296, FONT, RAR_COL[b["rarity"]], center=True)
        txt(STYLE_NAME[b["style"]], r.centerx, r.y + 322, FONT_S, C_GOLD, center=True)
        for j,line in enumerate(wrap_text(b["desc"],FONT_S,r.w-32)[:2]):
            txt(line,r.centerx,r.y+344+j*17,FONT_S,C_TXT,center=True)
        self.ui_button(pygame.Rect(r.x + 90, r.bottom - 52, r.w - 180, 40), "Continua", lambda: self.go(back), True, FONT, "primary")

    # ======================= HISTÒRIA INICIAL
    def story_list(self):
        scenes={"intro": INTRO_SCENES, "win": WIN_SCENES, "lose": LOSE_SCENES, "finale": FINALE_SCENES}[self.story_kind]
        return loc.story(self.story_kind,scenes)

    def story_music(self):
        i = self.intro_scene()[0]
        if self.story_kind == "intro":
            return INTRO_MUSIC[min(i, len(INTRO_MUSIC) - 1)]
        if self.story_kind in ("win", "finale"):
            return "epic" if i < 2 else "calm"
        return "boss" if i == 0 else "tense"

    def start_story(self, kind):
        self.story_kind = kind
        self.intro_t = 0.0
        self.intro_i = 0
        self.intro_full = False
        self.intro_replay = False
        self.go("intro")
        self.intro_enter()

    def intro_scene(self):
        k = min(self.intro_i, len(self.story_list()) - 1)
        return k, self.intro_t, self.story_list()[k][0]

    def intro_enter(self):
        lst = self.story_list()
        sound = lst[min(self.intro_i, len(lst) - 1)][2].get("snd")
        if sound:
            sfx(sound)

    def intro_advance(self):
        """1r clic: mostra tot el text. 2n clic: passa a l'escena següent."""
        full = self.story_list()[self.intro_i][1]
        if full and not self.intro_full and int(self.intro_t * 32) < len(full):
            self.intro_full = True
            return
        if self.intro_i + 1 >= len(self.story_list()):
            self.finish_intro()
            return
        self.intro_i += 1
        self.intro_t = 0.0
        self.intro_full = False
        self.intro_enter()

    def start_intro(self, replay=False, back="help"):
        self.story_kind = "intro"
        self.story_back = back
        self.intro_t = 0.0
        self.intro_i = 0
        self.intro_full = False
        self.intro_replay = replay
        self.go("intro")
        self.intro_enter()

    def finish_intro(self):
        if self.state != "intro" and not self.trans:
            return
        if self.story_kind in ("win", "finale"):
            self.go("win")
            return
        if self.story_kind == "lose":
            self.go("base")
            return
        self.sv["intro_done"] = True
        self.save()
        if self.intro_replay:
            self.go(self.story_back)
        else:
            self.start_tutorial()

    def start_tutorial(self, replay=False, back="help"):
        self.story_back = back
        self.tut_i = 0
        self.tut_state = {}
        self.tut_done = [False] * len(TUT_CARDS)
        self.tut_replay = replay
        self.go("tutorial")

    def finish_tutorial(self):
        self.sv["tut_done"] = True
        self.save()
        self.go(self.story_back if self.tut_replay else "title")

    def story_key(self, key):
        if self.state == "intro":
            if key == pygame.K_ESCAPE:
                self.finish_intro()
            elif key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_RIGHT):
                self.intro_advance()
        elif self.state == "tutorial":
            if key == pygame.K_ESCAPE:
                self.finish_tutorial()
            elif key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_RIGHT):
                self.tut_step(1)
            elif key == pygame.K_LEFT:
                self.tut_step(-1)

    def _bg(self, name, alpha=255):
        if alpha >= 255:
            for lay in ("_sky", "_mid", "_ground"):
                screen.blit(IMG[name + lay], (0, 0))
            return
        tmp = pygame.Surface((W, H))
        for lay in ("_sky", "_mid", "_ground"):
            tmp.blit(IMG[name + lay], (0, 0))
        tmp.set_alpha(max(0, min(255, int(alpha))))
        screen.blit(tmp, (0, 0))

    def _veil(self, a, col=(6, 10, 46)):
        if a > 0.01:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill(col + (int(min(1.0, a) * 255),))
            screen.blit(ov, (0, 0))

    def _walker(self, key, x, y, w, h, enemy=False, rate=12):
        frames = IMG[("enemy_" if enemy else "ally_") + key]
        im = fit(anim_img(frames, self.anim, rate, hash(key) % 5), w, h)
        screen.blit(im, im.get_rect(midbottom=(x, y)))

    def _glow(self, cx, cy, r, col, alpha):
        g_ = pygame.Surface((int(r * 2), int(r * 2)), pygame.SRCALPHA)
        for k in range(4):
            pygame.draw.circle(g_, col + (max(0, min(255, int(alpha * (k + 1) / 4))),), (int(r), int(r)), int(r * (1 - k * 0.22)))
        screen.blit(g_, (int(cx - r), int(cy - r)))

    def _sil(self, img):
        key = id(img)
        if key not in self.sil_cache:
            self.sil_cache[key] = pygame.mask.from_surface(img).to_surface(setcolor=(12, 8, 16, 255), unsetcolor=(0, 0, 0, 0))
        return self.sil_cache[key]

    def _bubble(self, x, y, who, text, t, who_col=(150, 90, 20), w=310):
        n = int(max(0.0, t - 0.5) * 28)
        if n <= 0:
            return
        lines = wrap_text(text, FONT_S, w - 26)
        h = 30 + 18 * len(lines)
        r = pygame.Rect(int(x - w / 2), int(y - h / 2), w, h)
        pygame.draw.rect(screen, C_BORDER, r.inflate(6, 6), border_radius=12)
        pygame.draw.rect(screen, (252, 246, 228), r, border_radius=10)
        pygame.draw.polygon(screen, C_BORDER, [(x - 14, r.bottom - 1), (x + 18, r.bottom - 1), (x + 30, r.bottom + 22)])
        pygame.draw.polygon(screen, (252, 246, 228), [(x - 10, r.bottom - 2), (x + 14, r.bottom - 2), (x + 26, r.bottom + 17)])
        txt(who, r.x + 12, r.y + 5, FONT_S, who_col, shadow=False)
        left = n
        for i, ln in enumerate(lines):
            part = ln[:max(0, left)]
            left -= len(ln) + 1
            if part:
                txt(part, r.x + 12, r.y + 24 + i * 18, FONT_S, (50, 34, 20), shadow=False)

    def _chapter(self, text, t):
        if t > 3.4:
            return
        a = min(1.0, t / 0.5) * min(1.0, (3.4 - t) / 0.7)
        band = pygame.Surface((W, 92), pygame.SRCALPHA)
        band.fill((0, 0, 0, int(150 * a)))
        screen.blit(band, (0, 150))
        img = FONT_B.render(text, True, (255, 232, 160))
        img.set_alpha(int(255 * a))
        screen.blit(img, img.get_rect(center=(W // 2, 196)))

    def _vignette(self):
        if self.vig is None:
            v = pygame.Surface((W, UI_Y), pygame.SRCALPHA)
            for i in range(30):
                pygame.draw.rect(v, (0, 0, 0, int(150 * (1 - i / 30.0) ** 2)), (i * 5, i * 3, W - i * 10, UI_Y - i * 6), 6)
            self.vig = v
        screen.blit(self.vig, (0, 0))

    def _ambient(self, kind, t):
        if kind == "embers":
            return self._embers(t)
        for x, y, ph, sp in self.amb[:30]:
            if kind == "snow":
                pygame.draw.rect(screen, (240, 246, 252), (int((x + 14 * math.sin(t * 0.6 + ph)) % W), int((y * 1.1 + t * 38 * sp) % UI_Y), 2, 2))
            elif kind == "spores":
                k = 0.5 + 0.5 * math.sin(t * sp + ph)
                pygame.draw.rect(screen, (int(150 * k), int(210 * k), int(120 * k)),
                                 (int(x + 20 * math.sin(t * 0.5 + ph)), int(60 + (y - t * 12 * sp) % 330), 3, 3))
            elif kind == "dust":
                pygame.draw.rect(screen, (222, 196, 154), (int((x + t * 70 * sp) % W), int(330 + y % 80), 3, 1))
            else:
                k = 0.5 + 0.5 * math.sin(t * 3 * sp + ph)
                pygame.draw.rect(screen, (int(255 * k), int(250 * k), int(210 * k)), (int(x), int(100 + y % 220), 2, 2))

    def _embers(self, t, col=(255, 150, 60), n=26):
        for k, (x, y, ph, sp) in enumerate(self.amb[:n]):
            py = UI_Y - ((t * 40 * sp + y) % (UI_Y - 30))
            fade = max(0.0, min(1.0, (py - 20) / 200))
            c = (int(col[0] * fade), int(col[1] * fade), int(col[2] * fade))
            pygame.draw.rect(screen, c, (int(x + 18 * math.sin(t * 0.8 + ph)), int(py), 3, 3))

    def _intro_scene_draw(self, sc, t, d):
        a = self.anim
        hive = IMG["base_hive"]
        hx, hy = 70, GROUND + 28 - hive.get_height()
        flashes = self.sv["opts"].get("flashes", True)
        if sc == 0:
            self._bg("bg_meadow")
            self._glow(150, 70, 100, (255, 236, 150), 90)
            for i in range(3):
                screen.blit(IMG["cloud_%d" % i], (((t * (6 + i * 4) + i * 420) % (W + 380)) - 190, 26 + i * 46))
            screen.blit(hive, (hx, hy))
            for i, k in enumerate(("honey", "bumble", "leafcutter", "carpenter", "orchid", "sweat")):
                x = 300 + i * 120 + 70 * math.sin(t * 1.1 + i)
                y = 170 + (i * 47) % 150 + 22 * math.sin(t * 2 + i)
                self._walker(k, x, y, 74, 54, rate=14)
            for x, y, ph, sp in self.amb[:22]:
                pygame.draw.rect(screen, (250, 238, 170), (int((x + t * 14 * sp) % W), int(240 + y % 160 + 8 * math.sin(t + ph)), 3, 3))
        elif sc == 1:
            self._bg("bg_meadow")
            screen.blit(hive, (hx, hy))
            self._glow(190, 170, 130, (255, 214, 90), 60 + 25 * math.sin(a * 2))
            for i, k in enumerate(("honey", "bumble", "leafcutter", "carpenter", "orchid", "sweat")):
                ang = a * 0.8 + i * 1.05
                self._walker(k, 190 + math.cos(ang) * 190, 190 + math.sin(ang * 1.3) * 50, 68, 50, rate=14)
            self._walker("queen", 190, 205 + math.sin(a * 2) * 6, 170, 124, rate=8)
            self._bubble(390, 80, "Reina Melissa", "Cuideu-vos les unes de les altres, filles meves.", t)
        elif sc == 2:
            self._bg("bg_meadow")
            self._veil(min(0.85, 0.3 + t / 5.0 * 0.55))
            screen.blit(hive, (hx, hy))
            for i in range(6):
                x = (i * 230 + t * 20) % (W + 300) - 150
                cl = pygame.Surface((300, 110), pygame.SRCALPHA)
                pygame.draw.ellipse(cl, (14, 12, 24, 190), (0, 30, 300, 70))
                pygame.draw.ellipse(cl, (22, 18, 34, 190), (40, 0, 200, 70))
                screen.blit(cl, (int(x), 10 + (i % 3) * 36))
            q0 = IMG["base_queen_0"]
            q0 = q0[0] if isinstance(q0, list) else q0
            qs = self._sil(fit(q0, 260, 220))
            screen.blit(qs, qs.get_rect(midbottom=(W - 150, 300)))
            for i in range(9):
                x = (W + 60 + i * 100 - t * 85) % (W + 500) - 100
                y = 70 + (i * 53) % 190 + 14 * math.sin(a * 3 + i)
                sl = self._sil(fit(IMG["enemy_wasp"][int(a * 14 + i) % len(IMG["enemy_wasp"])], 64, 44))
                screen.blit(sl, sl.get_rect(center=(x, y)))
            tt = t % 5.0
            if 1.5 < tt < 1.85 and flashes:
                fl = pygame.Surface((W, H), pygame.SRCALPHA)
                fl.fill((255, 255, 255, int(220 * (1 - (tt - 1.5) / 0.35))))
                screen.blit(fl, (0, 0))
                bx = 360 + int(t) % 4 * 120
                pygame.draw.lines(screen, (240, 240, 255), False, [(bx, 0), (bx - 22, 80), (bx + 12, 130), (bx - 18, 230)], 4)
        elif sc == 3:
            self._bg("bg_lair")
            self._veil(0.35, (70, 0, 12))
            pulse = 0.5 + 0.5 * math.sin(a * 3)
            self._glow(W // 2 + 40, 215, 250, (255, 40, 30), 50 + 40 * pulse)
            fr = IMG["base_queen_0"]
            fr = fr[int(a * 5) % len(fr)] if isinstance(fr, list) else fr
            vi = fit(fr, 520, 400)
            shk = 3 if int(a * 8) % 2 else -3
            screen.blit(vi, vi.get_rect(center=(W // 2 + 90 + shk, 215 + math.sin(a * 2) * 5)))
            self._bubble(270, 120, "Vespa Reina", "Tota la mel serà meva!", t, (170, 30, 30), 300)
            if t % 4.0 < 0.3 and flashes:
                fl = pygame.Surface((W, H), pygame.SRCALPHA)
                fl.fill((255, 80, 60, int(120 * (1 - (t % 4.0) / 0.3))))
                screen.blit(fl, (0, 0))
        elif sc == 4:
            terr = (("El Bosc Fosc", "bg_forest", ("spider", "beetle", "ant"), "spores"),
                    ("El Desert", "bg_desert", ("scorpion", "locust", "wasp"), "dust"),
                    ("La Platja", "bg_beach", ("crab", "mosquito", "dragonfly"), "sparkle"),
                    ("Les Mines", "bg_mine", ("bat", "termite", "earthworm"), "dust"),
                    ("El Volcà", "bg_volcano", ("fireant", "stag", "hornet"), "embers"),
                    ("La Muntanya Nevada", "bg_snow", ("frostbeetle", "moth", "mantis"), "snow"))
            SLOT = 3.2
            i = int(t / SLOT) % 6
            lt = t - int(t / SLOT) * SLOT
            name, bg, foes, amb = terr[i]
            self._bg(terr[(i - 1) % 6][1])
            self._bg(bg, min(1.0, lt / 0.7) * 255)
            self._veil(0.16, (70, 0, 12))
            self._ambient(amb, t)
            for k, fk in enumerate(foes):
                x = W + 90 + k * 170 - lt * 150            # avancen a poc a poc: es veu què són
                hov = ENEMIES[fk]["hover"]
                y = GROUND + 30 - ((hov * 1.4 + 6 * math.sin(a * 3 + k)) if hov else 0)
                if not hov:
                    sh = shadow_img(86)
                    screen.blit(sh, sh.get_rect(center=(x, GROUND + 32)))
                    for pj in range(3):
                        screen.blit(part_img((200, 184, 150), 4 - pj, 150 - pj * 40),
                                    (int(x + 30 + pj * 16 - 7), int(GROUND + 26 - pj * 3 - 7)))
                self._walker(fk, x, y, 96, 72, True, 7)
                txt(ENEMIES[fk]["name"], x, GROUND + 54, FONT_S, (250, 232, 200), center=True)
            bn = pygame.Rect(W // 2 - 190, 14, 380, 50)
            pygame.draw.rect(screen, C_BORDER, bn.inflate(6, 6), border_radius=10)
            pygame.draw.rect(screen, (70, 20, 18), bn, border_radius=8)
            pygame.draw.rect(screen, (214, 120, 90), bn, 2, border_radius=8)
            txt(name, W // 2, 39, FONT_M, (250, 224, 190), center=True)
            if lt > 1.8:
                txt("CONQUERIT", W // 2, 84, FONT_M, (240, 80, 64), center=True)
            conq = min(MAIN_STAGES, 1 + int(t / SLOT * 3))
            nst = MAIN_STAGES
            for k in range(nst):
                px_ = W // 2 - (nst - 1) * 7 + k * 14
                pygame.draw.circle(screen, C_BORDER, (px_, 118), 6)
                pygame.draw.circle(screen, (230, 70, 60) if k < conq else (84, 64, 54), (px_, 118), 4)
            txt("Territoris conquerits: %d/%d" % (conq, nst), W // 2, 140, FONT_S, (250, 204, 184), center=True)
        elif sc == 5:
            self._bg("bg_meadow")
            self._veil(0.72)
            screen.blit(hive, (hx, hy))
            for k in range(4):
                ph_ = (t * 0.5 + k * 0.25) % 1.0
                smk = pygame.Surface((90, 90), pygame.SRCALPHA)
                pygame.draw.circle(smk, (60, 56, 62, int(110 * (1 - ph_))), (45, 45), 22 + int(ph_ * 22))
                screen.blit(smk, (int(hx + 70 + math.sin(t * 0.6 + k) * 10 - 45), int(hy - 20 - ph_ * 120)))
            self._embers(t, (255, 120, 40), 18)
            self._glow(210, 380, 90, (255, 190, 70), 30 + 20 * math.sin(a * 2))
            self._walker("queen", 210, 392 + math.sin(a * 1.4) * 3, 150, 110, rate=3)
            for i in range(4):
                x = (W + 80 + i * 130 - t * 28) % (W + 300) - 60
                sl = self._sil(fit(IMG["enemy_ant"][int(a * 8 + i) % len(IMG["enemy_ant"])], 70, 50))
                screen.blit(sl, sl.get_rect(midbottom=(x, GROUND + 30)))
        elif sc == 6:
            self._bg("bg_meadow")
            self._veil(max(0.35, 0.72 - t * 0.06))
            beam = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.polygon(beam, (255, 230, 140, 40), [(430, 0), (640, 0), (800, UI_Y), (260, UI_Y)])
            screen.blit(beam, (0, 0))
            fa = max(0.0, 1.0 - t / 7.0)
            self._glow(250, 190, 120, (255, 220, 110), 60 * fa + 20)
            self._walker("queen", 250, 230 + math.sin(a * 2) * 5, 160, 118, rate=8)
            prog = min(1.0, max(0.0, (t - 1.2) / 3.0))
            if prog > 0:
                for k in range(14):
                    p = (prog * 1.2 - k * 0.04) % 1.0
                    if 0 < p < 1:
                        ox = 250 + (560 - 250) * p
                        oy = 200 + (270 - 200) * p - math.sin(p * math.pi) * 60
                        pygame.draw.circle(screen, (255, 236, 150), (int(ox), int(oy)), max(2, int(7 * (1 - p * 0.5))))
            glow_b = 40 + 140 * prog + (60 * math.sin(a * 6) if prog >= 1 else 0)
            self._glow(560, 255, 90 + 40 * prog, (255, 214, 90), max(0, glow_b))
            self._walker("honey", 560, 290 + math.sin(a * 3) * 5, 96 + int(44 * prog), 70 + int(30 * prog), rate=14)
            if t > 4.2:
                pygame.draw.circle(screen, (255, 240, 170), (560, 255), max(2, int(((t - 4.2) * 160) % 220)), 3)
            self._bubble(330, 90, "Reina Melissa", "Només tu pots salvar-nos... Agafa la meva llum.", t, (150, 90, 20), 330)
        elif sc == 7:
            self._bg("bg_meadow")
            self._veil(max(0.0, 0.5 - min(t, d) / d * 0.55), (20, 14, 8))
            screen.blit(hive, (hx, hy))
            glow = pygame.Surface((300, 300), pygame.SRCALPHA)
            for rr, al in ((140, 40), (100, 60), (60, 80)):
                pygame.draw.circle(glow, (255, 220, 110, int(al * min(1.0, t / 2.0))), (150, 150), rr)
            screen.blit(glow, (140 - 150 + 70, GROUND - 110 - 150 + 40))
            ks = ("honey", "bumble", "carpenter", "mason", "orchid", "arctic", "nurse", "sweat")
            e = min(1.0, t / 3.2)
            e = 1 - (1 - e) ** 2
            for i, k in enumerate(ks):
                sx = W + 60 if i % 2 else -60
                sy = 60 + (i * 41) % 200
                tx_ = 170 + (i % 4) * 78 + 60 * math.sin(a * 1.4 + i) * e
                ty_ = 190 + (i // 4) * 80 + 14 * math.sin(a * 2 + i)
                self._walker(k, sx + (tx_ - sx) * e, sy + (ty_ - sy) * e, 80, 60, rate=14)
            if t > 2.0:
                self._walker("queen", 300, 150 + math.sin(a * 2) * 6, 130, 96, rate=10)
        elif sc == 8:
            self._bg("bg_meadow")
            self._veil(0.5, (20, 14, 8))
            nst = MAIN_STAGES
            pts = [(60 + i * 38, 300 + 80 * math.sin(i * 0.55)) for i in range(nst)]
            for k in range(nst - 1):
                pygame.draw.line(screen, (60, 40, 20), pts[k], pts[k + 1], 7)
                pygame.draw.line(screen, (214, 176, 98), pts[k], pts[k + 1], 3)
            lit = min(nst, int(t / (d * 0.75) * nst) + 1)
            for k, p in enumerate(pts):
                pygame.draw.circle(screen, C_BORDER, (int(p[0]), int(p[1])), 12)
                pygame.draw.circle(screen, (240, 200, 70) if k < lit else (90, 78, 60), (int(p[0]), int(p[1])), 9)
            p = pts[lit - 1]
            self._walker("honey", p[0], p[1] - 14 + math.sin(a * 6) * 3, 56, 42, rate=14)
            q0 = IMG["base_queen_0"]
            qi = fit(q0[0] if isinstance(q0, list) else q0, 230, 190)
            qa = min(1.0, max(0.0, (t - 3.0) / 1.5))
            if qa > 0:
                tmp = qi.copy()
                tmp.set_alpha(int(255 * qa))
                screen.blit(tmp, tmp.get_rect(center=(W - 130, 150)))
        else:
            self._bg("bg_meadow")
            if self.logo is None:
                self.logo = self.build_logo()
            self._glow(W // 2, 220, 300, (255, 214, 90), 70)
            screen.blit(self.logo, self.logo.get_rect(center=(W // 2, 220 + math.sin(a * 1.6) * 4)))
            for i, k in enumerate(("honey", "bumble", "carpenter", "sweat", "orchid", "leafcutter")):
                x = ((a * (46 + i * 9) + i * 190) % (W + 200)) - 100
                self._walker(k, x, 360 + 30 * math.sin(a * 2 + i) - (i % 3) * 40, 70, 50, rate=14)
        self._vignette()
        self._veil(max(0.0, 1.0 - t / 0.6), (0, 0, 0))     # entrada des del negre

    def _end_scene_draw(self, kind, sc, t, d):
        a = self.anim
        hive = IMG["base_hive"]
        hx, hy = 70, GROUND + 28 - hive.get_height()
        flashes = self.sv["opts"].get("flashes", True)
        if kind == "win":
            if sc == 0:                                   # la Reina esclata
                self._bg("bg_lair")
                self._veil(0.25, (70, 0, 12))
                fr = IMG["base_queen_2"]
                fr = fr[int(a * 6) % len(fr)] if isinstance(fr, list) else fr
                vi = fit(fr, 520, 400)
                amp = 5 * max(0.0, 1 - t / 3.5)
                tmp = vi.copy()
                tmp.set_alpha(int(255 * max(0.0, 1 - max(0.0, t - 2.4) / 2.2)))
                screen.blit(tmp, tmp.get_rect(center=(W // 2 + random.uniform(-amp, amp), 215 + random.uniform(-amp, amp))))
                if t < 5.0:
                    for k in range(46):
                        ang = k * 0.137 + 0.4
                        sp_ = 80 + (k * 37) % 260
                        px = W // 2 + math.cos(ang) * sp_ * min(t, 3.0) * 0.9
                        py = 215 + math.sin(ang) * sp_ * min(t, 3.0) * 0.7 + 60 * min(t, 3.0) ** 2 * 0.3
                        col = ((255, 220, 90), (255, 140, 50), (255, 250, 230))[k % 3]
                        pygame.draw.circle(screen, col, (int(px), int(py)), max(1, int(7 * max(0.0, 1 - t / 4.5))))
                    pygame.draw.circle(screen, (255, 240, 200), (W // 2, 215), max(2, int((t * 240) % 520)), 4)
                    if flashes:
                        fl = pygame.Surface((W, H), pygame.SRCALPHA)
                        fl.fill((255, 250, 230, int(190 * max(0.0, 1 - ((t * 2.2) % 1.0) / 0.35))))
                        screen.blit(fl, (0, 0))
            elif sc == 1:                                 # el cel s'aclareix
                self._bg("bg_meadow")
                self._glow(150, 70, 120, (255, 236, 150), 110)
                for i in range(3):
                    screen.blit(IMG["cloud_%d" % i], (((t * (6 + i * 4) + i * 420) % (W + 380)) - 190, 26 + i * 46))
                screen.blit(hive, (hx, hy))
                for i, k in enumerate(("honey", "bumble", "carpenter", "mason", "orchid", "arctic", "nurse", "sweat", "killer", "queen")):
                    ang = a * 0.7 + i * 0.63
                    self._walker(k, 520 + math.cos(ang) * 300, 190 + math.sin(ang * 1.4) * 70 + 14 * math.sin(a * 5 + i), 78, 58, rate=14)
                conf = ((236, 200, 70), (220, 90, 70), (96, 170, 220), (120, 200, 110), (230, 140, 200), (250, 250, 240))
                for i, (x, y, ph, sp) in enumerate(self.amb):
                    px = (x * 1.3 + 40 * math.sin(a * 1.7 + ph)) % W
                    py = ((y * 1.7 + a * 90 * sp) % (UI_Y + 40)) - 20
                    pygame.draw.rect(screen, conf[i % 6], (int(px), int(py), 6, 10))
            elif sc == 2:                                 # la Flor és coronada
                self._bg("bg_meadow")
                screen.blit(hive, (hx, hy))
                beam = pygame.Surface((W, H), pygame.SRCALPHA)
                pygame.draw.polygon(beam, (255, 230, 140, 46), [(480, 0), (680, 0), (820, UI_Y), (330, UI_Y)])
                screen.blit(beam, (0, 0))
                self._glow(300, 250, 120, (255, 214, 90), 70)
                self._walker("queen", 300, 300 + math.sin(a * 2) * 5, 170, 124, rate=8)
                self._glow(580, 250, 130, (255, 236, 150), 90 + 40 * math.sin(a * 4))
                by = 310 + math.sin(a * 3) * 5
                self._walker("honey", 580, by, 150, 110, rate=14)
                cy_ = by - 112
                pygame.draw.polygon(screen, (60, 40, 8), [(556, cy_ + 2), (556, cy_ - 22), (568, cy_ - 10), (580, cy_ - 28), (592, cy_ - 10), (604, cy_ - 22), (604, cy_ + 2)])
                pygame.draw.polygon(screen, (250, 206, 70), [(559, cy_), (559, cy_ - 18), (569, cy_ - 8), (580, cy_ - 24), (591, cy_ - 8), (601, cy_ - 18), (601, cy_)])
                for gx, gc in ((569, (220, 60, 60)), (580, (90, 200, 230)), (591, (120, 220, 120))):
                    pygame.draw.circle(screen, gc, (gx, int(cy_ - 4)), 3)
                for k in range(16):
                    ang = a * 1.3 + k * 0.4
                    pygame.draw.rect(screen, (255, 244, 180), (int(580 + math.cos(ang) * (70 + 20 * math.sin(a + k))), int(by - 60 + math.sin(ang) * 60), 3, 3))
                self._bubble(300, 110, "Reina Melissa", "Has salvat el nostre món, Flor. La llum sempre va ser teva.", t, (150, 90, 20), 340)
            elif sc == 3:                                 # l'ou negre i la Cria Reial
                self._bg("bg_meadow")
                self._veil(0.55, (40, 10, 30))
                self._embers(t, (200, 80, 255), 18)
                ex_, ey_ = W // 2, GROUND + 6
                hatch = 0.0  # l’ou encara no eclosiona en aquesta escena
                if hatch < 1.0:
                    shk = math.sin(t * 40) * min(4.0, t) * (1 - hatch)
                    self._glow(ex_, ey_ - 30, 90, (255, 50, 80), 40 + 30 * min(1.0, t / 3.0))
                    pygame.draw.ellipse(screen, (10, 6, 16), (ex_ - 30 + shk, ey_ - 66, 60, 78))
                    pygame.draw.ellipse(screen, (60, 28, 70), (ex_ - 30 + shk, ey_ - 66, 60, 78), 3)
                    pygame.draw.ellipse(screen, (110, 70, 130), (ex_ - 18 + shk, ey_ - 56, 14, 26))
                    for k in range(min(5, int(t * 1.6))):
                        pygame.draw.line(screen, (255, 60, 70), (ex_ - 12 + shk + k * 5, ey_ - 50 + k * 8), (ex_ + 6 + shk + k * 3, ey_ - 36 + k * 9), 2)
                else:
                    self._glow(ex_, ey_ - 40, 130, (255, 60, 90), 70)
                    self._walker("royal_spawn", ex_ - 120 + (t - 3.4) * 60, GROUND + 28, 150, 110, True, 8)
                if hatch >= 1.0 and int(a * 2) % 2 == 0:
                    txt("NOU ENEMIC DESBLOQUEJAT: Cria Reial", W // 2, 70, FONT_M, (255, 120, 110), center=True)
                    txt("(apareix a Supervivència i al Bestiari)", W // 2, 100, FONT_S, (250, 200, 190), center=True)
            else:
                self._bg("bg_meadow")
                self._veil(0.28, (255, 140, 60))
                if self.logo is None:
                    self.logo = self.build_logo()
                self._glow(W // 2, 200, 300, (255, 214, 90), 70)
                screen.blit(self.logo, self.logo.get_rect(center=(W // 2, 190 + math.sin(a * 1.6) * 4)))
                for i, k in enumerate(("honey", "bumble", "carpenter", "sweat", "orchid", "leafcutter", "queen")):
                    x = ((a * (46 + i * 9) + i * 170) % (W + 200)) - 100
                    self._walker(k, x, 380 + 24 * math.sin(a * 2 + i) - (i % 3) * 36, 70, 50, rate=14)
                if sc == 4:
                    txt(expansion.L("Capítol II · L’ou reial","Chapter II · The royal egg"), W // 2, 330, FONT_M, (255, 240, 200), center=True)
        elif kind == "finale":
            if sc == 0:                                   # la papallona es desfà en llum
                self._bg("bg_ash")
                self._veil(0.3, (40, 10, 50))
                fade = max(0.0, 1.0 - max(0.0, t - 6.5) / 2.5)
                self._glow(W // 2, 220, 200 + 60 * math.sin(a * 3), (255, 120, 220), 70 * fade + 20)
                if fade > 0:
                    frames_ = IMG["enemy_royal_butterfly"]
                    im = fit(anim_img(frames_, a, 12), 340, 260)
                    tmp = im.copy()
                    tmp.set_alpha(int(255 * fade))
                    screen.blit(tmp, tmp.get_rect(center=(W // 2, 220 + math.sin(a * 2) * 10)))
                for k in range(60):
                    ang = k * 0.21
                    r_ = (t * (50 + (k * 17) % 120)) % 420
                    col = ((255, 190, 240), (255, 230, 120), (190, 200, 255))[k % 3]
                    pygame.draw.circle(screen, col, (int(W // 2 + math.cos(ang) * r_), int(220 + math.sin(ang) * r_ * 0.8)), max(1, int(5 * (1 - r_ / 420.0))))
                if flashes:
                    fl = pygame.Surface((W, H), pygame.SRCALPHA)
                    fl.fill((255, 250, 235, int(200 * max(0.0, 1 - (t - 2.0) / 0.6)) if 2.0 <= t < 2.6 else 0))
                    screen.blit(fl, (0, 0))
            elif sc == 1:                                 # el niu s'esfondra
                self._bg("bg_ash")
                self._veil(0.25, (60, 20, 20))
                ob = IMG["base_obelisk"]
                ob = ob[0] if isinstance(ob, list) else ob
                sink = min(1.0, t / 5.0) * 120
                screen.blit(ob, ob.get_rect(midbottom=(W // 2 + random.uniform(-2, 2), GROUND + 30 + sink)))
                for k in range(26):
                    px = W // 2 - 140 + (k * 53) % 280
                    py = (GROUND - 100 + (t * (90 + (k * 31) % 80) + k * 40) % 220)
                    pygame.draw.rect(screen, (96, 84, 76), (int(px), int(py), 5, 5))
                self._embers(t, (255, 140, 60), 26)
            elif sc == 2:                                 # Melissa sends Flor underground
                self._bg("bg_meadow")
                self._veil(.16,(37,29,25))
                screen.blit(hive,(hx,hy))
                self._glow(325,210,150,(255,214,90),62)
                self._walker("queen",325,340+math.sin(a*2)*4,250,180,rate=8)
                for k,x in (("honey",640),("scout",800)):
                    fr=IMG["ally_"+k];im=fit(pygame.transform.flip(anim_img(fr,a,10),True,False),185,140)
                    screen.blit(im,im.get_rect(midbottom=(x,335+int(math.sin(a*2)*5))))
                self._bubble(330,105,"Melissa",expansion.L("Seguiu les vespes fins a l’ou veritable.","Follow the wasps to the true egg."),t,(150,90,20),365)
            elif sc == 3:                                 # una llavor negra batega
                self._bg("bg_empire_40")
                self._veil(0.6, (30, 8, 30))
                self._embers(t, (190, 70, 255), 20)
                pl = 0.5 + 0.5 * math.sin(a * 3)
                self._glow(W // 2, GROUND, 90 + 20 * pl, (255, 50, 80), 50 + 40 * pl)
                pygame.draw.ellipse(screen, (12, 8, 20), (W // 2 - 30, GROUND - 66 - 3 * pl, 60, 78 + 6 * pl))
                pygame.draw.ellipse(screen, (67, 36, 82), (W // 2 - 30, GROUND - 66 - 3 * pl, 60, 78 + 6 * pl), 3)
                pygame.draw.ellipse(screen, (123, 81, 148), (W // 2 - 18, GROUND - 56, 14, 26))
                pygame.draw.line(screen,(200,145,185),(W//2-3,GROUND-55),(W//2+6,GROUND-28),2)
            else:
                self._bg("bg_meadow")
                self._veil(0.28, (255, 140, 60))
                if self.logo is None:
                    self.logo = self.build_logo()
                self._glow(W // 2, 200, 300, (255, 214, 90), 70)
                screen.blit(self.logo, self.logo.get_rect(center=(W // 2, 190 + math.sin(a * 1.6) * 4)))
                txt(expansion.L("La guerra continua...","The war continues..."), W // 2, 330, FONT_M, (255, 240, 200), center=True)
        else:                                             # DERROTA
            if sc == 0:
                self._bg("bg_meadow")
                self._veil(0.82, (30, 0, 10))
                shk = random.uniform(-2, 2)
                screen.blit(hive, (hx + shk, hy))
                self._embers(t, (255, 90, 40), 26)
                for k in range(4):
                    ph_ = (t * 0.5 + k * 0.25) % 1.0
                    smk = pygame.Surface((90, 90), pygame.SRCALPHA)
                    pygame.draw.circle(smk, (60, 56, 62, int(120 * (1 - ph_))), (45, 45), 22 + int(ph_ * 24))
                    screen.blit(smk, (int(hx + 60 + k * 16 - 45), int(hy - 20 - ph_ * 130)))
                q0 = IMG["base_queen_0"]
                q0 = q0[0] if isinstance(q0, list) else q0
                qs = self._sil(fit(q0, 420, 340))
                screen.blit(qs, qs.get_rect(center=(W - 230, 200 + math.sin(a * 5) * 6)))
                for ex_ in (-34, 34):
                    pygame.draw.circle(screen, (255, 50, 40), (W - 230 + ex_, 150), 6 + int(2 * math.sin(a * 6)))
                if t % 4.0 < 0.3 and flashes:
                    fl = pygame.Surface((W, H), pygame.SRCALPHA)
                    fl.fill((255, 255, 255, int(200 * (1 - (t % 4.0) / 0.3))))
                    screen.blit(fl, (0, 0))
            else:
                self._bg("bg_lair")
                self._veil(0.55, (30, 0, 50))
                keys = (self.captured_now or ["honey"])[:6]
                wave = min(1.0, t / 2.0)
                pygame.draw.circle(screen, (140, 60, 200), (W - 100, 200), int(wave * 1100), 6)
                for i, k in enumerate(keys):
                    x = 140 + i * 140
                    y = 330
                    gl = 0.5 + 0.5 * math.sin(a * 3 + i)
                    self._glow(x, y - 20, 70, (170, 80, 230), 40 + 40 * gl)
                    sl = fit(IMG["sil_" + k], 96, 64)
                    screen.blit(sl, sl.get_rect(center=(x, y - 20)))
                    for bx_ in range(-44, 45, 16):
                        pygame.draw.line(screen, (80, 66, 96), (x + bx_, y - 70), (x + bx_, y + 24), 3)
                    pygame.draw.line(screen, (80, 66, 96), (x - 48, y - 70), (x + 48, y - 70), 4)
                    pygame.draw.line(screen, (80, 66, 96), (x - 48, y + 24), (x + 48, y + 24), 4)
                    txt(loc.tr(BEE_BY_KEY[k]["name"])[:14], x, y + 42, FONT_S, (210, 190, 240), center=True)
                if sc == 2:
                    self._glow(W // 2 + 20, 130, 110, (255, 214, 90), 70)
                    self._walker("honey", W // 2 + 20, 170 + math.sin(a * 3) * 5, 150, 110, rate=14)
                    self._bubble(W // 2 + 40, 40, PROTA, "Les rescatarem, una per una!", t, (150, 90, 20), 330)
        self._vignette()
        self._veil(max(0.0, 1.0 - t / 0.6), (0, 0, 0))

    def draw_intro(self):
        global screen
        sc, t, d = self.intro_scene()
        real = screen
        if self.intro_surf is None:
            self.intro_surf = pygame.Surface((W, UI_Y))
        screen = self.intro_surf            # l'escena es dibuixa a part i no queda tapada pel text
        try:
            if self.story_kind == "intro":
                self._intro_scene_draw(sc, t, d)
            else:
                self._end_scene_draw(self.story_kind, sc, t, d)
        finally:
            screen = real
        screen.fill((26, 18, 10))
        view = pygame.Rect(32, 8, 936, 412)
        pygame.draw.rect(screen, C_BORDER, view.inflate(10, 10))
        z = 1.0 + 0.07 * min(1.0, t / 9.0) + (0.08 * min(1.0, t / 6.0) if sc == 3 else 0.0)
        sw, sh = int(W / z), int(UI_Y / z)
        src = self.intro_surf.subsurface(pygame.Rect((W - sw) // 2, (UI_Y - sh) // 2, sw, sh))
        screen.blit(pygame.transform.smoothscale(src, (view.w, view.h)), view.topleft)
        pygame.draw.rect(screen, (214, 176, 98), view.inflate(6, 6), 2)
        panel = pygame.Rect(32, 430, 936, 100)
        pygame.draw.rect(screen, C_BORDER, panel.inflate(6, 6))
        pygame.draw.rect(screen, (40, 30, 18), panel)
        pygame.draw.rect(screen, (214, 176, 98), panel, 2)
        full = self.story_list()[sc][1]
        n = len(full) if self.intro_full else int(t * 32)
        done = n >= len(full)
        left = n
        for i, ln in enumerate(wrap_text(full, FONT_M, panel.w - 36)[:3]):
            part = ln[:max(0, left)]
            left -= len(ln) + 1
            if part:
                txt(part, panel.x + 18, panel.y + 8 + i * 28, FONT_M, C_TXT)
        if done and int(self.anim * 2) % 2 == 0:
            txt("Clica per continuar  >", panel.right - 16, panel.bottom - 22, FONT_S, (250, 220, 130), right=True)
        elif not done:
            txt("clica per mostrar tot el text", panel.right - 16, panel.bottom - 22, FONT_S, (176, 166, 140), right=True)
        self.ui_button(pygame.Rect(W - 140, 16, 118, 34), "Salta >>", self.finish_intro, True, FONT_S)

    # ======================= TUTORIAL
    def tut_ok(self):
        self.tut_done[self.tut_i] = True

    def tut_do(self, kind, arg=None):
        st = self.tut_state
        a = self.anim
        if kind == "spawn":
            st.setdefault("bees", []).append((a, arg))
            st["bees"] = st["bees"][-8:]
            sfx("buzz")
        elif kind == "wallet":
            st["w"] = min(6, st.get("w", 1) + 1)
            sfx("coin")
        elif kind == "horn":
            st["fire"] = a
            sfx("cannon")
        elif kind == "swarm":
            st["swarm"] = a
            sfx("ability")
        elif kind == "heal":
            st["heal"] = a
            sfx("ability")
        elif kind == "role":
            st["msg"] = "Correcte! El Tanc rep els atacs primer." if arg == "Tanc" else "Gairebé... torna-ho a provar!"
            if arg != "Tanc":
                return
        elif kind == "news":
            st["news"] = True
        elif kind == "rescue":
            st["rescue"] = True
            sfx("magic")
        elif kind == "mut":
            st["mut"] = arg
            sfx("levelup")
        elif kind == "rain":
            st["rain"] = a
            sfx("warn")
        self.tut_ok()

    def tut_step(self, d):
        n = self.tut_i + d
        if d > 0 and not self.tut_done[self.tut_i]:
            self.ui_say("Fes l'acció d'aquesta targeta per continuar")
            return
        if n >= len(TUT_CARDS):
            self.finish_tutorial()
        else:
            self.tut_i = max(0, n)
            self.tut_state = {}

    def tut_bg_click(self):
        if self.tut_done[self.tut_i] or self.tut_i == len(TUT_CARDS) - 1:
            self.tut_step(1)

    def draw_tutorial(self):
        screen.blit(self.hexbg("base"), (0, 0))
        title, lines, hint = TUT_CARDS[self.tut_i]
        pygame.draw.rect(screen, C_WOOD, (0, 0, W, 48))
        pygame.draw.rect(screen, C_WOOD_L, (0, 0, W, 3))
        txt("Tutorial interactiu  %d/%d" % (self.tut_i + 1, len(TUT_CARDS)), 16, 9, FONT_M, C_TXT)
        left = pygame.Rect(30, 62, 440, 346)
        self.card(left)
        self.tut_art(self.tut_i, left)
        right = pygame.Rect(490, 62, 480, 346)
        self.card(right, hl=True)
        txt(title, right.x + 20, right.y + 16, FONT_M, C_GOLD)
        for i, ln in enumerate(lines):
            txt_fit(loc.tr(ln),right.x+20,right.y+64+i*26,right.w-40,(FONT,FONT_S),C_TXT)
        done = self.tut_done[self.tut_i]
        txt_fit(loc.tr("✔ Fet!") if done else expansion.L("Fes-ho: ","Do this: ")+loc.tr(hint),right.x+20,right.bottom-34,right.w-40,(FONT,FONT_S),(150,230,150) if done else (250,220,130))
        n = len(TUT_CARDS)
        for i in range(n):
            pygame.draw.circle(screen, C_GOLD if i == self.tut_i else ((150, 230, 150) if self.tut_done[i] else (90, 78, 60)),
                               (W // 2 - (n - 1) * 10 + i * 20, 430), 6)
        self.ui_button(pygame.Rect(30, 456, 130, 44), "Enrere", lambda: self.tut_step(-1), self.tut_i > 0, FONT)
        last = self.tut_i == n - 1
        self.ui_button(pygame.Rect(W - 190, 456, 160, 44), "Comença!" if last else "Següent", lambda: self.tut_step(1),
                       done or last, FONT)
        self.ui_button(pygame.Rect(W // 2 - 70, 456, 140, 44), "Salta", self.finish_tutorial, True, FONT)

    def tut_art(self, i, r):
        a = self.anim
        st = self.tut_state
        cx, cy = r.centerx, r.centery
        if i == 0:
            for k, key in enumerate(("honey", "bumble", "carpenter")):
                b = pygame.Rect(r.x + 30 + k * 130, r.y + 20, 110, 84)
                button(b, C_BTN)
                ic = fit(evolution_art.icon(IMG,self.sv,key), 72, 44)
                screen.blit(ic, ic.get_rect(center=(b.centerx, b.y + 36)))
                txt("[%d]" % (k + 1), b.x + 6, b.y + 4, FONT_S, C_DARK, shadow=False)
                txt(str(BEE_BY_KEY[key]["cost"]), b.centerx, b.y + 68, FONT, C_DARK, center=True, shadow=False)
                self.btn(b, (lambda key=key: self.tut_do("spawn", key)))
            gy = r.y + 250
            pygame.draw.rect(screen, (96, 130, 70), (r.x + 8, gy, r.w - 16, 40))
            hv = fit(self.hive_img(), 90, 110)
            screen.blit(hv, hv.get_rect(midbottom=(r.x + 60, gy + 38)))
            for t0, key in st.get("bees", []):
                x = r.x + 110 + (a - t0) * 70
                if x < r.right - 20:
                    self._walker(key, x, gy + 38, 60, 44, rate=10)
            txt("Clica un botó per generar una abella", cx, r.bottom - 26, FONT_S, C_TXT, center=True)
        elif i == 1:
            screen.blit(IMG["icon_honey"], (r.x + 40, r.y + 30))
            w = st.get("w", 1)
            txt("Diners", r.x + 90, r.y + 38, FONT_M, C_GOLD)
            txt("+%d/s" % (16 + 6 * (w - 1)), r.x + 330, r.y + 38, FONT_M, (176, 214, 150))
            pygame.draw.rect(screen, (40, 14, 10), (r.x + 40, r.y + 90, 360, 22))
            pygame.draw.rect(screen, C_GOLD, (r.x + 40, r.y + 90, int(360 * ((a * (0.2 + 0.08 * w)) % 1.0)), 22))
            b = pygame.Rect(r.x + 40, r.y + 150, 150, 90)
            button(b, C_BTN)
            txt("[W] Moneder", b.centerx, b.y + 20, FONT_S, C_DARK, center=True, shadow=False)
            txt("Nivell %d" % w, b.centerx, b.y + 46, FONT, C_DARK, center=True, shadow=False)
            txt("%d" % (80 * w), b.centerx, b.y + 70, FONT, C_DARK, center=True, shadow=False)
            self.btn(b, lambda: self.tut_do("wallet"))
            for k, ln in enumerate(("+6 diners/s", "-3% de recàrrega", "+4% de botí")):
                txt("+ " + ln if k else ln, r.x + 220, r.y + 160 + k * 26, FONT, C_TXT)
        elif i == 2:
            hn = fit(IMG["hive_cannon"], 220, 160)
            screen.blit(hn, hn.get_rect(center=(r.x + 120, cy - 30)))
            fire = st.get("fire")
            ex = r.x + 330 + (min(1.0, (a - fire) / 0.7) * 90 if fire else 0)
            self._walker("ant", ex, cy + 70, 80, 60, True, 8)
            if fire and a - fire < 1.0:
                ph = (a - fire)
                for k in range(14):
                    ang = -0.5 + k * 0.08
                    pygame.draw.circle(screen, (244, 214, 90), (int(r.x + 200 + math.cos(ang) * ph * 260), int(cy - 70 + math.sin(ang) * ph * 120 + ph * 60)), max(2, int(6 * (1 - ph))))
            b = pygame.Rect(r.x + 120, r.bottom - 74, 200, 44)
            button(b, C_BTN)
            txt("[ESPAI] Dispara", b.centerx, b.centery, FONT, C_DARK, center=True, shadow=False)
            self.btn(b, lambda: self.tut_do("horn"))
            txt("No fereix la torre: només empeny", cx, r.y + 18, FONT_S, (250, 220, 130), center=True)
        elif i == 3:
            for k, (lab, kind) in enumerate((("[Q] Eixam", "swarm"), ("[E] Cura", "heal"))):
                b = pygame.Rect(r.x + 30, r.y + 40 + k * 140, 170, 44)
                button(b, C_BTN)
                txt(lab, b.centerx, b.centery, FONT, C_DARK, center=True, shadow=False)
                self.btn(b, (lambda kind=kind: self.tut_do(kind)))
            t0 = st.get("swarm")
            if t0:
                for j in range(5):
                    self._walker("honey", r.x + 250 + j * 34 + min(1.0, a - t0) * 60, r.y + 110 + 3 * math.sin(a * 6 + j), 52, 40, rate=12)
            t1 = st.get("heal")
            if t1 and a - t1 < 2.0:
                self._glow(r.x + 300, r.y + 220, 70, (120, 230, 140), 90 * (1 - (a - t1) / 2.0))
                self._walker("honey", r.x + 300, r.y + 250, 70, 50, rate=12)
                txt("+ vida", r.x + 300, r.y + 160 - (a - t1) * 20, FONT, (150, 240, 160), center=True)
            txt("Tria l'abella de l'Eixam al Rusc", cx, r.bottom - 22, FONT_S, C_TXT, center=True)
        elif i == 4:
            txt("Quin rol atreu els atacs enemics?", cx, r.y + 18, FONT, C_GOLD, center=True)
            for k, (role, key) in enumerate((("Tanc", "bumble"), ("Atacant", "honey"), ("Tirador", "mason"), ("Control", "arctic"), ("Suport", "nurse"))):
                y = r.y + 44 + k * 56
                b = pygame.Rect(r.x + 20, y, 400, 48)
                button(b, C_BTN_HOVER if st.get("msg", "").startswith("Correcte") and role == "Tanc" else C_BTN)
                ic = fit(evolution_art.icon(IMG,self.sv,key), 64, 38)
                screen.blit(ic, ic.get_rect(center=(b.x + 40, b.centery)))
                txt(role, b.x + 84, b.y + 6, FONT, C_DARK, shadow=False)
                txt(loc.tr(ROLE_INFO[role])[:34], b.x + 84, b.y + 28, FONT_S, C_DARK, shadow=False)
                self.btn(b, (lambda role=role: self.tut_do("role", role)))
            if st.get("msg"):
                txt(st["msg"], cx, r.bottom - 14, FONT_S, (150, 230, 150) if st["msg"].startswith("Correcte") else (250, 170, 140), center=True)
        elif i == 5:
            nb = pygame.Rect(r.x + 20, r.y + 20, 400, 40)
            self.ui_button(nb, "NOTÍCIES I ESDEVENIMENTS (4)", lambda: self.tut_do("news"), True, FONT)
            if st.get("news"):
                for k, (tt, ds) in enumerate((("Abelles potenciades", "3 abelles +25% vida i atac"), ("Hora feliç", "+40% de mel de 18 a 22 h"),
                                              ("Cap de setmana d'ambre", "doble de fragments"))):
                    rr = pygame.Rect(r.x + 20, r.y + 76 + k * 58, 400, 52)
                    self.card(rr, "legend")
                    txt(tt, rr.x + 10, rr.y + 6, FONT, C_GOLD)
                    txt(ds + "  ->  recompensa: skin", rr.x + 10, rr.y + 30, FONT_S, C_TXT)
            else:
                txt("Clica el botó per veure els esdeveniments", cx, r.y + 150, FONT_S, C_TXT, center=True)
            draw_house(r.x + 60, r.bottom - 60, 22)
            txt("Torres del rusc", r.x + 60, r.bottom - 22, FONT_S, C_TXT, center=True)
            draw_news(r.x + 400, r.bottom - 60, 18)
            txt("Notícies", r.x + 400, r.bottom - 22, FONT_S, C_TXT, center=True)
        elif i == 6:
            c1 = pygame.Rect(r.x + 14, r.y + 14, 196, 300)
            sel = st.get("rescue")
            self.card(c1, "rare", hl=bool(sel))
            sl = fit(IMG["sil_mason"], 150, 90)
            screen.blit(sl, sl.get_rect(center=(c1.centerx, c1.y + 90)))
            for bx_ in range(-80, 81, 20):
                pygame.draw.line(screen, (80, 66, 96), (c1.centerx + bx_, c1.y + 40), (c1.centerx + bx_, c1.y + 140), 3)
            txt("Rescat", c1.centerx, c1.y + 20, FONT_S, C_GOLD, center=True)
            txt("Abella captiva", c1.centerx, c1.y + 160, FONT_S, C_TXT, center=True)
            txt("RESCATANT" if sel else "Clica per triar-la", c1.centerx, c1.y + 190, FONT_S, (150, 230, 150) if sel else (250, 220, 130), center=True)
            pygame.draw.rect(screen, (40, 14, 10), (c1.x + 12, c1.y + 230, c1.w - 24, 14))
            pygame.draw.rect(screen, (170, 90, 220), (c1.x + 12, c1.y + 230, int((c1.w - 24) * (min(1.0, a * 0.1) if sel else 0.1)), 14))
            self.btn(c1, lambda: self.tut_do("rescue"))
            c2 = pygame.Rect(r.x + 226, r.y + 14, 196, 300)
            self.card(c2, "legend")
            ic = fit(IMG["enemy_frog"][0], 120, 80)
            screen.blit(ic, ic.get_rect(center=(c2.centerx, c2.y + 80)))
            txt("El Cau", c2.centerx, c2.y + 20, FONT_S, C_GOLD, center=True)
            txt("Essència 12/40", c2.centerx, c2.y + 150, FONT_S, C_TXT, center=True)
            txt("1500 mel + 12 pol", c2.centerx, c2.y + 176, FONT_S, C_TXT, center=True)
            txt("3 min d'incubació", c2.centerx, c2.y + 200, FONT_S, (176, 166, 140), center=True)
            txt("Aliat salvatge (tecla 7)", c2.centerx, c2.y + 240, FONT_S, (230, 150, 150), center=True)
        elif i == 7:
            sel = st.get("mut")
            for k, (mk, mv) in enumerate(MUTATIONS.items()):
                b = pygame.Rect(r.x + 20, r.y + 20 + k * 84, 400, 74)
                self.card(b, "legend", hl=(sel == mk))
                txt(mv["name"], b.x + 14, b.y + 8, FONT, C_GOLD)
                txt(mv["desc"], b.x + 14, b.y + 36, FONT_S, C_TXT)
                self.btn(b, (lambda mk=mk: self.tut_do("mut", mk)))
            txt("Cal evolucionar l'abella (nivell 15)", cx, r.bottom - 54, FONT_S, C_TXT, center=True)
            txt("Cost: %d mel + %d pol·len" % (MUT_MEL, MUT_POLLEN), cx, r.bottom - 30, FONT_S, (176, 166, 140), center=True)
        elif i == 8:
            gy = r.y + 200
            raining = st.get("rain") and a - st["rain"] < 8.0
            pygame.draw.rect(screen, (96, 130, 70), (r.x + 8, gy, r.w - 16, 60))
            for k in range(4):
                sp = 40 if raining else 80
                x = r.x + 40 + ((a * sp + k * 100) % (r.w - 80))
                self._walker(("honey", "bumble", "carpenter", "sweat")[k], x, gy + 56, 60, 44, rate=8 if raining else 12)
            if raining:
                ov = pygame.Surface((r.w - 16, r.h - 16), pygame.SRCALPHA)
                ov.fill((30, 40, 70, 80))
                screen.blit(ov, (r.x + 8, r.y + 8))
                for k in range(30):
                    px = r.x + 12 + ((k * 53 + a * 140) % (r.w - 24))
                    py = r.y + 12 + ((k * 37 + a * 420) % (r.h - 24))
                    pygame.draw.line(screen, (170, 190, 230), (px, py), (px - 4, py + 12))
            b = pygame.Rect(cx - 100, r.y + 30, 200, 44)
            button(b, C_BTN)
            txt("Fes ploure", b.centerx, b.centery, FONT, C_DARK, center=True, shadow=False)
            self.btn(b, lambda: self.tut_do("rain"))
            txt("Pluja: un bàndol va més lent", cx, r.y + 100, FONT_S, C_TXT, center=True)
            txt("Tempesta: llamps. Boira: menys abast", cx, r.y + 124, FONT_S, C_TXT, center=True)
            txt("(només a l'exterior, mai al cap final)", cx, r.y + 148, FONT_S, (176, 166, 140), center=True)
        else:
            draw_star(cx, cy - 20, 60, True)
            txt("Ja ho tens tot!", cx, cy + 70, FONT_M, C_GOLD, center=True)
            txt("Clica Comença! per jugar", cx, cy + 104, FONT, C_TXT, center=True)
            self.tut_done[self.tut_i] = True

    def draw_rescue(self):
        self.chrome("Rescat d'abelles", theme="base", back_to="base")
        cap = list(self.sv["captured"].items())
        if not cap:
            txt("No tens cap abella captiva.", W // 2, 250, FONT_M, C_TXT, center=True)
            return
        pg_ = self.page_ctl("rpage", (len(cap) + 5) // 6)
        tg = self.sv.get("rescue_target")
        txt("Tria quina rescatar: només l'abella triada avança amb els enemics derrotats" if tg not in self.sv["captured"] else
            "Rescatant: " + BEE_BY_KEY[tg]["name"] + " (clica una altra per canviar)", 24, 54, FONT, (250, 220, 130))
        for idx, (k, prog) in enumerate(cap[pg_ * 6:(pg_ + 1) * 6]):
            b = BEE_BY_KEY[k]
            need = RESCUE_NEED[b["rarity"]]
            col, row = idx % 3, idx // 3
            r = pygame.Rect(14 + col * 326, 84 + row * 202, 318, 192)
            self.card(r, b["rarity"], hl=(k == tg))
            self.btn(r, (lambda k=k: self.set_rescue_target(k)))
            cx, cy = r.centerx, r.y + 76
            self._glow(cx, cy, 80, (170, 80, 230), 30 + 30 * (0.5 + 0.5 * math.sin(self.anim * 3 + idx)))
            sl = fit(IMG["sil_" + k], 230, 130)
            screen.blit(sl, sl.get_rect(center=(cx, cy)))
            for bx_ in range(-110, 111, 22):
                pygame.draw.line(screen, (80, 66, 96), (cx + bx_, cy - 66), (cx + bx_, cy + 66), 3)
            pygame.draw.line(screen, (80, 66, 96), (cx - 114, cy - 66), (cx + 114, cy - 66), 5)
            pygame.draw.line(screen, (80, 66, 96), (cx - 114, cy + 66), (cx + 114, cy + 66), 5)
            txt(loc.tr(b["name"])[:26], r.x + 12, r.y + 6, FONT_S, C_TXT)
            pygame.draw.rect(screen, (40, 14, 10), (r.x + 14, r.bottom - 36, r.w - 28, 14))
            pygame.draw.rect(screen, (170, 90, 220), (r.x + 14, r.bottom - 36, int((r.w - 28) * min(1.0, prog / need)), 14))
            txt(f"{min(prog, need)}/{need} enemics" + ("   RESCATANT" if k == tg else ""), r.centerx, r.bottom - 14, FONT_S,
                (150, 230, 150) if k == tg else C_GOLD, center=True)

    def draw_news(self):
        self.chrome("Notícies i esdeveniments", theme="base", back_to="base")
        evs = sorted(news_events(), key=lambda e: (not e["active"], e["secs"]))
        for i, e in enumerate(evs):
            r = pygame.Rect(16, 58 + i * 106, 968, 98)
            self.card(r, "legend" if e["active"] else None, hl=e["active"])
            txt(e["title"], r.x + 16, r.y + 8, FONT_M, C_GOLD if e["active"] else (170, 160, 140))
            txt(e["desc"], r.x + 16, r.y + 44, FONT, C_TXT)
            tag = ("ACTIU - acaba en " if e["active"] else "Comença en ") + fmt_secs(e["secs"])
            txt(tag, r.x + 16, r.y + 72, FONT_S, (150, 230, 150) if e["active"] else (200, 170, 130))
            if e.get("bees"):
                for k, key in enumerate(e["bees"]):
                    ic = fit(evolution_art.icon(IMG,self.sv,key), 74, 46)
                    screen.blit(ic, ic.get_rect(center=(r.right - 250 + k * 80, r.y + 30)))
            elif e["id"] == "happy":
                screen.blit(IMG["icon_honey"], (r.right - 110, r.y + 8))
            elif e["id"] == "weekend":
                draw_amber(r.right - 80, r.y + 32, 24, (226, 152, 40))
            else:
                draw_gift(r.right - 80, r.y + 32, 20)
            goal, need, sk = EVENT_GOALS[e["id"]]
            if e["active"]:
                prog = self.ev_progress(e["id"])
                done = self.ev_key(e["id"]) in self.sv["ev_claimed"]
                txt(f"Recompensa: aspecte {SKIN_NAME[sk]} - {goal} ({prog}/{need})", r.x + 330, r.y + 72, FONT_S, (250, 220, 150))
                self.ui_button(pygame.Rect(r.right - 150, r.y + 58, 134, 32), "COBRAT" if done else "COBRA",
                               (lambda eid=e["id"]: self.claim_event(eid)), self.ev_claimable(e["id"]), FONT_S, "primary")

    def draw_skins(self):
        self.chrome("Torres del rusc", theme="base", back_to="base")
        page = self.page_ctl("skin_page", (len(SKINS) + 7) // 8)
        txt("Juga amb una torre per millorar-ne l’aspecte i l’avantatge.", W//2, 48, FONT_S,C_GOLD,center=True)
        for i, (k, name, how, adv) in enumerate(SKINS[page * 8:(page + 1) * 8]):
            col, row = i % 4, i // 4
            r = pygame.Rect(12 + col * 247, 58 + row * 214, 237, 204)
            owned = k in self.sv["skins"]
            self.card(r, "legend" if owned else None, hl=(self.sv.get("skin") == k))
            level=hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON,skin=k)
            img = hive_evolution.image(IMG,k,level)
            ic = fit(img, 85, 82)
            screen.blit(ic, ic.get_rect(center=(r.centerx, r.y + 47)))
            xp=hive_evolution.points(self.sv,skin=k)
            target=hive_evolution.STAGES[min(level+1,4)][0]
            label="Nivell màxim" if level==4 else f"{xp}/{target} XP"
            txt(label,r.centerx,r.y+95,FONT_S,C_GOLD if owned else (150,140,124),center=True)
            txt_fit(name+" · Nv "+str(level+1),r.centerx,r.y+112,r.w-12,(FONT,FONT_S),C_GOLD if owned else (150,140,124),center=True)
            for j, ln in enumerate(wrap_text(hive_evolution.bonus_text(k,level), FONT_S, r.w - 16)[:2]):
                txt(ln, r.centerx, r.y + 130 + j * 16, FONT_S, (150, 230, 150) if owned else (140, 150, 140), center=True)
            if owned:
                self.ui_button(pygame.Rect(r.x + 14, r.bottom - 40, r.w - 28, 32), "EQUIPADA" if self.sv.get("skin") == k else "Equipa",
                               (lambda k=k: self.equip_skin(k)), self.sv.get("skin") != k, FONT_S)
            else:
                for j, ln in enumerate(wrap_text(how, FONT_S, r.w - 16)[:2]):
                    txt(ln, r.centerx, r.bottom - 36 + j * 16, FONT_S, (190, 170, 140), center=True)

    def draw_tame(self):
        self.chrome("El Cau: domesticar enemics", theme="base", back_to="base")
        if self.sv["progress"] < MAIN_STAGES:
            txt("Derrota la Vespa Reina per desbloquejar la Cau.", W // 2, 250, FONT_M, C_TXT, center=True)
            return
        job = self.sv.get("tame_job")
        r = pygame.Rect(16, 54, 968, 50)
        self.card(r, "rare" if job else None)
        if job:
            left = max(0, job["end"] - _time.time())
            tot = self.tame_secs(job["key"])
            txt("Incubant: %s  (acaba en %s)" % (ENEMIES[job["key"]]["name"], fmt_secs(left)), r.x + 14, r.y + 6, FONT, C_GOLD)
            pygame.draw.rect(screen, (40, 14, 10), (r.x + 14, r.y + 32, 940, 10))
            pygame.draw.rect(screen, (170, 90, 220), (r.x + 14, r.y + 32, int(940 * (1 - left / tot)), 10))
        else:
            txt("Cap domesticació en curs. Reuneix essència derrotant enemics: cada tipus té la seva.", r.x + 14, r.y + 14, FONT_S, C_TXT)
        cand = self.tame_candidates()
        pg_ = self.page_ctl("tpage", (len(cand) + 7) // 8)
        for idx, eid in enumerate(cand[pg_ * 8:(pg_ + 1) * 8]):
            e = ENEMIES[eid]
            sk = e.get("sprite", eid)
            col, row = idx % 4, idx // 4
            c = pygame.Rect(12 + col * 247, 112 + row * 188, 237, 180)
            tamed = eid in self.sv["tamed"]
            self.card(c, "legend" if self.tame_elite(eid) else "common", hl=(self.sv.get("wild") == eid))
            ic = fit(IMG["enemy_" + sk][0], 90, 56)
            screen.blit(ic, ic.get_rect(center=(c.x + 56, c.y + 52)))
            txt(loc.tr(e["name"])[:24], c.x + 8, c.y + 6, FONT_S, C_TXT)
            have = self.sv["ess"].get(eid, 0)
            need = self.tame_need(eid)
            txt(f"Essència {have}/{need}" if not tamed else f"Essència {have}", c.x + 108, c.y + 34, FONT_S, C_GOLD)
            if tamed:
                loy = self.sv["tamed"][eid]
                txt("Fidelitat: " + "♥" * loy + "·" * (LOYALTY_MAX - loy), c.x + 108, c.y + 54, FONT_S, (230, 120, 130))
                self.ui_button(pygame.Rect(c.x + 8, c.y + 98, c.w - 16, 32), "EQUIPAT" if self.sv.get("wild") == eid else "Equipa com a aliat",
                               (lambda eid=eid: self.equip_wild(eid)), loy > 0, FONT_S)
                self.ui_button(pygame.Rect(c.x + 8, c.y + 138, c.w - 16, 32), f"Alimenta ({FEED_ESS} essència)",
                               (lambda eid=eid: self.feed_tamed(eid)), have >= FEED_ESS and loy < LOYALTY_MAX, FONT_S)
            else:
                mel, pol = self.tame_cost(eid)
                txt(f"{mel} mel + {pol} pol", c.x + 8, c.y + 98 - 18, FONT_S, C_TXT)
                txt("%d min d'incubació" % (self.tame_secs(eid) // 60), c.x + 8, c.y + 98 - 2, FONT_S, (176, 166, 140))
                ok = have >= need and self.sv["mel"] >= mel and self.sv["pollen"] >= pol and not job
                self.ui_button(pygame.Rect(c.x + 8, c.y + 138, c.w - 16, 32), "Domestica", (lambda eid=eid: self.start_tame(eid)), ok, FONT_S)

    def draw_help(self):
        self.chrome("Com es juga", theme="base", back_to="title")
        left = [("Objectiu", ["Destrueix el niu enemic abans que", "ells destrueixin el teu rusc."]),
                ("Abelles i diners", ["Desplega abelles amb les tecles 1–6 (costen diners).", "Els diners pugen sols i en matar.", "W millora el moneder: més ingressos,", "menys recàrrega i més botí."]),
                ("Vespa Reina", ["Si perds contra ella, una abella queda captiva.", "La resta manté el nivell i les millores.", "Rescata-la derrotant enemics (botó Rescat)."]),
                ("Rols", ["Tanc: els enemics l'ataquen primer.", "Atacant: molt dany a prop.", "Tirador: de lluny i toca els voladors.", "Control: alenteix o atordeix. Suport: cura.", "3 rols diferents = +8% de vida."])]
        right = [("Trompa i habilitats", ["ESPAI: trompa de pol·len (dany a tots).", "Q: Eixam (abelles gratis: més si són barates).","E: Cura (abelles i rusc)."]),
                 ("Voladors", ["Les abelles cos a cos fan -30% de dany als", "voladors. Les tiradores no."]),
                 ("Si caus", ["Pots continuar per 30 pol·len: els enemics", "retrocedeixen i tens el moneder ple."]),
                 ("Nit i dia", ["Si el nivell dura molt, es fa de nit i,", "més tard, torna a ser de dia."]),
                 ("Progrés", ["Millora abelles al Taller, evoluciona-les al 15,", "compra millores del Rusc i prova la", "Supervivència infinita."])]
        self.ui_button(pygame.Rect(280, H - 42, 230, 36), "Veure la història", lambda: self.start_intro(True), True, FONT_S)
        self.ui_button(pygame.Rect(520, H - 42, 230, 36), "Veure el tutorial", lambda: self.start_tutorial(True), True, FONT_S)
        for col, items, x in ((0, left, 24), (1, right, 520)):
            y = 62
            for title, lines in items:
                txt(title, x, y, FONT, C_GOLD)
                y += 24
                for ln in lines:
                    txt(ln, x + 8, y, FONT_S, C_TXT)
                    y += 18
                y += 12

    # --- RESULTAT
    def draw_result(self):
        self.draw_play()
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((0, 0, 0, 200))
        screen.blit(s, (0, 0))
        res = self.result
        win = res["win"]
        if win:                                      # confeti per darrere del panell
            conf = ((236, 200, 70), (220, 90, 70), (96, 170, 220), (120, 200, 110), (230, 140, 200), (250, 250, 240))
            for i, (x, y, ph, sp) in enumerate(self.amb):
                px = (x * 1.3 + 40 * math.sin(self.anim * 1.7 + ph)) % W
                py = ((y * 1.7 + self.anim * 90 * sp) % (H + 40)) - 20
                pygame.draw.rect(screen, conf[i % 6], (int(px), int(py), 6, 10))
        panel = pygame.Rect(40, 26, W - 80, 488)
        edge = (222, 184, 74) if win else ((150, 120, 200) if res.get("survival") else (176, 80, 66))
        pygame.draw.rect(screen, C_BORDER, panel.inflate(8, 8), border_radius=14)
        pygame.draw.rect(screen, (44, 36, 30), panel, border_radius=12)
        pygame.draw.rect(screen, edge, panel, 3, border_radius=12)
        # --- capçalera
        if self.stage.get("conquest"):
            rank=self.sv.get("conquest",{}).get(self.stage["conquest"],0)
            txt(expansion.L("TERRITORI ASSEGURAT","TERRITORY SECURED") if win else expansion.L("MISSIÓ FALLIDA","MISSION FAILED"),W//2,67,FONT_B,C_GOLD if win else C_RED,center=True)
            txt(self.stage["name"],W//2,112,FONT_M,C_TXT,center=True)
            txt(expansion.L("Control del territori: ","Territory control: ")+str(rank)+"/3",W//2,152,FONT,C_GOLD,center=True)
        elif res.get("survival"):
            txt("SUPERVIVÈNCIA INFINITA", W // 2, 64, FONT_B, C_GOLD, center=True)
            tm = int(res["time"])
            bt = int(self.sv.get("surv_best", 0))
            txt("Has aguantat %d:%02d" % (tm // 60, tm % 60), W // 2, 112, FONT_M, C_TXT, center=True)
            txt(("NOU RÈCORD!  " if res.get("record") else "Rècord: ") + "%d:%02d" % (bt // 60, bt % 60), W // 2, 146, FONT,
                (250, 236, 180), center=True)
            if res.get("surv_special"):
                n_guard = res.get("surv_guardians",0)
                label = f"Guardians: {n_guard} · Premi: +{5000+2500*(n_guard-1)} mel i +{50+25*(n_guard-1)} pol·len" if n_guard else "Totes les abelles que poden pujar: +1 nivell!"
                txt(label, W // 2, 172, FONT_S, (150, 230, 150), center=True)
                if res.get("surv_new"):
                    txt("BASTIÓ DE L\'ETERNITAT + 100 POL·LEN DESBLOQUEJATS!", W // 2, 192, FONT_S, C_GOLD, center=True)
        elif win:
            if self.stage["boss"]:
                txt("HAS DERROTAT LA VESPA REINA!", W // 2, 52, FONT_M, C_GOLD, center=True)
                txt("Has completat el joc!", W // 2, 84, FONT_M, C_GOLD, center=True)
            else:
                txt("VICTÒRIA!", W // 2, 66, FONT_B, C_GOLD, center=True)
            c2, c3 = stage_star_conds(self.stage_i) if self.stage_i >= 0 else ("time", "nocannon")
            caps = ("Victòria", star_text(max(0, self.stage_i), c2), star_text(max(0, self.stage_i), c3))
            for k in range(3):
                x = W // 2 - 190 + k * 190
                draw_star(x, 132, 22, res["flags"][k])
                for ln_i, ln in enumerate(wrap_text(caps[k], FONT_S, 170)[:2]):
                    txt(ln, x, 168 + ln_i * 16, FONT_S, C_TXT if res["flags"][k] else (120, 112, 100), center=True)
            for i, d in enumerate(self.deck[:6]):     # l'equip fa salts de contentes
                bx = 104 + i * 62 if i < 3 else W - 104 - (i - 3) * 62
                by = 112 - abs(math.sin(self.anim * 5 + i)) * 18
                ic = fit(evolution_art.icon(IMG,self.sv,d["key"]), 56, 38)
                screen.blit(ic, ic.get_rect(center=(bx, by)))
        else:
            txt("DERROTA...", W // 2, 66, FONT_B, (220, 100, 86), center=True)
            for i, h_ in enumerate(res.get("hints", [])[:2]):
                for j, ln in enumerate(wrap_text("Consell: " + h_, FONT, W - 160)[:2]):
                    txt(ln, W // 2, 120 + i * 44 + j * 20, FONT, (250, 236, 180), center=True)
        pygame.draw.rect(screen, _mix(edge, (44, 36, 30), 0.55), (70, 208, W - 140, 2))
        # --- columna esquerra: recompenses
        txt("Recompenses", 80, 222, FONT, C_GOLD)
        if res.get("relic_new"):
            txt_fit("Relíquies noves: "+", ".join(relics.CAT[k]["name"] for k in res["relic_new"]),W//2,205,W-100,(FONT_S,),C_GOLD,center=True)
        screen.blit(IMG["icon_honey"], (78, 250))
        txt(f"+{res['mel']} mel", 118, 254, FONT_M, (250, 218, 120))
        txt(f"+{res.get('hive_xp',0)} XP del rusc",460,265,FONT_S,C_GOLD,right=True)
        y = 294
        if res["pollen"]:
            screen.blit(fit(IMG["proj_pollen"], 30, 30), (80, y))
            txt(f"+{res['pollen']} pol·len", 118, y + 4, FONT_M, (250, 218, 120))
            y += 40
        txt(f"Enemics derrotats: {res['kills']}     Temps: {int(res['time'])} s", 80, y + 4, FONT, C_TXT)
        y += 32
        for k in res.get("rescued", []):
            txt("Has rescatat: " + BEE_BY_KEY[k]["name"], 80, y, FONT, (150, 230, 150))
            y += 26
        n = self.claimable()
        if n:
            txt(f"Tens {n} missió(ns) per cobrar!", 80, y, FONT, (250, 236, 180))
        # --- columna dreta: dany per abella
        txt("Dany per abella", 540, 222, FONT, C_GOLD)
        dm = res["dmg"]
        top = max([v for _k, v in dm] + [1])
        for i, (k, v) in enumerate(dm[:5]):
            y = 250 + i * 38
            ic = fit(evolution_art.icon(IMG,self.sv,k), 52, 30)
            screen.blit(ic, ic.get_rect(center=(566, y + 12)))
            pygame.draw.rect(screen, (28, 22, 16), (600, y + 2, 300, 20), border_radius=4)
            pygame.draw.rect(screen, C_GOLD, (600, y + 2, max(4, int(300 * v / top)), 20), border_radius=4)
            txt(str(int(v)), 606, y + 4, FONT_S, C_DARK, shadow=False)
        self.ui_button(pygame.Rect(W // 2 - 140, 448, 280, 50), "Continua", self.after_result, True, FONT_M, "primary")

    # =================================================== DISTRIBUCIÓ
    def draw(self):
        global screen
        self.hits = []
        st = self.state
        shaken = st == "play" and self.shake > 0.02 and not self.headless
        if shaken:
            real = screen
            if self.world is None:
                self.world = pygame.Surface((W, H))
            screen = self.world
        try:
            self._draw_inner(st)
        finally:
            if shaken:
                screen = real
        if shaken:
            a = self.shake * 14
            real.fill((0, 0, 0))
            real.blit(self.world, (random.uniform(-a, a), random.uniform(-a, a)))

    def _draw_inner(self, st):
        if st in ant_battle.STATES:
            ant_battle.draw(self,globals(),empire)
        elif st in empire.STATES:
            empire.draw(self,globals())
        elif st == "title":
            self.draw_title()
        elif st == "play":
            self.draw_play()
            if self.cont_prompt:
                self.draw_continue()
            elif self.surv_prompt:
                self.draw_surv_prompt()
            elif self.paused:
                self.draw_pause()
        elif st in ("win", "lose"):
            self.draw_result()
        elif st == "capsule_open":
            self.draw_capsule_open()
        elif st == "capsule_multi":
            self.draw_capsule_multi()
        else:
            getattr(self, "draw_" + st)()
        if self.trans:
            tr = self.trans
            draw_transition(tr["style"], tr["color"], min(1.0, tr["t"] / tr["dur"]), tr["label"])

    def click(self, pos):
        if self.trans:
            return True
        for r, action, en in reversed(self.hits):
            if en and r.collidepoint(pos):
                sfx("click")
                action()
                return True
        return False


# ------------------------------------------------------------ ATACS (taula estil -> funció)
def _a_sting(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit")


def _a_bite(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit_r")
    if u.d["style"] == "ram" and unit and random.random() < 0.5:
        t.knock()


def _a_slice(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_slash_g")


def _a_slam(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit")
    g.spawn_fx("fx_ring", tx, u.y + 4, fps=12)
    g.splash(u, tx, 55, 0.6, exclude=t)


def _a_crit(g, u, t, unit, tx, ty):
    if random.random() < 0.25:
        g.deal(u, t, 2.2, "fx_crit")
        g.floats.append([tx, ty - 26, 0.9, "CRÍTIC!", (255, 160, 60), True])
        g.add_shake(0.12)
        g.hitstop = max(g.hitstop, 0.05)
        sfx("crit")
    else:
        g.deal(u, t, 1.0, "fx_slash")


def _a_dash(g, u, t, unit, tx, ty):
    u.dash_t = 0.3
    g.deal(u, t, 1.0, "fx_hit")


def _a_flurry(g, u, t, unit, tx, ty):
    g.deal(u, t, 0.4, "fx_hit")
    g.after(0.09, lambda: u.hp > 0 and g.deal(u, t, 0.4, "fx_hit"))     # si l'atacant ha mort, no pica
    g.after(0.18, lambda: u.hp > 0 and g.deal(u, t, 0.4, "fx_hit"))


def _a_poison(g, u, t, unit, tx, ty):
    g.deal(u, t, 0.8, "fx_hit_g")
    if unit:
        t.poison_t = 3.0
        t.poison_dps = u.d["atk"] * 0.3
        t.pfx_name = "fx_poison"


def _a_slime(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit_g")
    if unit:
        t.slow_t = 2.5


def _a_drain(g, u, t, unit, tx, ty):
    g.deal(u, t, 0.8, "fx_hit_r")
    u.hp = min(u.max, u.hp + u.d["atk"] * 0.5)


def _a_joust(g, u, t, unit, tx, ty):
    u.dash_t = 0.3
    g.deal(u, t, 1.2, "fx_hit")
    if unit:
        t.knock()
        t.kb_v = 340


def _a_frost(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_frost")
    if unit:
        t.slow_t = 3.0
    for f in g.foes_of(u):
        if f is not t and f.hp > 0 and abs(f.x - tx) <= 55:
            g.hurt(u, f, u.d["atk"] * 0.5)
            f.slow_t = 3.0


def _a_burrow(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit")
    g.spawn_fx("fx_ring", tx, u.y + 4, fps=12)
    g.splash(u, tx, 50, 0.8, exclude=t)
    if unit:
        t.stun_t = 0.5


def _a_crush(g, u, t, unit, tx, ty):
    u.dash_t = 0.25
    g.spawn_fx("fx_ring_big", tx, u.y + 4, fps=12)
    g.add_shake(0.3)
    g.deal(u, t, 1.8, "fx_crit")
    if unit:
        t.knock()
        t.slow_t = 2.0


def _a_bash(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit")
    if unit and random.random() < 0.7:
        t.knock()


def _a_burn(g, u, t, unit, tx, ty):
    g.deal(u, t, 0.8, "fx_hit_r")
    if unit:
        t.poison_t = 2.5
        t.poison_dps = u.d["atk"] * 0.4
        t.pfx_name = "fx_burn"


def _a_crunch(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit_r")
    g.splash(u, tx, 42, 0.7, exclude=t)


def _a_dive(g, u, t, unit, tx, ty):
    u.dash_t = 0.3
    g.deal(u, t, 1.4, "fx_hit_r")
    if unit:
        t.knock()


def _a_sparkle(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_sparkle")
    if unit and random.random() < 0.22:
        t.stun_t = 0.7
        t.knock()


def _a_royal(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit")
    g.spawn_fx("fx_royal", tx, u.y + 6, fps=11)
    g.splash(u, tx, 110, 0.7, exclude=t)
    targets=expansion.royal_targets(g,u,expansion.royal_radius(u))
    u.royal_heal_targets=tuple(targets) if u.d.get("legend_power")=="queen" else ()
    for a in targets:
        if abs(a.x-u.x)<130:
            a.hp=min(a.max,a.hp+a.max*.06)
            g.spawn_fx("fx_heal",a.x,a.y-a.d["hover"]-40)


def _a_claw(g, u, t, unit, tx, ty):
    g.deal(u, t, 0.6, "fx_claw")
    g.after(0.14, lambda: u.hp > 0 and g.deal(u, t, 0.6, "fx_claw"))


def _a_stomp(g, u, t, unit, tx, ty):
    g.deal(u, t, 1.0, "fx_hit_r")
    g.spawn_fx("fx_ring_big", tx, u.y + 4, fps=12)
    g.splash(u, tx, 70, 0.6, knock=True, exclude=t)


def _a_ranged(g, u, t, unit, tx, ty):
    g.shoot(u, t)


STYLE_SFX = {"slice": "slash", "claw": "slash", "crit": "slash", "flurry": "slash", "slam": "thud", "stomp": "thud", "crush": "thud",
             "bash": "thud", "ram": "thud", "joust": "thud", "sparkle": "zap", "orb": "zap", "frost": "zap", "pollen": "magic",
             "royal": "magic", "mud": "magic", "dust": "magic"}
ATTACK_TABLE = {
    "sting": _a_sting, "bite": _a_bite, "ram": _a_bite, "slice": _a_slice, "slam": _a_slam, "crit": _a_crit,
    "dash": _a_dash, "flurry": _a_flurry, "poison": _a_poison, "venom": _a_poison, "slime": _a_slime,
    "drain": _a_drain, "joust": _a_joust, "frost": _a_frost, "burrow": _a_burrow, "crush": _a_crush,
    "bash": _a_bash, "burn": _a_burn, "crunch": _a_crunch, "dive": _a_dive, "sparkle": _a_sparkle,
    "royal": _a_royal, "claw": _a_claw, "stomp": _a_stomp,
}
for _s in RANGED_STYLES:
    ATTACK_TABLE[_s] = _a_ranged


# ------------------------------------------------------------ JOC (lògica)
class Game(GameUI):
    def __init__(self, headless=False):
        self.headless = headless
        self.sv = default_save() if headless else load_save()
        if not headless:loc.set_language(self.sv["opts"].get("language"))
        self.state = "title"
        self.intro_t = 0.0
        self.story_kind = "intro"
        self.captured_now = []
        self.rescued_now = []
        self.story_back = "help"
        self.intro_i = 0
        self.intro_full = False
        self.intro_surf = None
        self.vig = None
        self.sil_cache = {}
        self.intro_replay = False
        self.tut_i = 0
        self.tut_state = {}
        self.tut_done = [False] * len(TUT_CARDS)
        self.tut_replay = False
        self.quit_req = False
        self.trans = None
        self.logo = None
        self.shake = 0.0
        self.expl = None
        self.explosion_loss = False
        self.shielded = False
        self.shield_fx = 0.0
        self.lost = 0
        self.meta = None
        self.butterfly_dead = False
        self.finale_larva = False
        self.weather = None
        self.weather_next = 40.0
        self.boss_cache = {}
        self.wild = None
        self.wild_cd = 0.0
        self.wild_used = False
        self.ess_gain = {}
        self.tpage = 0
        self.skin_page = 0
        self.spot = set()
        self.mut_sel = None
        self.dlg = None
        self.continues = 0
        self.cont_prompt = False
        self.surv_prompt = False
        self.surv_hard = False
        self.surv15_done = self.surv20_done = False
        self.surv30_started = False
        self.surv20_new = False
        self.surv_guardian = None
        self.surv_guardian_phase = 1
        self.surv_guardian_timer = 8.0
        self.surv_guardian_windup = 0.0
        self.surv_guardian_won = False
        self.surv_guardians = 0
        self.surv_boss_baseline=None
        self.surv_next_guardian = 1800
        self.surv_guardian_minute = 30
        self.surv_record_start = self.sv.get("surv_best", 0)
        self.surv_next_milestone = 2100
        self.ui_floats = []
        self.hitstop = 0.0
        self.world = None
        self.newbee = None
        self.abil_cd = [0.0, 0.0]
        self.abil_used = 0
        self.t_full = 0.0
        self.air_spawned = 0
        self.btn_abil = [pygame.Rect(10, 40, 116, 26), pygame.Rect(132, 40, 116, 26)]
        self.btab = "bees"
        self.codex_filter = 0
        self.codex_detail = None
        self.codex_form = 0
        self.codex_mutation = 0
        self.daytag = "day"
        self.kick = 0.0
        self.mtab = "daily"
        self.hex_cache = {}
        self.anim = 0.0
        self.hits = []
        self.toast = ["", 0.0]
        self.tip = 0
        self.cap = None
        self.result = None
        slot_step = (W - 300) // 7
        self.btn_units = [pygame.Rect(8 + i * slot_step, UI_Y + 10, slot_step - 6, 84) for i in range(DECK_MAX)]
        self.btn_wild = pygame.Rect(8 + 6 * slot_step, UI_Y + 10, slot_step - 6, 84)
        self.btn_wallet = pygame.Rect(W - 276, UI_Y + 10, 112, 84)
        self.btn_cannon = pygame.Rect(W - 150, UI_Y + 10, 140, 84)
        self.btn_speed = pygame.Rect(W // 2 - 62, 6, 56, 26)
        self.btn_surv_speeds = [pygame.Rect(W // 2 - 190 + i * 48, 5, 44, 30) for i in range(4)]
        self.btn_pause = pygame.Rect(W // 2 + 6, 6, 56, 26)
        self.stage_i = 0
        self.stage = STAGES[0]
        self.deck = []
        self.cats, self.enemies = [], []
        self.fx, self.events, self.dying, self.haz = [], [], [], []
        self.banner = ["", 0.0]
        self.flash = 0.0
        self.paused = False
        self.speed = 1
        self.survival_speed = 1
        self.confirm_reset = False
        self.mpage = self.spage = self.upage = self.epage = self.bpage = self.rpage = 0
        rr = random.Random(4)
        self.amb = [(rr.uniform(0, W), rr.uniform(40, 400), rr.uniform(0, 6.28), rr.uniform(0.6, 1.6))
                    for _ in range(34)]
        if not headless:
            AUDIO["opts"] = self.sv["opts"]
            self.refresh_daily()
            if self.sv["opts"].get("language") not in ("ca","en"):
                self.state="language"
            elif not self.sv.get("intro_done"):
                self.state = "intro"
                self.intro_enter()
            elif self.sv["empire"]["faction"]=="ants":
                self.state="ant_title"
            elif empire.can_enter(self.sv) and not self.sv["empire"].get("credits_seen"):
                self.bridge_page=0;self.state="bee_epilogue"
            elif not self.sv.get("tut_done"):
                self.tut_replay = False

    # --- utilitats generals
    def save(self):
        if not self.headless:
            write_save(self.sv)

    def go(self, state):
        if self.headless or self.trans or state == self.state:
            return self._go(state)
        style, color = TRANS.get(state, ("fade", (30, 24, 18)))
        self.trans = dict(t=0.0, dur=0.55, style=style, color=color, label=None, apply=lambda: self._go(state), done=False)

    def _go(self, state):
        ant_states=empire.STATES+ant_battle.STATES
        if state in ant_states and (not empire.can_enter(self.sv) or self.sv["empire"]["faction"]!="ants"):state="base"
        if self.sv["empire"]["faction"]=="ants" and state not in ant_states and state!="battleants_prologue":
            state="ant_base"
        if state=="empire_handoff":state="bee_epilogue"
        if state=="living_hive":state="great_hive" if great_hive.unlocked(self.sv) else "base"
        if state=="legends" and self.sv["progress"]<24:state="base"
        self.state = state
        self.paused = False
        self.confirm_reset = False
        self.mut_sel = None                   # el panell de mutació no es queda obert en tornar al Taller
        self.evo_tree = None
        self.evo_pending = None
        self.codex_detail = None
        if state == "chronicles" and not hasattr(self,"chronicle_page"):self.chronicle_page=0
        if state == "relics":
            relics.unlock(self.sv)
            self.relic_page=0
        if state == "hive_evolution":
            self.hive_preview = hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
        if state == "base":
            self.tip = random.randrange(len(TIPS))
        if state == "stages":
            self.spage = min(self.sv["progress"], len(STAGES) - 1) // 6
        if state in ("shop", "missions"):
            self.refresh_daily()

    def survival_stage(self):
        # Campaign progression changes scenery only. A fixed survival ladder
        # means every permanent bee/hive upgrade improves the same challenge.
        n = min(max(self.sv["progress"], 3), len(STAGES))
        base = [x for x in STAGES[:n] if not x["boss"]][-1]
        return dict(name="Supervivència", diff=99, rec=1, par=9999, base_hp=10 ** 9, mult=0.65, amult=0.58, cap=5,
                    boss=False, survival=True, cat_hp=4600, bg=base["bg"], base=base["base"],
                    base_off=base["base_off"], amb=base["amb"], clouds=base["clouds"], spawns=[], events=[])

    @staticmethod
    def survival_curve(t,defeated=0):
        # Seconds, enemy HP, enemy attack, spawn interval, simultaneous cap.
        # Gentle first minutes; the first Titan arrives at minute 30.
        points = ((0, .65, .58, 7.0, 5),
                  (120, .82, .70, 5.8, 6),
                  (300, 1.12, .90, 4.5, 8),
                  (480, 1.50, 1.08, 3.7, 9),
                  (720, 1.95, 1.30, 3.0, 11),
                  (900, 2.35, 1.48, 2.6, 12),
                  (1200, 3.00, 1.75, 2.1, 14))
        t = max(0., t)
        for a,b in zip(points,points[1:]):
            if t <= b[0]:
                u=(t-a[0])/(b[0]-a[0])
                return tuple(a[i]+(b[i]-a[i])*u for i in range(1,5))
        extra=(t-1200)/60.
        build=min(10.,extra);late=max(0.,extra-10.)
        # The opening is unchanged. Past minute 30, ramp both time and cleared guardians.
        cleared=max(0,int(defeated))
        hp=(3.+.075*build+.28*late+.004*late*late)*(1+.18*cleared)
        atk=(1.75+.035*build+.10*late+.0015*late*late)*(1+.14*cleared)
        interval=max(.70,2.1-.035*build-.045*late-.09*cleared)
        return hp,atk,interval,min(20.,14.+extra*.35+cleared*.5)

    @staticmethod
    def survival_pool(t,defeated=0):
        # The opening is intentionally restricted to inexpensive ground units.
        # Later bands add more demanding opponents regardless of campaign progress.
        if t < 120:
            return ("ant","ant","spider","termite")
        if t < 300:
            return ("ant","spider","termite","fireant","locust","beetle")
        if t < 480:
            return ("beetle","wasp","frog","fireant","dragonfly","mantis")
        if t < 720:
            return ("beetle","wasp","mantis","frog","scorpion","snail","widow")
        if t < 900:
            return ("mantis","hornet","centipede","scorpion","stag","moth","widow")
        if t < 1200:
            return ("hornet","centipede","mantis","stag","frostbeetle","ghost_wasp","scorpion","alien")
        if defeated>=4:
            return ("hornet_guard","stag","frostbeetle","ghost_wasp","alien","swallow","centipede","hornet_guard")
        if defeated>=3:
            return ("hornet_guard","stag","frostbeetle","alien","swallow","centipede","ghost_wasp")
        if defeated>=2:
            return ("hornet_guard","stag","frostbeetle","alien","centipede","ghost_wasp","widow")
        if defeated>=1:
            return ("hornet_guard","stag","frostbeetle","alien","centipede","hornet","ghost_wasp")
        pools = (("stag","hornet","frostbeetle","scorpion","widow","alien"),
                 ("ghost_wasp","dragonfly","moth","hornet","alien","mantis"),
                 ("centipede","stag","scorpion","tarantula","frostbeetle","alien"),
                 ("hornet_guard","ghost_wasp","mantis","widow","stag","alien"))
        return pools[int((t-1200)//150)%len(pools)]

    @staticmethod
    def survival_minis(t,defeated=0):
        if t < 480:
            return ("beetle","mantis")
        if t < 720:
            return ("hornet","centipede")
        if t < 900:
            return ("hornet_guard","stag","scorpion")
        if t < 1200:
            return ("scorpion_king","crab_king","tarantula")
        if defeated>=3:return ("mantis_king","rhino","tarantula","toad_king","scorpion_king")
        if defeated>=1:return ("rhino","crab_king","tarantula","mantis_king")
        return (("scorpion_king","crab_king","tarantula"),("hornet_guard","mantis_king","stag"))[int((t-1200)//150)%2]

    def begin_survival(self):
        if not self.sv["deck"]:
            self.say("Equipa almenys una abella!")
            return
        if self.headless:
            return self.start(-1, self.survival_stage())
        self.trans = dict(t=0.0, dur=0.7, style="iris", color=(20, 14, 10), label="Supervivència",
                          apply=lambda: self.start(-1, self.survival_stage()), done=False)

    def begin_level(self, i):
        if not self.sv["deck"]:
            self.say("Equipa almenys una abella!")
            return
        if i<0 or i>=len(STAGES) or i>self.sv["progress"]:return
        if self.headless:
            return self.start(i)
        lines = LEVEL_DIALOGUES.get(i)
        story_tag="royal_story_v2_"+str(i) if 24<=i<40 else str(i)
        if 30<=i<40 and story_tag not in self.sv["dlg_seen"]:
            def launch_empire():
                self.sv["dlg_seen"].append(story_tag);self.save();self._launch_level(i)
            empire_story.start(self,i+1,"before",launch_empire,STAGES[i]["bg"])
            return
        boss = STAGES[i]["boss"]
        if lines and (boss or story_tag not in self.sv["dlg_seen"]):
            if not boss:
                self.sv["dlg_seen"].append(story_tag)
                self.save()
            self.start_dialogue(lines, lambda: self._launch_level(i), STAGES[i]["bg"])
            if i==26:self.dlg["royal_egg"]=True
            return
        self._launch_level(i)

    def _launch_level(self, i):
        self.trans = dict(t=0.0, dur=0.7, style="iris", color=(20, 14, 10), label=STAGES[i]["name"],
                          apply=lambda: self.start(i), done=False)

    def start_dialogue(self, lines, after, bg="bg_meadow"):
        self.dlg = dict(lines=list(lines), i=0, t=0.0, full=False, after=after, bg=bg)
        self.go("dialogue")

    def dlg_advance(self):
        d = self.dlg
        if d["i"] >= len(d["lines"]):
            return
        if not d.get("full") and int(d["t"] * 30) < len(d["lines"][d["i"]]):
            d["full"] = True
            return
        d["i"] += 1
        d["t"] = 0.0
        d["full"] = False
        if d["i"] >= len(d["lines"]):
            self.dlg_finish()

    def dlg_finish(self):
        if self.state != "dialogue" or self.dlg.get("closing"):
            return
        self.dlg["closing"] = True
        after = self.dlg["after"]
        self.dlg["after"] = None
        if after:
            after()

    def after_result(self):
        """Després d'una derrota, la Flor de vegades dona un consell."""
        res = self.result
        if self.stage.get("conquest"):
            self.go("conquest");return
        level=self.stage.get("empire_level")
        if res and res["win"] and level:
            tag="royal_story_v2_after_"+str(level)
            handoff=level==40 and (not self.sv["empire"].get("credits_seen",False) or tag not in self.sv["dlg_seen"])
            if handoff or tag not in self.sv["dlg_seen"]:
                def finish_scene():
                    if tag not in self.sv["dlg_seen"]:self.sv["dlg_seen"].append(tag)
                    self.save()
                    if handoff:bridge.begin_ending(self)
                    else:self.go("stages")
                if self.headless:finish_scene()
                else:empire_story.start(self,level,"after",finish_scene,self.stage["bg"])
                return
        hints = res.get("hints") if res else None
        if hints and not res.get("survival") and not self.headless and random.random() < 0.55:
            self.start_dialogue(["No pateixis! Crec que podem millorar:"] + hints[:2], lambda: self.go("stages"), self.stage["bg"])
        else:
            self.go("stages")

    # ---- continuar pagant pol·len
    def accept_continue(self):
        if self.sv["pollen"] < CONT_COST:
            self.say("Et falta pol·len per continuar.")
            return
        self.sv["pollen"] -= CONT_COST
        self.continues += 1
        self.cont_prompt = False
        self.cat_base.hp = self.cat_base.max * 0.5
        for e in self.enemies:
            e.x = min(ENEMY_BASE_X - 30, e.x + 380)       # els enemics retrocedeixen
            e.stun_t = 1.5
            e.kb_t = 0.0
        self.money = float(self.max_money)                # moneder ple per remuntar
        self.spawn_fx("fx_royal", CAT_BASE_X + 60, GROUND - 20, fps=11)
        self.banner_say("Torna-ho a provar!", "levelup")
        self.save()

    @property
    def modal(self):
        return self.cont_prompt or self.surv_prompt

    def surv_exit(self):
        self.surv_prompt = False
        self.finish(self.surv_guardians > 0)

    def surv_continue(self):
        self.surv_prompt = False
        self.surv_hard = True
        self.banner_say("Prepara’t: el Tità arriba al minut 30!", "roar")
        self.add_shake(0.4)

    def decline_continue(self):
        self.cont_prompt = False
        self.finish(False)

    def quit_game(self):
        self.quit_req = True

    @property
    def deck_size(self):
        return DECK_MAX if self.sv.get("slot6") else DECK_SIZE

    def say(self, text, secs=3.0):
        self.toast = [text, secs]

    def tick_ui(self, dt):
        """Temporitzadors de la interfície (no de la batalla)."""
        if not self.headless and self.sv["empire"]["faction"]=="bees":
            self.check_tame()
        if self.state in ant_battle.STATES and not self.trans:
            ant_battle.tick(self,dt,empire)
            b=getattr(self,"ant_battle",None)
            if b is not None:
                for event in set(b.events):sfx("warn" if event=="warn" else "impact_amber",.65)
                b.events.clear()
        if self.toast[1] > 0:
            self.toast[1] -= dt
        for f in self.ui_floats:
            f[1] -= dt
        self.ui_floats = [f for f in self.ui_floats if f[1] > 0]
        if self.state == "dialogue" and self.dlg and not self.trans:
            self.dlg["t"] += dt
        if self.state == "intro" and not self.trans:
            self.intro_t += dt
        bridge.tick(self,dt)
        tr = self.trans
        if tr:
            tr["t"] += dt
            if not tr["done"] and tr["t"] >= tr["dur"] / 2:
                tr["done"] = True
                if tr["apply"]:
                    tr["apply"]()
            if tr["t"] >= tr["dur"]:
                self.trans = None
        c = self.cap
        if self.state == "capsule_open" and c:
            c["hit_t"] += dt
            if c.get("bt") is not None:
                b0 = c["bt"]
                c["bt"] += dt
                if b0 < 0.25 <= c["bt"]:
                    sfx("reveal")
        elif self.state == "capsule_multi" and c and c["idx"] < len(c["results"]):
            b0 = c["it"]
            c["it"] += dt
            for tm, snd in ((0.12, "sting"), (0.26, "sting"), (0.40, "sting"), (0.5, "boom"), (0.75, "reveal")):
                if b0 < tm <= c["it"]:
                    sfx(snd)

    def gain_bee(self, key):
        self.sv["captured"].pop(key, None)
        o = self.sv["owned"]
        if key in o:
            if o[key] >= MAX_LV:
                self.sv["mel"] += 150
                return "max"
            o[key] += 1
            return "up"
        o[key] = 1
        if expansion.deck_used(self.sv)+expansion.weight(self.sv,key)<=self.deck_size:
            self.sv["deck"].append(key)
        return "new"

    def upg_cost(self, key):
        return round(UPG_BASE[BEE_BY_KEY[key]["rarity"]]*.90) * self.sv["owned"][key]

    def cannon_cost(self):
        return 130 * self.sv["cannon"]

    @property
    def cannon_time(self):
        return max(13.0, max(16.0, 32.0 - 1.5 * (self.sv["cannon"] - 1)) * (1 - 0.03 * self.hive_lv("cannon_cd"))) * (1-self.skin_bonus("cannon_cd"))

    @property
    def cannon_dmg(self):
        return 240 * (1 + 0.25 * (self.sv["cannon"] - 1)) * (1 + 0.12 * self.hive_lv("cannon_dmg")) * (1+self.relic_bonus("cannon"))

    def upgrade_bee(self, key):
        c = self.upg_cost(key)
        if self.sv["owned"][key] < MAX_LV and self.sv["mel"] >= c:
            self.sv["mel"] -= c
            self.sv["owned"][key] += 1
            self.sv["stats"]["upgrades"] += 1
            self.daily_add("upgrades")
            sfx("coin")
            self.save()

    def unlock_skin(self, sk):
        if sk in self.sv["skins"]:
            self.sv["pollen"] += 10
            return "pollen"
        self.sv["skins"].append(sk)
        return "skin"

    def equip_skin(self, sk):
        if sk in self.sv["skins"]:
            self.sv["skin"] = sk
            sfx("click")
            self.save()

    def skin_on(self, k):
        return self.sv.get("skin") == k

    def relic_bonus(self,effect):
        return getattr(self,"battle_relics",{}).get(effect,0.)

    def bee_price(self,d):
        return 0 if self.relic_bonus("free") and getattr(self,"relic_deployments",0)>=max(5,10-int(self.relic_bonus("free_interval"))) else d["cost"]

    def skin_bonus(self,effect):
        return hive_evolution.bonus(self.sv,effect)

    def hive_img(self):
        return hive_evolution.image(IMG, self.sv.get("skin", "classic"), hive_evolution.tier(self.sv, HIVE_BY_ID, HIVE_MAX, MAX_CANNON))

    def event_period(self, eid):
        now = datetime.datetime.now()
        iso = now.date().isocalendar()
        if eid == "spot":
            return str(now.date().toordinal() // 3)
        if eid == "happy":
            return now.date().isoformat()
        return "%d-W%02d" % (iso[0], iso[1])

    def ev_key(self, eid):
        return "%s:%s" % (eid, self.event_period(eid))

    def ev_add(self, eid, n=1):
        k = self.ev_key(eid)
        self.sv["ev_prog"][k] = self.sv["ev_prog"].get(k, 0) + n

    def ev_progress(self, eid):
        return min(EVENT_GOALS[eid][1], self.sv["ev_prog"].get(self.ev_key(eid), 0))

    def ev_claimable(self, eid):
        return self.ev_progress(eid) >= EVENT_GOALS[eid][1] and self.ev_key(eid) not in self.sv["ev_claimed"]

    def claim_event(self, eid):
        if not self.ev_claimable(eid):
            return
        self.sv["ev_claimed"].append(self.ev_key(eid))
        sk = EVENT_GOALS[eid][2]
        got = self.unlock_skin(sk)
        self.ui_say("Aspecte: " + SKIN_NAME[sk] if got == "skin" else "Ja tenies l'aspecte: +10 pol·len")
        sfx("levelup")
        self.save()

    def set_mutation(self, key, m):
        if not self.sv["evo"].get(key) or self.sv["mut"].get(key) == m:
            return
        if self.sv["mel"] < MUT_MEL or self.sv["pollen"] < MUT_POLLEN:
            self.say("Et falta mel o pol·len per mutar.")
            return
        self.sv["mel"] -= MUT_MEL
        self.sv["pollen"] -= MUT_POLLEN
        self.sv["mut"][key] = m
        self.mut_sel = None
        self.ui_say("%s: mutació %s" % (BEE_BY_KEY[key]["name"], MUTATIONS[m]["name"]))
        sfx("levelup")
        self.save()

    def evolve(self, key):
        if self.sv["owned"].get(key, 0) < MAX_LV or self.sv["evo"].get(key):
            return
        if self.sv["mel"] < EVO_MEL or self.sv["pollen"] < EVO_POLLEN:
            self.say("Et falta mel o pol·len per evolucionar.")
            return
        self.sv["mel"] -= EVO_MEL
        self.sv["pollen"] -= EVO_POLLEN
        self.sv["evo"][key] = True
        self.say("%s ha evolucionat!" % BEE_BY_KEY[key]["name"])
        sfx("levelup")
        self.save()

    def upgrade_cannon(self):
        if self.sv["cannon"] < MAX_CANNON and self.sv["mel"] >= self.cannon_cost():
            old_tier = hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
            self.sv["mel"] -= self.cannon_cost()
            self.sv["cannon"] += 1
            sfx("coin")
            self.notify_hive_tier(old_tier)
            self.save()

    def save_preset(self, i):
        self.sv["presets"][i] = list(self.sv["deck"])
        self.say("Equip %d desat." % (i + 1))
        self.save()

    def load_preset(self, i):
        p = expansion.fit_deck(self.sv,self.sv["presets"][i],self.deck_size)
        if not p:
            self.say("L'equip %d està buit: desa'l primer." % (i + 1))
            return
        self.sv["deck"] = p
        self.say("Equip %d carregat." % (i + 1))
        self.save()

    def toggle_deck(self, key):
        d = self.sv["deck"]
        if key in d:
            d.remove(key)
        elif expansion.deck_used(self.sv)+expansion.weight(self.sv,key)<=self.deck_size:
            d.append(key)
        else:
            self.say(f"L'equip està ple ({self.deck_size}). Treu-ne una primer.")
        self.save()

    def mission_progress(self, m):
        if m["kind"] == "stage":
            return min(m["val"], self.sv["progress"])
        if m["kind"] == "calc":
            return min(m["val"], self.calc_value(m["calc"]))
        return min(m["val"], self.sv["stats"].get(m["stat"], 0))

    def calc_value(self, key):
        if key == "seen":
            return len(self.sv["seen"])
        if key == "owned":
            return len(self.sv["owned"])
        if key == "evo":
            return sum(1 for v in self.sv["evo"].values() if v)
        if key == "tamed":
            return len(self.sv["tamed"])
        if key == "mut":
            return len(self.sv["mut"])
        if key == "surv":
            return int(self.sv.get("surv_best", 0))
        return sum(self.sv["stars"].values())

    def mission_done(self, m):
        return self.mission_progress(m) >= m["val"]

    def claimable(self):
        return sum(1 for m in MISSIONS if self.mission_done(m) and m["id"] not in self.sv["claimed"])

    def claim(self, m):
        if not self.mission_done(m) or m["id"] in self.sv["claimed"]:
            return
        self.sv["claimed"].append(m["id"])
        parts = []
        if m.get("bee"):
            res = self.gain_bee(m["bee"])
            nm = BEE_BY_KEY[m["bee"]]["name"]
            parts.append(nm if res == "new" else nm + " (+1 nivell)")
        if m.get("mel"):
            self.sv["mel"] += m["mel"]
            parts.append(f"{m['mel']} mel")
        if m.get("pollen"):
            self.sv["pollen"] += m["pollen"]
            parts.append(f"{m['pollen']} pol·len")
        if m.get("skin"):
            got = self.unlock_skin(m["skin"])
            parts.append("skin " + SKIN_NAME[m["skin"]] if got == "skin" else "10 pol·len")
        self.ui_say("Has rebut: " + ", ".join(parts))
        sfx("coin")
        self.save()
        if m.get("bee") and res == "new":
            self.show_newbee(m["bee"], "missions")

    # --- càpsules (amb garantia i obertura x10)
    def roll_capsule(self, ci):
        cap = CAPSULES[ci]
        pk = str(ci)
        self.sv["pity"][pk] = self.sv["pity"].get(pk, 0) + 1
        self.sv["stats"]["capsules"] += 1
        rarity = "common"
        if self.sv["pity"][pk] >= cap["pity"]:
            rarity = "legend"
        else:
            roll, acc = random.random(), 0.0
            for name, p in cap["odds"]:
                acc += p
                if roll < acc:
                    rarity = name
                    break
        if rarity == "legend":
            self.sv["pity"][pk] = 0
        b = random.choice([x for x in BEE_UNITS if x["rarity"] == rarity and empire_bees.available(self.sv,x)])
        res = self.gain_bee(b["key"])
        if self.event_on("weekend"):
            self.ev_add("weekend")
        if res != "new":
            self.sv["frag"] += FRAG_GAIN[rarity] * (2 if self.event_on("weekend") else 1)
        return b["key"], res

    def craft_bee(self, rarity):
        cost = FRAG_COST[rarity]
        if self.sv["frag"] < cost:
            self.say("Et falten fragments d'ambre.")
            return
        missing = [b for b in BEE_UNITS if b["rarity"] == rarity and b["key"] not in self.sv["owned"] and empire_bees.available(self.sv,b)]
        if missing:
            b = random.choice(missing)
            self.sv["frag"] -= cost
            self.gain_bee(b["key"])
            sfx("levelup")
            self.save()
            self.show_newbee(b["key"], "shop")
            return
        low = [b for b in BEE_UNITS if b["rarity"] == rarity and self.sv["owned"].get(b["key"], 0) < MAX_LV and empire_bees.available(self.sv,b)]
        if low:
            b = random.choice(low)
            self.sv["frag"] -= cost
            self.sv["owned"][b["key"]] += 1
            self.say("Fragments canviats: +1 nivell a " + b["name"])
            sfx("coin")
            self.save()
        else:
            self.say("Ja tens totes les d'aquesta raresa al màxim.")

    def cap_tap(self):
        """Cada clic pica la bola d'ambre; en trencar-la surt l'abella."""
        c = self.cap
        if self.state != "capsule_open" or not c or c.get("bt") is not None:
            return
        c["hits"] += 1
        c["hit_t"] = 0.0
        sfx("sting")
        if c["hits"] >= c["need"]:
            c["bt"] = 0.0
            sfx("boom")

    def cap_next(self):
        c = self.cap
        c["idx"] += 1
        c["it"] = 0.0

    def cap_skip_all(self):
        self.cap["idx"] = len(self.cap["results"])

    def cap_multi_click(self):
        c = self.cap
        if c["idx"] >= len(c["results"]):
            return
        if c["it"] < 0.75:
            c["it"] = 0.75
        else:
            self.cap_next()

    def show_newbee(self, key, back):
        self.newbee = (key, back)
        self.go("newbee")

    def open_capsules(self, ci, n, currency=None):
        if ci not in AMBER_ORDER or n not in (1,10):
            return
        cap = CAPSULES[ci]
        costs=dict([cap["cost"]]+([cap["alternate"]] if "alternate" in cap else []))
        cur=cap["cost"][0] if currency is None else currency
        if cur not in costs:
            return
        cost=costs[cur]
        if self.sv[cur] < cost * n:
            self.say("No en tens prou per obrir-la.")
            return
        self.sv[cur] -= cost * n
        results=[];fragment_gains=[]
        for _ in range(n):
            before=self.sv["frag"]
            results.append(self.roll_capsule(ci))
            fragment_gains.append(self.sv["frag"]-before)
        discoveries=[];dust=0
        for _ in range(n):
            found,earned=relics.roll(self.sv,cap["relic_source"])
            discoveries.extend(found);dust+=earned
        self.daily_add("capsules", n)
        shards = [(random.uniform(0, math.tau), random.uniform(120, 420), random.uniform(10, 26), random.uniform(-4, 4))
                  for _ in range(26)]
        if n == 1:
            need = CAP_NEED[BEE_BY_KEY[results[0][0]]["rarity"]]
            self.cap = dict(key=results[0][0], res=results[0][1], t=0.0, ci=ci, shards=shards, hits=0, need=need,
                            hit_t=9.9, bt=None)
            self.state = "capsule_open"
        else:
            self.cap = dict(results=results, t=0.0, ci=ci, shards=shards, idx=0, it=0.0, hits=0, need=4,
                            hit_t=9.9, bt=None)
            self.state = "capsule_multi"
        self.cap["relics"]=discoveries;self.cap["relic_dust"]=dust
        self.cap["fragment_gains"]=fragment_gains
        sfx("shake")
        self.save()

    # --- opcions
    def toggle_opt(self, key):
        o = self.sv["opts"]
        o[key] = not o[key]
        if key == "fullscreen" and not self.headless:
            try:
                toggle_fullscreen()
            except Exception:
                pass
        elif key == "bigfont":
            make_fonts(o["bigfont"])
        elif key in ("sfx", "music"):
            apply_audio()
        self.save()

    def vol_step(self, d, key="volume"):
        o = self.sv["opts"]
        o[key] = round(max(0.0, min(1.0, o.get(key,o.get("volume",.6)) + d)), 2)
        if key == "volume":
            o["music_volume"] = o["sfx_volume"] = o[key]
        apply_audio()
        sfx("click")
        self.save()

    def reset_save(self):
        if not self.confirm_reset:
            self.confirm_reset = True
            return
        keep = self.sv["opts"]
        self.sv = default_save()
        self.sv["opts"] = keep
        AUDIO["opts"] = self.sv["opts"]
        self.save()
        self.go("base")
        self.say("Partida esborrada.")

    # --- pausa
    def resume(self):
        self.paused = False

    def toggle_pause(self):
        if self.state == "play" and not self.modal:
            self.paused = not self.paused

    def toggle_speed(self):
        max_speed = 4 if self.stage.get("survival") else 2
        self.set_battle_speed(self.speed % max_speed + 1)

    def set_battle_speed(self, speed):
        if self.stage.get("survival"):
            self.speed = self.survival_speed = max(1, min(4, int(speed)))
        else:
            self.speed = max(1, min(2, int(speed)))

    def click_battle_speed(self, pos):
        if self.stage.get("survival"):
            for speed, rect in enumerate(self.btn_surv_speeds, 1):
                if rect.collidepoint(pos):
                    self.set_battle_speed(speed)
                    return True
        elif self.btn_speed.collidepoint(pos):
            self.toggle_speed()
            return True
        return False

    def abandon(self):
        if self.stage.get("conquest"):
            self.paused=False;return self.finish(False)
        if self.stage.get("survival") or (self.stage.get("boss") and not self.headless):
            if self.stage.get("boss"):
                self.paused = False
                return self.finish(False)
        if self.stage.get("survival"):
            self.paused = False
            return self.finish(self.surv_guardians > 0)
        self.daily_add("kills", self.kills)
        self.daily_add("spawned", self.spawned)
        self.daily_add("cannons", self.cannons_used)
        self.record_stats()
        self.sv["mel"] += self.mel_earned
        got = self.mel_earned
        self.save()
        self.go("stages")
        self.say(f"Nivell abandonat (+{got} mel)")

    # --- batalla
    def start(self, i, stage=None):
        if not self.sv["deck"]:
            self.say("Equipa almenys una abella!")
            return
        self.stage_i = i
        self._battle_finished = False
        self.result = None
        self.stage = dict(stage or STAGES[i])
        self.empire_boss_unit=None
        self.empire_royal_started=False
        self.empire_hatch_remaining=None
        self.empire_mechanic_t=18.
        self.battle_skin = self.sv.get("skin","classic")
        self.battle_relics=relics.effects(self.sv)
        for k,b in (("base_hp","hp"),("cd","cd"),("attack","attack"),("income","income")):
            self.battle_relics[k]=self.battle_relics.get(k,0)+great_hive.bonus(self.sv,b)
        for k,v in expansion.bonuses(self.sv).items():self.battle_relics[k]=self.battle_relics.get(k,0)+v
        self.battle_relics["cd"]=min(.75,self.battle_relics.get("cd",0))
        self.battle_relics["resist"]=min(.80,self.battle_relics.get("resist",0))
        self.relic_deployments=0
        self.relic_revived=False
        self.relic_new=[]
        if self.stage.get("survival"):
            self.set_battle_speed(self.survival_speed)
        elif self.speed > 2:
            self.speed = 2
        self.deck = [BEE_BY_KEY[k] for k in self.sv["deck"]]
        self.daytag = "day"
        self.surv_t, self.surv_boss = 9.0, 300.0
        self.defense_wave=2.0
        self.cats, self.enemies = [], []
        hp_mult = (1 + 0.10 * self.hive_lv("hp")) * (1+self.skin_bonus("hp")) * (1+self.relic_bonus("base_hp"))
        self.cat_base = Base(CAT_BASE_X, self.stage.get("cat_hp", CAT_BASE_HP) * hp_mult, 40)
        armed = self.sv["armed"]
        self.used_items = []
        for k in ("money", "hp", "cannon"):
            if armed.get(k) and self.sv["items"].get(k, 0) > 0 and not self.headless:
                self.sv["items"][k] -= 1
                self.used_items.append(k)
        if "hp" in self.used_items:
            self.cat_base.hp = self.cat_base.max = self.cat_base.max * 1.3
        boss = self.stage["boss"]
        self.enemy_base = Base(ENEMY_BASE_X - (110 if boss else 0), self.stage["base_hp"], 95 if boss else 42)
        self.money = (300.0 if "money" in self.used_items else 0.0) + (160.0 if self.stage.get("survival") else 0.0)
        self.wallet = 1
        self.cds = [0.0] * len(self.deck)
        self.cannon = self.cannon_time if "cannon" in self.used_items else 0.0
        self.kick = 0.0
        self.time = 0.0
        self.spawn = [dict(t=s[1], n=0) for s in self.stage["spawns"]]
        self.cannon_vis = 0.0
        self.shots, self.parts, self.floats, self.pollen = [], [], [], []
        self.fx, self.events, self.haz, self.dying = [], [], [], []
        self.banner, self.flash = ["", 0.0], 0.0
        self.ev_done = set()
        self.haz_t = self.stage.get("hazard", {}).get("every", 0) * 0.6
        self.phase = 0
        self.boss_t = dict(barrage=14.0, spawn=14.0, guard=45.0)
        self.kills = self.spawned = self.cannons_used = self.mel_earned = 0
        self.rescued_now = []
        self.weather = None
        self.weather_next = random.uniform(35, 70)
        self.expl = None
        self.explosion_loss = False
        self.shielded = ("hp" in self.used_items) or self.headless
        self.shield_fx = 0.0
        self.lost = 0
        self.meta = None
        self.butterfly_dead = False
        self.finale_larva = False
        self.spot = self.spot_keys()
        self.wild = None if self.headless else self.wild_data()
        self.wild_cd = 0.0
        self.wild_used = False
        self.ess_gain = {}
        self.abil_cd = [12.0, 20.0]
        self.abil_used = 0
        self.continues = 0
        self.cont_prompt = False
        self.surv_prompt = False
        self.surv_hard = False
        self.surv15_done = self.surv20_done = False
        self.surv30_started = False
        self.surv20_new = False
        self.surv_guardian = None
        self.surv_guardian_phase = 1
        self.surv_guardian_timer = 8.0
        self.surv_guardian_windup = 0.0
        self.surv_guardian_won = False
        self.surv_guardians = 0
        self.surv_boss_baseline=None
        self.surv_next_guardian = 1800
        self.surv_guardian_minute = 30
        self.surv_record_start = self.sv.get("surv_best", 0)
        self.surv_next_milestone = 2100
        self.t_full = 0.0
        self.air_spawned = 0
        self.shake = self.hitstop = 0.0
        self.dmg_by, self.spawned_by = {}, {}
        self.paused = False
        self.state = "play"

    @property
    def max_money(self):
        return (450 + 150 * (self.wallet - 1)) * (1 + 0.10 * self.hive_lv("wallet"))

    @property
    def income(self):
        return (16 + 6 * (self.wallet - 1)) * (1 + 0.06 * self.hive_lv("income")) * (1+self.skin_bonus("income")) * (1+self.relic_bonus("income")) * (1.18 if self.stage.get("survival") else 1.0)

    @property
    def wallet_cost(self):
        return 80 * self.wallet

    def wallet_cd(self):
        """Cada nivell de moneder: -3% de temps de recàrrega de les abelles."""
        ev = 0.9 if (not self.headless and current_event()["id"] == "swarm") else 1.0
        return (1.0 - 0.03 * (self.wallet - 1)) * ev

    def wallet_loot(self):
        """Cada nivell de moneder: +4% de diners per enemic derrotat."""
        return (1.0 + 0.04 * (self.wallet - 1)) * (1+self.skin_bonus("loot")) * (1+self.relic_bonus("loot"))

    def add_shake(self, a):
        if not self.headless and self.sv["opts"].get("flashes", True):
            self.shake = max(self.shake, a)

    def swarm_cd(self):
        return max(25.0, 50.0 - 2.5 * self.hive_lv("swarm"))

    def heal_cd(self):
        return max(20.0, 40.0 - 2.0 * self.hive_lv("heal"))

    def swarm_bee(self):
        key = self.sv.get("swarm_key")
        for b in self.deck:
            if b["key"] == key:
                return b
        return min(self.deck, key=lambda b: b["cost"])

    def swarm_count(self, b):
        """Com més forta (cara) és l'abella triada, menys en surten. Les millores del Rusc n'afegeixen."""
        budget = 280 + 45 * self.hive_lv("swarm")
        return max(1, min(12, int(budget / max(1, b["cost"]))))

    def cycle_swarm(self):
        keys = [k for k in self.sv["deck"] if k in BEE_BY_KEY]
        if not keys:
            return
        cur = self.sv.get("swarm_key")
        nxt = keys[(keys.index(cur) + 1) % len(keys)] if cur in keys else keys[0]
        self.sv["swarm_key"] = nxt
        self.ui_say("Eixam: %s (%d abelles)" % (BEE_BY_KEY[nxt]["name"], max(1, min(12, int((280 + 45 * self.hive_lv("swarm")) / BEE_BY_KEY[nxt]["cost"])))))
        self.save()

    def use_swarm(self):
        if self.abil_cd[0] > 0 or not self.deck:
            return
        room = self.bee_cap() - len(self.cats)
        if room <= 0:
            self.cap_notice()
            return
        cheap = self.swarm_bee()
        lv = self.hive_lv("swarm")
        for k in range(min(room, self.swarm_count(cheap))):
            d = expansion.enhance(self.sv,evolution.permanent(cheap,self.sv["owned"].get(cheap["key"],1),self.sv,MUTATIONS,EVO_MULT),legend=False)
            f = 0.8 + 0.03 * lv
            d["hp"] *= f * (1+self.relic_bonus("hp"))
            d["atk"] *= f * (1+self.skin_bonus("attack")) * (1+self.relic_bonus("attack"))
            u = Unit(d, 0)
            u.x += k * 12
            self.cats.append(u)
        self.abil_cd[0] = self.swarm_cd()
        self.abil_used += 1
        self.spawn_fx("fx_royal", CAT_BASE_X + 60, GROUND - 20, fps=11)
        sfx("ability")

    def use_heal(self):
        if self.abil_cd[1] > 0:
            return
        lv = self.hive_lv("heal")
        for a in self.cats:
            a.hp = min(a.max, a.hp + a.max * (0.20 + 0.015 * lv))
            self.spawn_fx("fx_heal", a.x, a.y - a.d["hover"] - 40)
        self.cat_base.hp = min(self.cat_base.max, self.cat_base.hp + self.cat_base.max * (0.08 + 0.006 * lv))
        self.abil_cd[1] = self.heal_cd()
        self.abil_used += 1
        sfx("ability")

    def star_check(self, cond):
        if cond == "time":
            return self.time <= self.stage["par"]
        if cond == "hp50":
            return self.cat_base.hp >= 0.6 * self.cat_base.max
        if cond == "few":
            return self.spawned <= few_limit(max(0, self.stage_i))
        if cond == "nocannon":
            return self.cannons_used == 0
        if cond == "noabil":
            return self.abil_used == 0
        if cond == "nowallet":
            return self.wallet == 1
        if cond == "lost":
            return self.lost <= 15
        if cond == "roles":
            return len({b["role"] for b in self.deck}) >= 3
        if cond == "commons":
            return all(b["rarity"] != "legend" for b in self.deck)
        return False

    def lose_hint(self):
        if self.explosion_loss:
            return ["Una explosió immensa ha arrasat el rusc i tot el camp de batalla...",
                    "Potser calia deixar alguna protecció preparada abans de començar."]
        tips = []
        rec = self.stage.get("rec", 1)
        lvs = [self.sv["owned"].get(d["key"], 1) for d in self.deck] or [1]
        avg = sum(lvs) / len(lvs)
        if not self.stage.get("survival") and avg < rec - 0.5:
            tips.append("Les teves abelles són de nivell %d i es recomana %d: millora-les." % (avg, rec))
        if self.air_spawned >= 4 and not any(d["air"] for d in self.deck):
            tips.append("Hi havia voladors i no portaves tiradors ni antiaèries.")
        if self.time > 40 and self.t_full > 0.25 * self.time:
            tips.append("Tenies els diners al màxim molt de temps: gasta'ls o puja el moneder.")
        if self.cannons_used == 0 and self.time > 60:
            tips.append("No has utilitzat la trompa de pol·len (ESPAI).")
        if self.abil_used == 0 and self.time > 60:
            tips.append("Prova l'Eixam (Q) i la Cura (E) per remuntar.")
        if len({d["role"] for d in self.deck}) < 3:
            tips.append("Combina 3 rols diferents per guanyar +8% de vida.")
        return tips[:2] or ["Torna-ho a provar amb una altra combinació!"]

    def cap_notice(self, reached=False):
        if self.banner[1] <= 0.3:
            self.banner_say(("Has arribat al màxim d'abelles (%d)!" if reached else "Màxim d'abelles al camp (%d)") % self.bee_cap(), "warn")

    def bee_cap(self):
        return MAX_BEES_SURV if self.stage.get("survival") else MAX_BEES

    def synergy(self):
        return len({b["role"] for b in self.deck}) >= 3

    def spawn_bee(self, i):
        if i == 6:
            return self.spawn_wild()
        if i >= len(self.deck):
            return
        d0 = self.deck[i]
        cost=self.bee_price(d0)
        if len(self.cats) >= self.bee_cap():
            if self.cds[i] <= 0 and self.money >= cost:
                self.cap_notice()
            return
        if self.cds[i] <= 0 and self.money >= cost:
            self.money -= cost
            self.relic_deployments=0 if cost==0 else self.relic_deployments+1
            d = expansion.enhance(self.sv,evolution.permanent(d0,self.sv["owned"].get(d0["key"],1),self.sv,MUTATIONS,EVO_MULT))
            self.cds[i] = d["cd"] * (1 - 0.03 * self.hive_lv("cdr")) * self.wallet_cd() * (1-self.skin_bonus("bee_cd")) * (1-self.relic_bonus("cd"))
            spotlight = 1.25 if d["key"] in self.spot else 1.0
            d["hp"] *= spotlight * (1.08 if self.synergy() else 1.0) * (1+self.relic_bonus("hp"))
            d["atk"] *= spotlight * (1+self.skin_bonus("attack")) * (1+self.relic_bonus("attack"))
            self.cats.append(Unit(d, 0))
            if len(self.cats) >= self.bee_cap():
                self.cap_notice(True)
            self.spawned += 1
            self.spawned_by[d["key"]] = self.spawned_by.get(d["key"], 0) + 1
            sfx("bee_magic" if d["style"] in ("magic","heal","zap") else
                "bee_fast" if d.get("speed",0)>=100 else "bee_heavy" if d.get("hp",0)>=650 else "buzz")

    def upgrade_wallet(self):
        if self.wallet < WALLET_MAX and self.money >= self.wallet_cost:
            self.money -= self.wallet_cost
            self.wallet += 1
            sfx("coin")

    def muzzle(self):
        return CAT_BASE_X - 70 + 108, GROUND + 28 - 180 - 24

    def fire_cannon(self):
        if self.cannon >= self.cannon_time:
            self.cannon = 0
            self.cannons_used += 1
            self.cannon_vis = 0.8
            self.kick = 0.4
            mx, my = self.muzzle()
            self.spawn_fx("fx_muzzle", mx + 14, my - 2, fps=14)
            self.puff(mx, my, (240, 214, 90), 16)
            self.puff(mx - 6, my + 4, (214, 208, 196), 6)
            self.shots.append(dict(x0=mx, y0=my, x1=self.enemy_base.x, y1=GROUND - 80, t=0.0, dur=0.5,
                                   img=None if self.headless else pollen_img(3.0), cb=lambda: None))
            self.pollen = [(random.uniform(0, 260), random.uniform(20, UI_Y - 20),
                            random.uniform(0.8, 2.0)) for _ in range(90)]
            for e in self.enemies:
                e.damage(self.cannon_dmg*guardians.damage_factor(e))
                e.knock()
                e.kb_t, e.kb_v = 0.7, 950.0          # empeny els enemics molt enrere
            self.spawn_fx("fx_hit", self.enemy_base.x, GROUND - 50)
            self.add_shake(0.5)
            sfx("cannon")

    # ----------------------------------------------------- ATACS
    def spawn_fx(self, name, x, y, flip=False, fps=14):
        # Cosmetic only: bound bursts, never drop projectiles or gameplay timers.
        if len(self.fx) >= 160:
            self.fx.pop(0)
        self.fx.append(dict(name=name, x=x, y=y, t=0.0, fps=fps, flip=flip))

    def after(self, delay, fn):
        self.events.append([delay, fn])

    @staticmethod
    def tpos(t):
        if isinstance(t, Base):
            return t.x, GROUND - 50
        return t.x, t.y - t.d["hover"] - 22

    def foes_of(self, u):
        return self.enemies if u.side == 0 else self.cats

    def allies_of(self, u):
        return self.cats if u.side == 0 else self.enemies

    def hurt(self, u, t, amt):
        """Aplica dany i, si l'atacant és una abella, el compta per al resum."""
        if (self.stage.get("survival") or self.stage.get("defense") or self.stage.get("hunt_goal")) and t is self.enemy_base:
            return  # the distant base is not a victory target in endless mode
        if not isinstance(t, Base) and t.hp <= 0:
            return
        if u.side == 0 and not isinstance(t, Base) and t.d["hover"] >= 30 and not u.d.get("air"):
            amt *= 0.7                       # els voladors esquiven part dels atacs cos a cos
        amt = evolution.modify_damage(u,t,amt)
        amt = evolution.protect(self,u,t,amt)
        amt = empire_bees.damage(self,u,t,amt)
        amt = empire.damage_modifier(self,t,amt)
        if t is self.cat_base:amt*=1-great_hive.bonus(self.sv,"resist")
        if amt<=0:return
        if getattr(t,"guardian_key",None) not in (None,"amber"):
            amt*=guardians.damage_factor(t,u)
        if not isinstance(t,Base) and t.side==0:
            amt*=max(.10,(1-self.relic_bonus("resist"))*(1-t.d.get("lab_resist",0))*(1-t.d.get("legend_resist",0)))
        if not isinstance(t,Base) and t.side==0 and u.d.get("id") in guardians.IDS:
            t.damage(amt,allow_knock=False)
        else:
            t.damage(amt)
        if not self.headless and len(self.floats) < 36 and not isinstance(t, Base) and amt >= 1:
            tx_, ty_ = self.tpos(t)
            self.floats.append([tx_ + random.uniform(-12, 12), ty_ - 20, 0.55, str(int(amt)),
                                (255, 250, 232) if u.side == 0 else (255, 130, 120), False])
        if u.side == 0:
            k = u.d["key"]
            self.dmg_by[k] = self.dmg_by.get(k, 0) + amt

    def deal(self, u, t, mult=1.0, fx="fx_hit"):
        if not isinstance(t, Base) and t.hp <= 0:
            return
        self.hurt(u, t, u.d["atk"] * mult)
        x, y = self.tpos(t)
        self.spawn_fx(fx, x + random.uniform(-4, 4), y + random.uniform(-4, 4), flip=(u.side == 1))

    def splash(self, u, cx, radius, mult, knock=False, exclude=None):
        for f in self.foes_of(u):
            if f is not exclude and abs(f.x - cx) <= radius and f.hp > 0:
                self.hurt(u, f, u.d["atk"] * mult)
                if knock:
                    f.knock()

    def shoot(self, u, t):
        s = u.d["style"]
        x0, y0 = u.x + u.dir * 12, u.y - u.d["hover"] - 22
        x1, y1 = self.tpos(t)

        def land():
            unit = not isinstance(t, Base)
            if s == "mud":
                self.deal(u, t, 1.0, "fx_mud")
                if unit:
                    evolution.mud_impact(self,u,t)
            elif s == "pollen":
                self.deal(u, t, 1.0, "fx_pollen")
                self.splash(u, t.x, 48, 0.5, exclude=t)
            elif s == "web":
                self.deal(u, t, 1.0, "fx_web")
                if unit:
                    t.slow_t = 2.2
            elif s == "dust":
                self.deal(u, t, 1.0, "fx_pollen")
                for f in self.foes_of(u):
                    if f.hp > 0 and abs(f.x - t.x) <= 45:
                        f.slow_t = 2.5
            elif s == "webvenom":
                self.deal(u, t, 1.0, "fx_web")
                if unit:
                    t.slow_t = 2.2
                    t.poison_t, t.poison_dps, t.pfx_name = 3.0, u.d["atk"] * 0.25, "fx_poison"
            elif s == "tongue":
                self.deal(u, t, 1.0, "fx_hit_r")
                if unit and t.hp > 0:                              # la llengua atrau l'objectiu cap a la granota
                    gap = abs(t.x - u.x) - u.r - t.r
                    pull = max(0.0, min(gap, 150.0))
                    t.x += (u.x - t.x) / max(1.0, abs(u.x - t.x)) * pull
                    t.stun_t = max(t.stun_t, 0.45)
                    t.kb_t = 0.0
            else:
                self.deal(u, t, 1.0, "fx_hit_g")
                if unit:
                    t.slow_t = 1.4
            evolution.after_projectile(self,u,t,unit)
        self.shots.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, t=0.0, dur=0.16 + abs(x1 - x0) / 900,
                               img=IMG[u.d["proj"]], cb=land))

    def guardian_impact(self,u,t):
        if u.hp<=0 or u not in self.enemies:return
        if t.hp>0 and abs(t.x-u.x)-u.r-t.r<=u.d["range"]+20:
            self.do_attack(u,t)
        self.spawn_fx("fx_ring_big",u.x-45,GROUND+8,fps=14)
        self.puff(u.x-45,u.y-u.d["hover"]-20,guardians.SPECS[u.guardian_key]["color"],14)
        sfx("impact_"+u.guardian_key)

    def titan_slam(self,u,t):
        if u.hp<=0 or u not in self.enemies:return
        if t.hp>0 and abs(t.x-u.x)-u.r-t.r<=u.d["range"]+18:
            self.do_attack(u,t)
        for ally in tuple(self.cats):
            if ally is not t and ally.hp>0 and abs(ally.x-(u.x-65))<=105:
                self.hurt(u,ally,u.d["atk"]*.58)
        self.spawn_fx("fx_ring_big",u.x-65,GROUND+8,fps=16)
        self.puff(u.x-65,GROUND-2,(236,162,63),24)
        self.add_shake(.38)
        sfx("impact_amber")

    def do_attack(self, u, t):
        unit = not isinstance(t, Base)
        tx, ty = self.tpos(t)
        if not empire_bees.attack(self,u,t,globals()):
            ATTACK_TABLE.get(u.d["style"], _a_sting)(self, u, t, unit, tx, ty)
        evolution.after_attack(self,u,t,unit)
        expansion.after_attack(self,u,t)
        sfx(STYLE_SFX.get(u.d["style"], "sting" if u.side == 0 else "hit"), 0.7)

    # ----------------------------------------------- NIVELLS: hordes, perills i jefe
    def banner_say(self, text, snd="warn"):
        self.banner = [text, 3.2]
        sfx(snd)

    def spawn_enemy(self, eid):
        d = dict(ENEMIES[eid])
        d["id"] = eid
        d["atk"] = d["atk"] * self.stage.get("amult", 1.0)
        if self.stage.get("survival"):
            cleared=self.surv_guardians
            d["speed"]*=1+min(.25,.055*cleared)
            d["atkcd"]*=1-min(.25,.05*cleared)
        self.enemies.append(Unit(d, 1, self.stage["mult"]))
        empire.on_spawn(self,self.enemies[-1],globals())
        if d["hover"] >= 30:
            self.air_spawned += 1

    def spawn_group(self, units):
        k = 0
        for eid, n in units:
            for _ in range(n):
                self.after(k * 0.35, lambda e=eid: self.spawn_enemy(e))
                k += 1

    def add_marker(self, x, kind, dmg, delay=1.2):
        self.haz.append(dict(x=x, t=delay, t0=delay, kind=kind, dmg=dmg))
        sfx("warn")

    def barrage(self, n, dmg):
        for i in range(n):
            if self.cats and random.random() < 0.75:
                x = random.choice(self.cats).x + random.uniform(-22, 22)
            else:
                x = random.uniform(220, 720)
            self.add_marker(max(120, min(ENEMY_BASE_X - 60, x)), "sting", dmg, 1.1 + 0.12 * i)

    def trigger_marker(self, m):
        x, kind, dmg = m["x"], m["kind"], m["dmg"]
        if kind == "lava":
            self.spawn_fx("fx_lava", x, GROUND - 52)
            rad, both = 58, True
        elif kind == "lightning":
            self.spawn_fx("fx_bolt", x, GROUND - 100)
            self.flash = 0.22
            rad, both = 52, True
        elif kind == "rock":
            self.spawn_fx("fx_rock", x, GROUND - 40, fps=12)
            rad, both = 46, True
        elif kind == "ice":
            self.spawn_fx("fx_ice", x, GROUND - 30, fps=12)
            rad, both = 56, True
        else:
            self.spawn_fx("fx_stinger", x, GROUND - 82, fps=16)
            self.spawn_fx("fx_ring", x, GROUND + 14, fps=12)
            rad, both = 50, False
        sfx("boom")
        self.add_shake(0.25)
        victims = list(self.cats) + (list(self.enemies) if both else [])
        for u in victims:
            if u.hp > 0 and abs(u.x - x) <= rad:
                u.damage(dmg)
                u.knock()
                if kind == "lava":
                    u.poison_t, u.poison_dps, u.pfx_name = 2.0, 18.0, "fx_burn"
                elif kind == "ice":
                    u.slow_t = 3.0
                elif kind == "rock":
                    u.stun_t = 0.4

    def next_event(self):
        best = None
        for i, ev in enumerate(self.stage.get("events", [])):
            if i not in self.ev_done:
                rem = ev["t"] - self.time
                if best is None or rem < best[0]:
                    best = (rem, ev["msg"].replace("ALERTA: ", "").rstrip("!"))
        return best

    def tutorial_text(self):
        if self.stage.get("conquest") or self.sv.get("tutorial_done") or self.stage_i != 0 or self.state != "play" or self.headless:
            return None
        if self.spawned < 1:
            return "Prem 1 (o clica el botó) per generar una abella"
        if self.wallet < 2 and self.time < 60 and self.cannons_used < 1:
            return "Els diners pugen sols. Prem W per millorar el rusc i guanyar-ne més"
        if self.cannons_used < 1:
            return "Quan la trompa estigui carregada, prem ESPAI per disparar-lo!"
        self.sv["tutorial_done"] = True
        self.save()
        return None

    def start_survival_guardian(self):
        # El guardià substitueix les hordes: no hereta els multiplicadors infinits.
        living = [u for u in self.cats if u.hp > 0]
        factors = {"flurry": 2.4, "crit": 1.3, "crush": 1.8, "royal": 1.3, "poison": 1.3}
        dps = sum(u.d["atk"] * factors.get(u.d["style"], 1.0) / max(0.5, u.d["atkcd"]) for u in living)
        deck_dps=sum(d["atk"]*factors.get(d["style"],1.)/max(.5,d["atkcd"]) for d in self.deck)
        tier = self.surv_guardians
        hp = int(max(32000, min(550000, 95 * max(dps,deck_dps*2.6))))
        health = sorted(u.max for u in living)
        deck_health=sorted(d["hp"] for d in self.deck)
        median = max(health[len(health)//2] if health else 0,deck_health[len(deck_health)//2] if deck_health else 350)
        atk = int(max(145, min(900, int(median * .43))))
        if self.surv_boss_baseline is None:self.surv_boss_baseline=(hp,atk)
        hp,atk=self.surv_boss_baseline
        power_hp,power_atk=guardians.boss_power(tier)
        # Later encounters have minimum strength even if the first army was small.
        if tier:
            hp=max(hp,125000);atk=max(atk,280)
        hp=int(hp*power_hp);atk=int(atk*power_atk)
        for e in self.enemies:
            self.puff(e.x, e.y - 20, (150, 100, 185), 4)
        self.enemies.clear()
        self.haz.clear()
        self.shots.clear()
        self.events.clear()
        # Recall living allies to the hive deployment point on each guardian arrival.
        for u in living:
            u.entry_push = (u.x, min(u.x, CAT_BASE_X + 50), .90)
            u.moving = False
            u.lunge = u.kb_t = u.kb_v = 0.
        for x in range(CAT_BASE_X+85,ENEMY_BASE_X,110):
            self.spawn_fx("fx_ring_big",x,GROUND+8,fps=15)
            self.puff(x,GROUND-5,(243,175,63),12)
        self.flash=.25
        self.add_shake(.85)
        key=guardians.next_key(self.surv_guardians)
        spec=guardians.SPECS[key];eid=spec["id"]
        # The cumulative ladder already incorporates each guardian tier.
        d = dict(ENEMIES[eid], id=eid, hp=hp, atk=atk, base_atk=atk,relic_boss=key)
        boss = Unit(d, 1)
        guardians.initialize(boss,key)
        boss.cd = 1.0
        self.enemies.append(boss)
        self.surv_guardian = boss
        self.surv_guardian_phase = 1
        self.surv_guardian_timer = 3.5
        self.surv_guardian_windup = 0.0
        self.money = float(self.max_money)
        self.sv["surv_best"] = max(self.sv.get("surv_best", 0), self.time)
        self.save()
        self.banner_say(f"MINUT {self.surv_guardian_minute}: {spec['name'].upper()}!", "enter_"+key)

    def update_survival_guardian(self, dt):
        boss = self.surv_guardian
        if boss.hp <= 0:
            return
        if boss.guardian_key!="amber":
            guardians.tick(self,boss,dt,globals());return
        frac = boss.hp / boss.max
        phase = 1 if frac > 0.70 else 2 if frac > 0.35 else 3
        if phase != self.surv_guardian_phase:
            self.surv_guardian_phase = phase
            boss.d["atkcd"] = (1.20, 1.02, .87)[phase - 1]
            boss.d["atk"] = int(boss.d["base_atk"]*(1.,1.22,1.48)[phase-1])
            boss.d["speed"] = (64,76,88)[phase-1]
            self.puff(boss.x,boss.y-100,(255,179,65),45)
            self.add_shake(.4)
            self.banner_say(("GUARDIÀ", "FASE 2: RUPTURA", "FASE 3: ÚLTIMA RESISTÈNCIA")[phase - 1], "roar")
        if self.surv_guardian_windup > 0:
            self.surv_guardian_windup -= dt
            if self.surv_guardian_windup <= 0:
                radius=(185,205,225)[phase-1]
                nearby=[u for u in self.cats if u.hp>0 and abs(u.x-boss.x)<=radius]
                for u in nearby:
                    self.hurt(boss,u,max(boss.d["atk"]*.80,u.max*(.26,.33,.40)[phase-1]))
                if abs(self.cat_base.x-boss.x)<=radius+self.cat_base.r:
                    self.hurt(boss,self.cat_base,boss.d["atk"]*1.25)
                boss.lunge_len=.84
                boss.lunge=.28
                self.spawn_fx("fx_ring_big", boss.x-65, GROUND + 8, fps=12)
                self.puff(boss.x-65,GROUND-2,(255,183,71),36)
                self.add_shake(0.40)
                sfx("impact_amber")
                self.surv_guardian_timer = (5.0, 4.0, 3.0)[phase - 1]
        else:
            self.surv_guardian_timer -= dt
            if self.surv_guardian_timer <= 0 and boss.lunge<=0:
                self.surv_guardian_windup = 1.30
                self.puff(boss.x,boss.y-90,(250,167,47),24)
                sfx("warn")

    def update_level(self, dt):
        st = self.stage
        empire.tick_boss(self,dt,globals())
        empire.tick_level(self,dt,globals())
        if st.get("defense"):
            self.defense_wave-=dt
            if self.defense_wave<=0 and len(self.enemies)<st["cap"]:
                self.defense_wave=max(1.7,4.0-self.time/45.)
                self.spawn_enemy(random.choice(st["defense_pool"]))
        if st.get("survival"):
            t = self.time
            hp, atk, interval, cap = self.survival_curve(t,self.surv_guardians)
            st["mult"], st["amult"], st["cap"] = hp, atk, int(cap)
            if t >= 1200 and not self.surv15_done:
                self.surv15_done = True
                self.surv_prompt = True
                sfx("warn")
            if t >= 1200 and not self.surv20_done:
                self.surv20_done = True
                for k in self.sv["owned"]:
                    if self.sv["owned"][k] < MAX_LV:
                        self.sv["owned"][k] += 1
                self.surv20_new = "eternal" not in self.sv["skins"]
                if self.surv20_new:
                    self.unlock_skin("eternal")
                    self.sv["pollen"] += 100
                self.save()
            if self.surv_prompt:
                return
            if t >= 1800 and not self.surv30_started:
                self.surv30_started = True
                self.start_survival_guardian()
            elif self.surv30_started and self.surv_guardian is None and t >= self.surv_next_guardian:
                self.surv_guardian_minute = int(self.surv_next_guardian//60)
                self.start_survival_guardian()
                self.add_shake(.5)
            if self.surv_guardian is not None:
                self.update_survival_guardian(dt)
                self.banner[1] = max(0.0, self.banner[1] - dt)
                self.flash = max(0.0, self.flash - dt)
                return
            if self.surv30_started and t >= self.surv_next_milestone:
                minute = int(t//300)*5
                self.surv_next_milestone = (minute+5)*60
                self.banner_say(f"MINUT {minute}: nova onada!", "warn")
            self.surv_t -= dt
            if self.surv_t <= 0 and len(self.enemies) < st["cap"]:
                self.surv_t = interval
                self.spawn_enemy(random.choice(self.survival_pool(t,self.surv_guardians)))
            self.surv_boss -= dt
            if self.surv_boss <= 0 and len(self.enemies) < st["cap"]:
                self.surv_boss = max(50.,125.-18.*self.surv_guardians)
                eid = random.choice(self.survival_minis(t,self.surv_guardians))
                self.banner_say("ALERTA: " + ENEMIES[eid]["name"] + "!")
                self.spawn_enemy(eid)
        for i, ev in enumerate(st.get("events", [])):
            if i not in self.ev_done and self.time >= ev["t"]:
                self.ev_done.add(i)
                self.banner_say(ev["msg"])
                self.spawn_group(ev["units"])
        hz = st.get("hazard")
        if hz:
            self.haz_t -= dt
            if self.haz_t <= 0:
                self.haz_t = hz["every"]
                for _ in range(hz["count"]):
                    self.add_marker(random.uniform(230, ENEMY_BASE_X - 130), hz["kind"], hz["dmg"])
        if st["boss"]:
            frac = self.enemy_base.hp / self.enemy_base.max
            ph = 0 if frac > 0.66 else (1 if frac > 0.33 else 2)
            if ph != self.phase:
                self.phase = ph
                self.banner_say(("", "FASE 2: LA REINA S'ENFURISMA!", "FASE 3: FÚRIA FINAL!")[ph], "roar")
                self.add_shake(0.5)
                self.flash = 0.3
                self.spawn_group([("wasp", min(2 + ph,max(0,st["cap"]-len(self.enemies))))])
            b = self.boss_t
            b["barrage"] -= dt
            if b["barrage"] <= 0:
                b["barrage"] = (18.0, 14.0, 11.0)[ph]
                self.barrage((2, 3, 4)[ph], (90, 110, 135)[ph])
            b["spawn"] -= dt
            if b["spawn"] <= 0:
                b["spawn"] = (22.0, 18.0, 14.0)[ph]
                self.spawn_group([("wasp", min((1, 2, 3)[ph],max(0,st["cap"]-len(self.enemies))))])
            if ph >= 1:
                b["guard"] -= dt
                if b["guard"] <= 0:
                    b["guard"] = 48.0 if ph == 1 else 36.0
                    if len(self.enemies)<st["cap"]:self.spawn_group([("hornet_guard", 1)])
        for m in self.haz:
            m["t"] -= dt
        for m in [m for m in self.haz if m["t"] <= 0]:
            self.trigger_marker(m)
        self.haz = [m for m in self.haz if m["t"] > 0]
        self.banner[1] = max(0.0, self.banner[1] - dt)
        self.flash = max(0.0, self.flash - dt)

    def add_dying(self, u):
        if getattr(u,"guardian_key",None) not in (None,"amber") and not self.headless:
            self.dying.append(dict(guardian=u.guardian_key,x=u.x,y=u.y-u.d["hover"],vx=0.,vy=0.,rot=0.,rv=0.,t=0.))
            self.puff(u.x,u.y-70,guardians.SPECS[u.guardian_key]["color"],65);self.add_shake(.65);return
        if u.d.get("id")=="eternal_guardian" and not self.headless:
            self.dying.append(dict(titan=True,img=u.last_img,x=u.x,y=u.y,vx=0.,vy=0.,rot=0.,rv=0.,t=0.))
            self.puff(u.x,u.y-95,(247,176,63),70);self.add_shake(.65);return
        if u.last_img is None:
            return
        if len(self.dying)>=48:self.dying.pop(0)
        self.dying.append(dict(img=u.last_img, x=float(u.last_c[0]), y=float(u.last_c[1]),
                               vx=-u.dir * random.uniform(30, 90), vy=random.uniform(-190, -110), rot=0.0,
                               rv=random.choice((-1, 1)) * random.uniform(240, 520), t=0.0))

    def puff(self, x, y, col, n=8):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(30, 110)
            self.parts.append([x, y, math.cos(a) * s, math.sin(a) * s - 40,
                               random.uniform(0.4, 0.8), random.uniform(3, 6), col])
        if len(self.parts)>480:del self.parts[:-480]

    # ---- El Cau: domesticar enemics (procés llarg i car) i aliat salvatge
    def tame_elite(self, eid):
        return ENEMIES[eid]["reward"] >= 200

    def tame_need(self, eid):
        return 100 if self.tame_elite(eid) else 40

    def tame_cost(self, eid):
        return (6000, 40) if self.tame_elite(eid) else (1500, 12)

    def tame_secs(self, eid):
        return 600 if self.tame_elite(eid) else 180

    def tame_candidates(self):
        return [k for k in bestiary_order() if k in self.sv["seen"] and k not in ("hornet_guard", *guardians.IDS)]

    def start_tame(self, eid):
        if self.sv["progress"] < MAIN_STAGES or self.sv.get("tame_job") or eid in self.sv["tamed"]:
            return
        mel, pol = self.tame_cost(eid)
        if self.sv["ess"].get(eid, 0) < self.tame_need(eid) or self.sv["mel"] < mel or self.sv["pollen"] < pol:
            self.say("Et falta essència, mel o pol·len.")
            return
        self.sv["ess"][eid] -= self.tame_need(eid)
        self.sv["mel"] -= mel
        self.sv["pollen"] -= pol
        self.sv["tame_job"] = {"key": eid, "end": _time.time() + self.tame_secs(eid)}
        self.ui_say("Incubant " + ENEMIES[eid]["name"])
        sfx("magic")
        self.save()

    def check_tame(self):
        job = self.sv.get("tame_job")
        if job and _time.time() >= job["end"]:
            self.sv["tamed"][job["key"]] = LOYALTY_MAX
            self.sv["tame_job"] = None
            self.ui_say("Has domesticat: " + ENEMIES[job["key"]]["name"] + "!")
            sfx("levelup")
            self.save()

    def feed_tamed(self, eid):
        if self.sv["ess"].get(eid, 0) >= FEED_ESS and eid in self.sv["tamed"]:
            self.sv["ess"][eid] -= FEED_ESS
            self.sv["tamed"][eid] = LOYALTY_MAX
            sfx("coin")
            self.save()

    def equip_wild(self, eid):
        if self.sv["tamed"].get(eid, 0) > 0:
            self.sv["wild"] = None if self.sv.get("wild") == eid else eid
            self.save()

    def wild_data(self):
        k = self.sv.get("wild")
        if not k or self.sv["tamed"].get(k, 0) <= 0:
            return None
        e = ENEMIES[k]
        d = dict(e)
        d.update(key="wild_" + k, id=k, cost=int(round((e["reward"] * 4 + e["hp"] / 6) / 5.0) * 5), cd=20.0 + e["hp"] / 500.0,
                 hp=e["hp"] * 0.75, atk=e["atk"] * 0.75, role="Salvatge", tank=False, air=bool(e["ranged"] or e["hover"] >= 30), evo=False)
        return d

    def spawn_wild(self):
        d = self.wild
        if not d or self.wild_cd > 0 or self.money < d["cost"]:
            return
        if len(self.cats) >= self.bee_cap():
            self.cap_notice()
            return
        sp = d.get("sprite", d["id"])
        if not self.headless and "tamed_" + sp not in IMG:
            IMG["tamed_" + sp] = [pygame.transform.flip(f, True, False) for f in IMG["enemy_" + sp]]
        self.money -= d["cost"]
        self.wild_cd = d["cd"]
        self.cats.append(Unit(dict(d), 0))
        self.wild_used = True
        sfx("roar", 0.5)

    def set_rescue_target(self, key):
        if key in self.sv["captured"]:
            self.sv["rescue_target"] = key
            self.ui_say("Rescatant: " + BEE_BY_KEY[key]["name"])
            self.save()

    def capture_deck(self):
        """A defeat captures one trained bee, not the entire accumulated collection."""
        eligible=[d["key"] for d in self.deck if d["key"] in self.sv["owned"] and d["key"]!="honey"]
        keys=sorted(eligible,key=lambda k:self.sv["owned"][k],reverse=True)[:1] if len(self.sv["owned"])>1 else []
        self.captured_now = list(keys)
        for k in keys:
            if k in self.sv["owned"]:
                del self.sv["owned"][k]
                self.sv["evo"].pop(k, None)
                self.sv.get("branches",{}).pop(k,None)
                self.sv["mut"].pop(k, None)              # la mutació depèn de l'evolució: també es perd
                self.sv.get("lab_genes",{}).pop(k,None)
                self.sv.get("legend_levels",{}).pop(k,None);self.sv.get("legend_paths",{}).pop(k,None)
                if k in self.sv.get("legend_awakened",[]):self.sv["legend_awakened"].remove(k)
                self.sv["captured"][k] = 0
        if not self.sv["owned"]:
            self.sv["owned"]["honey"] = 1
            self.sv["captured"].pop("honey", None)
        self.sv["deck"] = expansion.fit_deck(self.sv,self.sv["deck"],self.deck_size) or expansion.fit_deck(self.sv,list(self.sv["owned"])[:3],self.deck_size)
        self.ensure_rescue_target()

    def ensure_rescue_target(self):
        """Si hi ha abelles captives i cap de triada, tria la primera: així els enemics derrotats no es perden."""
        cap = self.sv["captured"]
        if cap and self.sv.get("rescue_target") not in cap:
            self.sv["rescue_target"] = next(iter(cap))

    def record_stats(self):
        for k_, n_ in self.ess_gain.items():
            self.sv["ess"][k_] = self.sv["ess"].get(k_, 0) + n_
        self.sv["stats"]["royal_kills"] = self.sv["stats"].get("royal_kills", 0) + self.ess_gain.get("royal_spawn", 0)
        self.ess_gain = {}
        if self.wild_used and self.sv.get("wild") in self.sv["tamed"]:
            w_ = self.sv["wild"]
            self.sv["tamed"][w_] = max(0, self.sv["tamed"][w_] - 1)
            if self.sv["tamed"][w_] <= 0:
                self.sv["wild"] = None
                self.ui_say("%s està cansat: alimenta'l a la Cau" % ENEMIES[w_]["name"])
        self.wild_used = False
        self.ensure_rescue_target()
        tgt = self.sv.get("rescue_target")
        if tgt in self.sv["captured"]:                       # només es rescata l'abella triada
            self.sv["captured"][tgt] += self.kills
            if self.sv["captured"][tgt] >= RESCUE_NEED[BEE_BY_KEY[tgt]["rarity"]]:
                self.sv["captured"].pop(tgt)
                self.gain_bee(tgt)
                self.rescued_now.append(tgt)
                self.sv["rescue_target"] = None
                self.ensure_rescue_target()
                self.sv["stats"]["rescued"] = self.sv["stats"].get("rescued", 0) + 1
                self.ui_say("Has rescatat " + BEE_BY_KEY[tgt]["name"] + "!" + (" Ara: " + BEE_BY_KEY[self.sv["rescue_target"]]["name"]
                                                                                if self.sv.get("rescue_target") else ""))
        st = self.sv["stats"]
        st["kills"] += self.kills
        st["spawned"] += self.spawned
        st["cannons"] += self.cannons_used
        st["time"] = st.get("time", 0.0) + self.time
        st["dmg"] = st.get("dmg", 0) + sum(self.dmg_by.values())
        bb = st.setdefault("by_bee", {})
        for k, n in self.spawned_by.items():
            bb[k] = bb.get(k, 0) + n
        self.kills = self.spawned = self.cannons_used = 0
        self.dmg_by, self.spawned_by = {}, {}

    def finish(self, win):
        if getattr(self,"_battle_finished",False):
            return
        self._battle_finished = True
        dmg_list = sorted([(d["key"], self.dmg_by.get(d["key"], 0)) for d in self.deck], key=lambda kv: -kv[1])
        kills, tm = self.kills, self.time
        mel, pol, flags = self.mel_earned, 0, [False, False, False]
        i = self.stage_i
        if self.stage.get("conquest"):
            if win:
                reward,extra=expansion.conquest_win(self.sv,self.stage["conquest"]);mel+=reward;pol+=extra;flags[0]=True
        elif win and not self.stage.get("survival"):
            mel += int(STAGE_REWARD[i][0] * (1 + 0.05 * self.hive_lv("reward")))
            flags = [True] + [self.star_check(c_) for c_ in stage_star_conds(i)]
            stars = sum(flags)
            prev = self.sv["stars"].get(str(i), 0)
            if self.sv["progress"] < i + 1:
                self.sv["progress"] = i + 1
                pol += STAGE_REWARD[i][1]
            else:
                pol += 1                                   # repetició: petit premi
            pol += max(0, stars - max(prev, 1))            # estrelles noves
            if stars > prev:
                self.sv["stars"][str(i)] = stars
        survival = bool(self.stage.get("survival"))
        record = False
        ev = current_event()["id"] if not self.headless else ""
        if win and ev == "mel":
            mel = int(mel * 1.25)
        if win and ev == "pollen":
            pol += 1
        if self.event_on("happy"):
            mel = int(mel * 1.4)
        if win and not self.headless:
            self.ev_add("week")
            if self.event_on("happy"):
                self.ev_add("happy")
            if any(d["key"] in self.spot for d in self.deck):
                self.ev_add("spot")
        if survival and kills > self.sv.get("surv_kills", 0):
            self.sv["surv_kills"] = kills
        if survival:
            if self.surv_guardians:
                mel += 5000 + 2500 * (self.surv_guardians - 1)
                pol += 50 + 25 * (self.surv_guardians - 1)
                self.sv["surv_guardians_best"] = max(self.sv.get("surv_guardians_best", 0), self.surv_guardians)
            mel += int(tm * 3)
            pol += int(tm // 150) + (10 if tm >= 900 else 0)
            if tm > self.sv.get("surv_best", 0):
                self.sv["surv_best"] = tm
            record = tm > self.surv_record_start
        self.daily_add("kills", self.kills)
        self.daily_add("spawned", self.spawned)
        self.daily_add("cannons", self.cannons_used)
        if win:
            self.daily_add("wins")
        xp,old,new=hive_evolution.earn(self.sv,getattr(self,"battle_skin",self.sv.get("skin","classic")),tm,kills,self.spawned,win,self.surv_guardians if survival else 0)
        self.record_stats()
        if self.sv.get("hive_active"):expansion.research_reward(self.sv,kills,win)
        new_relics = relics.unlock(self.sv)
        self.relic_new.extend(new_relics)
        if new_relics:
            sfx(relic_sound(new_relics))
        if new>old:self.ui_say("Rusc Nv "+str(new+1)+"!")
        st = self.sv["stats"]
        if not survival:
            st["wins" if win else "losses"] = st.get("wins" if win else "losses", 0) + 1
        self.sv["mel"] += mel
        self.sv["pollen"] += pol
        self.result = dict(win=win, mel=mel, pollen=pol, kills=kills, time=tm, flags=flags, dmg=dmg_list,
                           survival=survival, record=record, hive_xp=xp, relic_new=list(self.relic_new),
                           hints=[] if win else self.lose_hint(), rescued=list(self.rescued_now),
                           surv_special=bool(survival and self.surv20_done), surv_new=bool(survival and self.surv20_new), surv_guardian_won=bool(survival and self.surv_guardian_won), surv_guardians=self.surv_guardians if survival else 0)
        if win and self.stage.get("boss") and "royal_spawn" not in self.sv["seen"]:
            self.sv["seen"].append("royal_spawn")
        if not survival and not self.headless and (self.stage.get("boss") or (self.stage.get("finale") and win)):
            if self.stage.get("boss") and not win:
                self.capture_deck()
            self.save()
            self.start_story("finale" if self.stage.get("finale") else ("win" if win else "lose"))
            return
        self.state = "win" if win else "lose"
        if not self.headless:
            self.trans = dict(t=0.35, dur=0.7, style="drip", color=(214, 170, 60) if win else (80, 40, 40),
                              label=None, apply=None, done=True)
        sfx("win" if win else "lose")
        self.save()

    def start_meta(self, x, y):
        self.meta = dict(t=0.0, x=x, y=y, spawned=False)
        self.banner_say("LA LARVA REINA ES TRANSFORMA!", "roar")
        self.add_shake(0.5)

    def butterfly_blast(self, x, y):
        """La Larva Reina esclata en convertir-se en papallona: arrasa tot el mapa si el rusc no està protegit."""
        self.flash = 0.7
        self.add_shake(1.0)
        sfx("boom")
        if self.shielded:
            self.shield_fx = 2.0
            self.banner_say("L'escut ha absorbit l'explosió!", "levelup")
            sfx("levelup")
            return
        keep = [e for e in self.enemies if e.d["id"] == "royal_butterfly"]
        for u in list(self.cats) + [e for e in self.enemies if e.d["id"] != "royal_butterfly"]:
            self.add_dying(u)
            u.hp = 0
        self.cats, self.enemies = [], keep
        self.cat_base.hp = 0
        self.explosion_loss = True
        self.expl = dict(t=0.0, x=x, y=y)
        sfx("roar")

    def update_vfx(self, dt):
        for p in self.parts:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 120 * dt
            p[4] -= dt
        self.parts = [p for p in self.parts if p[4] > 0]
        for dd in self.dying:
            dd["t"] += dt
            dd["x"] += dd["vx"] * dt
            dd["y"] += dd["vy"] * dt
            dd["vy"] += 0 if dd.get("titan") or dd.get("guardian") else 620 * dt
            dd["rot"] += dd["rv"] * dt
        self.dying = [dd for dd in self.dying if dd["t"] < (3.0 if dd.get("titan") else 2.0 if dd.get("guardian") else .75)]

    def update_expl(self, dt):
        e = self.expl
        e["t"] += dt
        self.shake = max(self.shake, 0.9 * max(0.0, 1 - e["t"] / 2.2))
        self.update_vfx(dt)
        if e["t"] < 0.2 or (e["t"] * 20) % 1 < dt * 20:
            for _ in range(2):
                self.puff(e["x"] + random.uniform(-200, 200), e["y"] + random.uniform(-120, 60), random.choice(((255, 200, 80), (255, 120, 40), (250, 250, 230))), 6)
        if e["t"] >= 2.4:
            self.expl = None
            self.finish(False)

    def update_meta(self, dt):
        m = self.meta
        m["t"] += dt
        self.banner[1] = max(self.banner[1], 0.5)
        self.shake = max(self.shake, 0.15)
        for f in self.fx:
            f["t"] += dt
        if m["t"] >= 2.4 and not m["spawned"]:
            m["spawned"] = True
            self.spawn_enemy("royal_butterfly")
            self.enemies[-1].x = min(ENEMY_BASE_X - 40, m["x"])
            self.butterfly_blast(m["x"], m["y"])
        if m["t"] >= 3.4:
            self.meta = None

    def update(self, dt):
        if self.expl:
            self.update_expl(dt)
            return
        if self.meta:
            self.update_meta(dt)
            return
        self.shield_fx = max(0.0, self.shield_fx - dt)
        self.time += dt
        self.shake = max(0.0, self.shake - dt * 1.6)
        self.abil_cd = [max(0.0, c - dt) for c in self.abil_cd]
        self.wild_cd = max(0.0, self.wild_cd - dt)
        if self.money >= 0.95 * self.max_money:
            self.t_full += dt
        tag = "night" if self.night_allowed() and (night_amount(self.time) > 0.6 or self.stage.get("night")) else "day"
        if tag != self.daytag:
            self.daytag = tag
            if not self.headless:
                self.banner_say("Es fa de nit..." if tag == "night" else "Surt el sol!", "warn")
        self.money = min(self.max_money, self.money + self.income * dt)
        self.cannon = min(self.cannon_time, self.cannon + dt)
        self.cds = [max(0, c - dt) for c in self.cds]
        self.cannon_vis = max(0, self.cannon_vis - dt)
        self.kick = max(0.0, self.kick - dt)
        rg = self.hive_lv("regen")
        rate = 0.0002 * rg + self.skin_bonus("regen") + self.relic_bonus("regen")
        if rate and self.cat_base.hp > 0:
            self.cat_base.hp = min(self.cat_base.max, self.cat_base.hp + self.cat_base.max * rate * dt)

        for s, st in zip(self.stage["spawns"], self.spawn):
            if self.time >= st["t"] and st["n"] < s[3] and len(self.enemies) < self.stage["cap"]:
                self.spawn_enemy(s[0])
                st["n"] += 1
                st["t"] = self.time + s[2]
        self.update_level(dt)
        self.update_weather(dt)

        for u in self.cats + self.enemies:
            empire_bees.tick(self,u,dt,globals())
            u.update(self, dt)
        for u in self.cats:
            if u.d["key"] == "nurse" and u.hp > 0:
                if evolution.nurse_tick(self,u,dt):
                    sfx("heal")

        for u in self.cats:
            if u.hp <= 0:
                self.lost += 1
                self.puff(u.x, u.y - 25, (196, 170, 90))
                self.add_dying(u)
                sfx("die", 0.6)
        for e in self.enemies:
            if e.hp <= 0:
                self.add_dying(e)
                if e.d["id"] == "royal_larva":
                    self.start_meta(e.x, e.y)
                if e.d["id"] == "royal_butterfly":
                    self.butterfly_dead = True
                if e.d["reward"] >= 200:
                    self.add_shake(0.4)
                    self.hitstop = max(self.hitstop, 0.08)
                self.money = min(self.max_money, self.money + e.d["reward"] * (1 + 0.08 * self.hive_lv("bounty")) * self.wallet_loot())
                self.kills += 1
                if e is not getattr(self,"surv_guardian",None):
                    found,dust=relics.roll(self.sv,"elite" if e.d["reward"]>=200 else "enemy")
                    if found:
                        self.relic_new.extend(found)
                        self.banner_say("RELÍQUIA: "+loc.tr(relics.CAT[found[0]]["name"]),relic_sound(found))
                    if dust and not found:self.ui_say(expansion.L("Pols de relíquia: +","Relic dust: +")+str(dust))
                    if found or dust:self.save()
                self.ess_gain[e.d["id"]] = self.ess_gain.get(e.d["id"], 0) + 1
                self.mel_earned += max(1, e.d["reward"] // 2)
                if e.d["id"] not in self.sv["seen"]:
                    self.sv["seen"].append(e.d["id"])
                self.puff(e.x, e.y - 25, (120, 150, 100))
                self.floats.append([e.x, e.y - 50, 0.9, f"+{e.d['reward']}"])
                if len(self.floats)>48:del self.floats[:-48]
                sfx("die", 0.5)
        self.cats = [c for c in self.cats if c.hp > 0]
        self.enemies = [e for e in self.enemies if e.hp > 0]
        if self.stage.get("survival") and self.surv_guardian is not None and self.surv_guardian.hp <= 0:
            self.surv_guardian_won = True
            self.surv_guardians += 1
            found=relics.record_boss(self.sv,self.surv_guardian.d.get("relic_boss","amber"))
            if self.surv_guardians==10:found.extend(relics.record_boss(self.sv,"eternity"))
            for summon in getattr(self.surv_guardian,"guardian_summons",[]):
                if summon in self.enemies:self.enemies.remove(summon)
            self.relic_new.extend(found)
            self.save()  # persist guardian trial completion even when the relic roll only grants dust
            self.surv_guardian = None
            self.surv_guardian_windup = 0.0
            # A minimum two-minute interval avoids back-to-back bosses after a long fight.
            self.surv_next_guardian = max((self.surv_guardian_minute+10)*60, (int(self.time//60)+3)*60)
            self.surv_t, self.surv_boss = 8.0, max(35.,100.-12.*self.surv_guardians)
            self.banner_say("RELÍQUIA: "+relics.CAT[found[0]]["name"] if found else "GUARDIÀ DERROTAT! L’eixam continua.", relic_sound(found))
            self.add_shake(.4)
        for u in self.cats:
            u.x = max(CAT_BASE_X, min(ENEMY_BASE_X - 50, u.x))
        for u in self.enemies:
            u.x = min(ENEMY_BASE_X, max(CAT_BASE_X + 20, u.x))

        for p in self.parts:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 120 * dt
            p[4] -= dt
        self.parts = [p for p in self.parts if p[4] > 0]
        for f in self.floats:
            f[1] -= 30 * dt
            f[2] -= dt
        self.floats = [f for f in self.floats if f[2] > 0]
        for dd in self.dying:
            dd["t"] += dt
            dd["x"] += dd["vx"] * dt
            dd["y"] += dd["vy"] * dt
            dd["vy"] += 0 if dd.get("titan") or dd.get("guardian") else 620 * dt
            dd["rot"] += dd["rv"] * dt
        self.dying = [dd for dd in self.dying if dd["t"] < (3.0 if dd.get("titan") else 2.0 if dd.get("guardian") else .75)]
        keep = []
        for s in self.shots:
            s["t"] += dt
            if s["t"] >= s["dur"]:
                s["cb"]()
            else:
                keep.append(s)
        self.shots = keep
        for e in self.events:
            e[0] -= dt
            if e[0] <= 0:
                e[1]()
        self.events = [e for e in self.events if e[0] > 0]
        for f in self.fx:
            f["t"] += dt
        self.fx = [f for f in self.fx if int(f["t"] * f["fps"]) < len(IMG[f["name"]])]

        if self.enemy_base.hp<=0 and empire.boss_pending(self):
            empire.tick_boss(self,0.,globals())
            self.enemy_base.hp=1
        if self.stage.get("finale") and not self.butterfly_dead:
            if self.enemy_base.hp <= 0:
                self.enemy_base.hp = 1
                if not self.finale_larva and not any(e.d["id"] in ("royal_larva", "royal_butterfly") for e in self.enemies):
                    self.finale_larva = True
                    self.banner_say("LA LARVA REINA!", "roar")
                    self.spawn_enemy("royal_larva")
        if self.relic_bonus("revive") and not self.relic_revived and self.cat_base.hp<self.cat_base.max*.20:
            self.relic_revived=True
            self.cat_base.hp=min(self.cat_base.max,self.cat_base.hp+self.cat_base.max*self.relic_bonus("revive"))
            self.banner_say("LLAVOR IMMORTAL!", "heal")
        if self.stage.get("hunt_goal") and self.kills>=self.stage["hunt_goal"] and self.cat_base.hp>0:
            self.finish(True)
        elif self.stage.get("defense") and self.time>=self.stage["defense"] and self.cat_base.hp>0:
            self.finish(not self.stage.get("hunt_goal"))
        elif self.enemy_base.hp <= 0 and not self.stage.get("survival") and not self.stage.get("defense") and not self.stage.get("hunt_goal"):
            self.finish(True)
        elif self.cat_base.hp <= 0:
            if (not self.headless or getattr(self,"simulate_continues",False)) and self.continues < CONT_MAX:
                self.cont_prompt = True
                sfx("lose")
            else:
                self.finish(False)

    # ------------------------------------------------- RUSC, BOTIGA, DIÀRIES
    def weather_ok(self):
        return (not self.headless) and not self.stage.get("survival") and self.night_allowed()

    def weather_speed(self, side):
        w = self.weather
        if not w:
            return 1.0
        if w["kind"] == "rain":
            return 0.7 if side == w["side"] else 1.0
        if w["kind"] == "storm":
            return 0.85
        return 1.0

    def weather_range(self):
        w = self.weather
        return 0.6 if (w and w["kind"] == "fog") else 1.0

    def start_weather(self):
        kind = random.choice(("rain", "rain", "storm", "fog"))
        side = random.choice((0, 1))
        self.weather = dict(kind=kind, side=side, t=0.0, dur=random.uniform(20, 35), bolt=3.0)
        if kind == "rain":
            self.banner_say("Plou! " + ("Les abelles van més lentes" if side == 0 else "Els enemics van més lents"), "warn")
        elif kind == "storm":
            self.banner_say("Tempesta! Pluja i llamps", "roar")
        else:
            self.banner_say("Boira: els atacs a distància arriben menys lluny", "warn")

    def update_weather(self, dt):
        if not self.weather_ok():
            return
        w = self.weather
        if w:
            w["t"] += dt
            if w["kind"] == "storm":
                w["bolt"] -= dt
                if w["bolt"] <= 0:
                    w["bolt"] = random.uniform(3.5, 6.5)
                    self.add_marker(random.uniform(230, ENEMY_BASE_X - 130), "lightning", 110)
            if w["t"] >= w["dur"]:
                self.weather = None
                self.weather_next = random.uniform(45, 90)
                self.banner_say("El temps millora", "magic")
        else:
            self.weather_next -= dt
            if self.weather_next <= 0:
                if random.random() < 0.4:
                    self.start_weather()
                else:
                    self.weather_next = random.uniform(30, 60)

    def night_allowed(self):
        st = self.stage
        return not (st.get("boss") or st["bg"] in INDOOR_BG or st["bg"].startswith("bg_empire_"))

    def active_events(self):
        return [e for e in news_events() if e["active"]]

    def event_on(self, eid):
        if self.headless:
            return False
        return any(e["id"] == eid and e["active"] for e in news_events())

    def spot_keys(self):
        if self.headless:
            return set()
        for e in news_events():
            if e["id"] == "spot":
                return set(e["bees"])
        return set()

    def hive_lv(self, key):
        return self.sv["hive"].get(key, 0)

    def hive_cost(self, key):
        u = HIVE_BY_ID[key]
        return int(u["base"] * (self.hive_lv(key) + 1) ** 1.45)

    def buy_hive(self, key):
        if key == "cannon":
            return self.upgrade_cannon()
        if self.hive_lv(key) >= HIVE_MAX or self.sv["mel"] < self.hive_cost(key):
            return
        old_tier = hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
        self.sv["mel"] -= self.hive_cost(key)
        self.sv["hive"][key] = self.hive_lv(key) + 1
        sfx("coin")
        self.notify_hive_tier(old_tier)
        self.save()

    def notify_hive_tier(self, old):
        new = hive_evolution.tier(self.sv,HIVE_BY_ID,HIVE_MAX,MAX_CANNON)
        if new > old:
            self.say("Rusc evolucionat: "+hive_evolution.STAGES[new][1]+"!")
            sfx("levelup")

    def toggle_armed(self, key):
        if self.sv["items"].get(key, 0) > 0:
            self.sv["armed"][key] = not self.sv["armed"].get(key, False)
            self.save()

    def refresh_daily(self):
        today = datetime.date.today().isoformat()
        dm = self.sv["dm"]
        if dm.get("date") != today:
            rnd = random.Random(today)
            self.sv["dm"] = dict(date=today, ids=[m["id"] for m in rnd.sample(DAILY_POOL, 3)], claimed=[], prog={})
        iso = datetime.date.today().isocalendar()
        wk_key = "%d-W%02d" % (iso[0], iso[1])
        if self.sv["wk"].get("week") != wk_key:
            rnd = random.Random(wk_key)
            self.sv["wk"] = dict(week=wk_key, ids=[m["id"] for m in rnd.sample(WEEKLY_POOL, 3)], claimed=[], prog={})
        self.shop_check()

    def daily_add(self, stat, n=1):
        if n:
            for key in ("dm", "wk"):
                p = self.sv[key]["prog"]
                p[stat] = p.get(stat, 0) + n

    def reward_text(self, m):
        parts = []
        if m.get("mel"):
            parts.append(f"{m['mel']} mel")
        if m.get("pollen"):
            parts.append(f"{m['pollen']} pol·len")
        return " i ".join(parts)

    def ui_say(self, text):
        self.ui_floats.append([text, 2.4])

    def weekly_prog(self, m):
        return min(m["val"], self.sv["wk"]["prog"].get(m["stat"], 0))

    def weekly_claimable(self):
        wk = self.sv["wk"]
        return sum(1 for mid in wk["ids"] if mid not in wk["claimed"] and self.weekly_prog(WEEKLY_BY_ID[mid]) >= WEEKLY_BY_ID[mid]["val"])

    def claim_weekly(self, mid):
        m = WEEKLY_BY_ID[mid]
        wk = self.sv["wk"]
        if mid in wk["claimed"] or self.weekly_prog(m) < m["val"]:
            return
        wk["claimed"].append(mid)
        self.sv["mel"] += m.get("mel", 0)
        self.sv["pollen"] += m.get("pollen", 0)
        self.ui_say("+" + self.reward_text(m))
        sfx("levelup")
        self.save()

    def daily_prog(self, m):
        return min(m["val"], self.sv["dm"]["prog"].get(m["stat"], 0))

    def daily_claimable(self):
        dm = self.sv["dm"]
        return sum(1 for mid in dm["ids"] if mid not in dm["claimed"] and self.daily_prog(DAILY_POOL_BY_ID[mid]) >= DAILY_POOL_BY_ID[mid]["val"])

    def claim_daily(self, mid):
        m = DAILY_POOL_BY_ID[mid]
        dm = self.sv["dm"]
        if mid in dm["claimed"] or self.daily_prog(m) < m["val"]:
            return
        dm["claimed"].append(mid)
        self.sv["mel"] += m.get("mel", 0)
        self.sv["pollen"] += m.get("pollen", 0)
        self.ui_say("+" + self.reward_text(m))
        sfx("coin")
        self.save()

    def gift_ready(self):
        return self.sv.get("daily", "") != datetime.date.today().isoformat()

    def claim_gift(self):
        today = datetime.date.today()
        if not self.gift_ready():
            self.say("Ja has recollit el regal d'avui.")
            return
        last = self.sv.get("daily", "")
        yest = (today - datetime.timedelta(days=1)).isoformat()
        self.sv["streak"] = self.sv.get("streak", 0) + 1 if last == yest else 1
        n = min(self.sv["streak"], 7)
        mel, pol = 100 + 50 * n, 1 + n // 3
        self.sv["mel"] += mel
        self.sv["pollen"] += pol
        self.sv["daily"] = today.isoformat()
        self.ui_say(f"Regal: +{mel} mel i +{pol} pol·len")
        sfx("reveal")
        self.save()

    # --- botiga (tot amb pol·len)
    def shop_slot(self):
        n = datetime.datetime.now()
        return "%s-%d" % (n.date().isoformat(), n.hour // 12)

    def shop_check(self):
        sh = self.sv["shop"]
        if sh.get("slot") != self.shop_slot():
            sh["slot"], sh["bee_bought"], sh["lvl_bought"] = self.shop_slot(), False, False
        today = datetime.date.today().isoformat()
        if sh.get("day") != today:
            sh["day"], sh["mel"] = today, {}

    def shop_timer(self):
        n = datetime.datetime.now()
        secs = (12 - n.hour % 12) * 3600 - n.minute * 60 - n.second
        return "%dh %02dm" % (secs // 3600, (secs % 3600) // 60)

    def shop_offer(self):
        rnd = random.Random(self.shop_slot())
        new = [b for b in BEE_UNITS if b["key"] not in self.sv["owned"] and empire_bees.available(self.sv,b)]
        if new:
            b = rnd.choice(new)
            return dict(key=b["key"], kind="new", cost=BEE_PRICE[b["rarity"]])
        low = [b for b in BEE_UNITS if self.sv["owned"].get(b["key"], 0) < MAX_LV and empire_bees.available(self.sv,b)]
        if not low:                                   # totes al màxim: no hi ha res per vendre
            return dict(key=rnd.choice([b for b in BEE_UNITS if empire_bees.available(self.sv,b)])["key"], kind="max", cost=0)
        return dict(key=rnd.choice(low)["key"], kind="lvl", cost=24)

    def shop_offer2(self):
        rnd = random.Random(self.shop_slot() + "b")
        low = [b for b in BEE_UNITS if 0 < self.sv["owned"].get(b["key"], 0) < MAX_LV]
        if not low:
            return dict(key=BEE_UNITS[0]["key"], kind="max", cost=0)
        return dict(key=rnd.choice(low)["key"], kind="lvl", cost=24)

    def buy_offer2(self):
        of = self.shop_offer2()
        sh = self.sv["shop"]
        if of["kind"] == "max" or sh.get("lvl_bought") or self.sv["pollen"] < of["cost"] or of["key"] not in self.sv["owned"]:
            return
        if self.sv["owned"][of["key"]] >= MAX_LV:
            return
        self.sv["pollen"] -= of["cost"]
        sh["lvl_bought"] = True
        self.sv["owned"][of["key"]] += 1
        self.say("Compra feta: +1 nivell a " + BEE_BY_KEY[of["key"]]["name"])
        sfx("coin")
        self.save()

    def buy_offer(self):
        of = self.shop_offer()
        sh = self.sv["shop"]
        if of["kind"] == "max" or sh["bee_bought"] or self.sv["pollen"] < of["cost"]:
            return
        self.sv["pollen"] -= of["cost"]
        sh["bee_bought"] = True
        if of["kind"] == "new":
            self.gain_bee(of["key"])
            self.save()
            self.show_newbee(of["key"], "shop")
        else:
            self.sv["owned"][of["key"]] += 1            # shop_offer només ofereix abelles per sota del màxim
        self.say("Compra feta: " + BEE_BY_KEY[of["key"]]["name"])
        sfx("coin")
        self.save()

    def buy_mel(self, i):
        pol, mel, lim = SHOP_MEL[i]
        used = self.sv["shop"]["mel"].get(str(i), 0)
        if used >= lim or self.sv["pollen"] < pol:
            return
        self.sv["pollen"] -= pol
        self.sv["mel"] += mel
        self.sv["shop"]["mel"][str(i)] = used + 1
        sfx("coin")
        self.save()

    def buy_item(self, key):
        it = next(x for x in SHOP_ITEMS if x["id"] == key)
        if self.sv["pollen"] < it["cost"]:
            return
        self.sv["pollen"] -= it["cost"]
        self.sv["items"][key] = self.sv["items"].get(key, 0) + it["n"]
        sfx("coin")
        self.save()

    def buy_slot(self):
        if self.sv["slot6"] or self.sv["pollen"] < SHOP_SLOT_COST:
            return
        self.sv["pollen"] -= SHOP_SLOT_COST
        self.sv["slot6"] = True
        self.say("Ara pots portar 6 abelles!")
        sfx("coin")
        self.save()



# ------------------------------------------------------------ MODE --simulate (sense gràfics)
def run_simulation(argv):
    """Juga cada nivell amb un bot i mostra % de victòries i temps. Serveix per equilibrar amb dades."""
    global IMG
    IMG = HeadlessImg()

    def arg(name, default):
        if name in argv:
            try:
                return int(argv[argv.index(name) + 1])
            except (ValueError, IndexError):
                return default
        return default
    runs, only, lv_over = arg("--runs", 5), arg("--stage", 0), arg("--lv", 0)
    legends = "--legends" in argv
    hive_n = arg("--hive", 0)
    clear = {m["val"]: m["bee"] for m in MISSIONS if m["kind"] == "stage" and m.get("bee")}
    print("Nivell                          Nv  Victòries  Temps mitjà  Equip")
    for si, s in enumerate(STAGES):
        if only and si + 1 != only:
            continue
        own = ["honey", "leafcutter", "bumble"] + [clear[k] for k in sorted(clear) if k <= si]
        if legends:
            own += ["killer", "giant", "queen"]
        by_cost = sorted(own, key=lambda k: -BEE_BY_KEY[k]["cost"])
        top = [k for k in by_cost if k != "guard"][:4]
        tanks = sorted([k for k in own if k not in top], key=lambda k: -BEE_BY_KEY[k]["hp"])
        if tanks:
            top.append(tanks[0])
        if hive_n and len(tanks) > 1:
            top.append(tanks[1])
        deck = sorted(top[:6 if hive_n else 5], key=lambda k: -BEE_BY_KEY[k]["cost"])
        lv = lv_over or s["rec"]
        wins, tsum = 0, 0.0
        for run in range(runs):
            random.seed(1000 * si + run)
            g = Game(headless=True)
            g.sv["owned"] = {k: lv for k in own}
            if si >= 17 or "--evo" in argv:
                g.sv["evo"] = {k: True for k in own}
            g.sv["deck"] = deck
            if hive_n:
                g.sv["hive"] = {u["id"]: hive_n for u in HIVE_UPG}
                g.sv["slot6"] = True
            g.sv["cannon"] = MAX_CANNON if hive_n else min(MAX_CANNON, 1 + lv // 2)
            g.start(si)
            for _ in range(int(900 / STEP)):
                if g.wallet < 5:
                    g.upgrade_wallet()
                if g.cannon >= g.cannon_time and len(g.enemies) >= 3:
                    g.fire_cannon()
                for i in range(len(g.deck)):
                    if g.cds[i] <= 0:
                        if g.money >= g.deck[i]["cost"]:
                            g.spawn_bee(i)
                        elif g.money >= 0.7 * g.deck[i]["cost"]:
                            break          # estalvia uns segons per a l'abella cara
                g.update(STEP)
                if g.state != "play":
                    break
            if g.state == "win":
                wins += 1
                tsum += g.time
        avg = f"{tsum / wins:6.0f} s" if wins else "     -  "
        print(f"{s['name'][:30]:<30}  {lv:>2}  {100 * wins // runs:>7}%   {avg}    {','.join(deck)}")


# ------------------------------------------------------------ PRINCIPAL
def init_display():
    global screen, clock
    try:
        if WEB:
            # Al navegador, SCALED|RESIZABLE fa que SDL canviï la mida del llenç (p. ex. 1000x833) mentre pygbag
            # l'escala amb CSS: la imatge queda deformada i els clics no cauen on es veuen els botons.
            # Amb una mida fixa, pygbag escala el llenç mantenint la proporció i el ratolí quadra.
            screen = pygame.display.set_mode((W, H))
        else:
            screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    except Exception:
        screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("The BattleBees")
    clock = pygame.time.Clock()


def toggle_fullscreen():
    """Al navegador, la pantalla completa la fa el navegador (pygbag torna a escalar el llenç i el ratolí quadra);
    la de SDL deformaria la imatge com abans."""
    if WEB:
        doc = _ls_window().document
        if doc.fullscreenElement:
            doc.exitFullscreen()
        else:
            doc.documentElement.requestFullscreen()
        return
    pygame.display.toggle_fullscreen()


def _ls_window():
    import platform
    return platform.window


def loading_screen(frac, label):
    screen.fill((24, 20, 18))
    t = FONT_M.render(label, True, C_TXT)
    screen.blit(t, t.get_rect(center=(W // 2, H // 2)))
    t2 = FONT_S.render("(la primera vegada triga uns segons; després es desa i va a l'instant)", True, C_GOLD)
    screen.blit(t2, t2.get_rect(center=(W // 2, H // 2 + 36)))
    pygame.draw.rect(screen, C_BORDER, (W // 2 - 202, H // 2 + 62, 404, 24))
    pygame.draw.rect(screen, C_GOLD, (W // 2 - 200, H // 2 + 64, int(400 * frac), 20))
    bx, by = W // 2 - 200 + int(400 * frac), H // 2 + 116 + int(6 * math.sin(frac * 40))
    pygame.draw.ellipse(screen, (240, 190, 40), (bx - 16, by - 10, 32, 20))
    for k in range(3):
        pygame.draw.line(screen, (40, 28, 10), (bx - 8 + k * 8, by - 9), (bx - 8 + k * 8, by + 9), 3)
    pygame.draw.ellipse(screen, (200, 224, 255), (bx - 8, by - 26, 18, 16))
    pygame.draw.circle(screen, (40, 28, 10), (bx + 18, by - 2), 7)
    pygame.display.flip()
    pygame.event.pump()
    if WEB:
        try:
            _ls_window().beeLoading.stage(max(0, min(99, int(frac * 100))), label)
        except Exception:
            pass


async def show_error(text):
    """Al navegador no hi ha consola visible: mostra l'error a la pantalla perquè es pugui llegir."""
    print(text)
    try:
        scr = pygame.display.get_surface() or pygame.display.set_mode((W, H))
        f = pygame.font.Font(None, 20)
        lines = []
        for ln in text.splitlines():
            while len(ln) > 118:
                lines.append(ln[:118])
                ln = ln[118:]
            lines.append(ln)
        lines = lines[-26:]
        scr.fill((60, 10, 10))
        t = pygame.font.Font(None, 28).render("S'ha produït un error (envia'l a qui fa el joc):", True, (255, 220, 160))
        scr.blit(t, (14, 10))
        for i, ln in enumerate(lines):
            scr.blit(f.render(ln, True, (255, 255, 255)), (14, 44 + i * 18))
        pygame.display.flip()
        if WEB:
            try:
                _ls_window().beeLoading.ready()
            except Exception:
                pass
    except Exception:
        pass
    while True:
        try:
            pygame.event.pump()
        except Exception:
            pass
        await asyncio.sleep(0.2)


async def main_async():
    try:
        await _main_inner()
    except Exception:
        if not WEB:
            raise
        await show_error(traceback.format_exc())


def main():
    argv = sys.argv
    if "--simulate" in argv:
        run_simulation(argv)
        return
    if "--export" in argv:
        export_sprites()
        return
    if "--bake" in argv:
        bake_assets()
        return
    asyncio.run(main_async())


async def _main_inner():
    global IMG
    print("[BattleBees] inici")
    try:
        pygame.mixer.pre_init(SR, -16, 1, 512, allowedchanges=0)
    except TypeError:
        pygame.mixer.pre_init(SR, -16, 1, 512)
    pygame.init()
    init_display()
    make_fonts(False)
    loading_screen(0.02, "Carregant...")
    await asyncio.sleep(0)
    IMG = {}
    for frac in load_images_iter(lambda fr: loading_screen(fr, "Generant sprites..."), IMG):
        loading_screen(frac * 0.85, "Carregant sprites... %d%%" % int(frac * 100))
        await asyncio.sleep(0)
    print("[BattleBees] sprites carregats")
    loading_screen(0.9, "Carregant so...")
    await asyncio.sleep(0)
    audio_init(get_audio(lambda fr: loading_screen(fr, "Generant so i música...")))
    print("[BattleBees] so carregat")
    loading_screen(1.0, "Preparant el joc...")
    await asyncio.sleep(0)
    g = Game()
    # Warm equipped forms a few at a time before revealing the menu.
    for key in g.sv["deck"]:
        evolution_art.ensure(IMG,key,evolution.active(g.sv,key),g.sv.get("mut",{}).get(key))
        await asyncio.sleep(0)
    if g.sv["opts"]["bigfont"]:
        make_fonts(True)
    if g.sv["opts"]["fullscreen"] and not WEB:       # al navegador cal un clic per entrar a pantalla completa
        try:
            toggle_fullscreen()
        except Exception:
            pass
    apply_audio()
    acc = 0.0
    # The browser splash stays visible until an actual menu frame has rendered.
    g.draw()
    pygame.display.flip()
    await asyncio.sleep(0)
    if WEB:
        try:
            _ls_window().beeLoading.ready()
        except Exception:
            pass
    previous_frame = _time.perf_counter()
    hidden_epoch = 0
    background_debt = False
    try:
        while True:
            # Browser requestAnimationFrame already schedules the loop. Never
            # add a second blocking 60Hz delay on top of it.
            clock.tick(0 if WEB else 60)
            now = _time.perf_counter()
            elapsed = max(0., now - previous_frame)
            previous_frame = now
            dt = min(elapsed, .1)
            was_active = battle_active(g)
            hidden = False
            if WEB:
                try:
                    win = _ls_window()
                    hidden = bool(win.document.hidden)
                    epoch = int(win.beeBackground.epoch)
                    if hidden or epoch != hidden_epoch:
                        background_debt = True
                    hidden_epoch = epoch
                except Exception:
                    pass
            g.tick_ui(dt)
            # Apply elapsed time before new input after a background stall,
            # so speed/pausing cannot retroactively affect earlier combat.
            recovering = WEB and (hidden or background_debt or acc > .25 or elapsed > .5)
            advanced = 0.
            if recovering:
                acc, advanced = advance_battle(g, elapsed if was_active else 0., acc,
                                               catchup=True, auto_continue=background_debt)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_F11:
                        g.toggle_opt("fullscreen")
                    elif g.trans:
                        pass                     # com amb el ratolí: res durant les transicions
                    elif g.state in ant_battle.STATES:
                        ant_battle.key(g,ev.key,empire)
                    elif g.state in ("intro", "tutorial"):
                        g.story_key(ev.key)
                    elif g.state == "dialogue" and ev.key == pygame.K_ESCAPE:
                        g.dlg_skip_all()
                    elif g.state == "capsule_open" and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                        g.cap_tap()
                    elif g.state == "capsule_multi" and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                        g.cap_multi_click()
                    elif ev.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_PAUSE):
                        if g.state == "play":
                            g.toggle_pause()
                        elif ev.key == pygame.K_ESCAPE:
                            if g.state in ("bee_epilogue","battleants_prologue"):
                                bridge.advance(g,empire)
                            elif g.state=="bee_credits":bridge.finish_credits(g)
                            elif g.state in empire.STATES:
                                empire.back(g)
                            elif g.state in ("capsule_open", "capsule_multi"):
                                g.go("capsules")
                            elif g.state == "base" or g.state in ("stats", "options", "help"):
                                g.go("title")
                            elif g.state == "newbee":
                                g.go(g.newbee[1])
                            elif g.state not in ("title", "win", "lose", "language"):
                                g.go(hive_ui.PARENT.get(g.state,"base"))
                    elif g.state in ("bee_epilogue","battleants_prologue") and ev.key in (pygame.K_SPACE,pygame.K_RETURN,pygame.K_RIGHT):
                        bridge.advance(g,empire)
                    elif g.state == "dialogue" and ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_RIGHT):
                        g.dlg_advance()
                    elif g.state == "play" and not g.paused and not g.modal:
                        if ev.key in KEYS:
                            g.spawn_bee(KEYS.index(ev.key))
                        elif ev.key == pygame.K_w:
                            g.upgrade_wallet()
                        elif ev.key == pygame.K_q:
                            g.use_swarm()
                        elif ev.key == pygame.K_e:
                            g.use_heal()
                        elif ev.key == pygame.K_SPACE:
                            g.fire_cannon()
                        elif ev.key == pygame.K_TAB:
                            g.toggle_speed()
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if g.trans:
                        pass
                    elif g.state == "dialogue":
                        if not g.click(ev.pos):
                            g.dlg_advance()
                    elif g.state == "play" and not g.paused and not g.modal:
                        if g.btn_pause.collidepoint(ev.pos):
                            g.toggle_pause()
                        elif g.click_battle_speed(ev.pos):
                            continue
                        for i, r in enumerate(g.btn_units):
                            if r.collidepoint(ev.pos):
                                g.spawn_bee(i)
                        if g.wild and g.btn_wild.collidepoint(ev.pos):
                            g.spawn_bee(6)
                        if g.btn_wallet.collidepoint(ev.pos):
                            g.upgrade_wallet()
                        if g.btn_cannon.collidepoint(ev.pos):
                            g.fire_cannon()
                        if g.btn_abil[0].collidepoint(ev.pos):
                            g.use_swarm()
                        if g.btn_abil[1].collidepoint(ev.pos):
                            g.use_heal()
                    elif g.state == "capsule_open":
                        if not g.click(ev.pos):
                            g.cap_tap()
                    elif g.state == "capsule_multi":
                        if not g.click(ev.pos):
                            g.cap_multi_click()
                    elif g.state in ("intro", "tutorial"):
                        if not g.click(ev.pos):
                            if g.state == "intro":
                                g.intro_advance()
                            else:
                                g.tut_bg_click()
                    else:
                        g.click(ev.pos)
            if not recovering:
                acc, advanced = advance_battle(g, elapsed if was_active else 0., acc, catchup=WEB)
            if not battle_active(g):
                acc = 0.
            if not hidden and acc < STEP:
                background_debt = False
            if g.state == "play" and not g.paused and not g.modal and not g.trans:
                g.anim += advanced
            else:
                g.anim += dt
            if g.quit_req:
                return
            music_play(music_for_game(g))
            # No invisible drawing: reserve hidden callbacks for simulation.
            if not hidden:
                g.draw()
                if acc > 1. and battle_active(g):
                    txt("Recuperant temps de combat...", W//2, 92, FONT_S, C_GOLD, center=True)
                pygame.display.flip()
            await asyncio.sleep(0)               # cedeix el control al navegador (versió web)
    finally:
        g.save()
        pygame.quit()


if __name__ == "__main__" or WEB:
    main()
