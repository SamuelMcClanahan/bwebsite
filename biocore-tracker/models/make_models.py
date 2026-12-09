#!/usr/bin/env python3
"""Make 3D models of rugby balls as solids of revolution.

The outline of each ball comes from side photos of the maker's catalog
(Sporting Syndicate International). A photo has no scale. The length and
the diameter are parameters. See DIMENSIONS.md for the sources.

Use:
    python make_models.py                       # the 3 standard models + compare.png
    python make_models.py --name rugby_midi_wide --length 215 --diameter 134 --profile midi
    python make_models.py --check               # read the files back, print the checks
    python make_models.py --only rugby_size4 rugby_size3   # some standard models only
    (For seams, valve and tip bumps use make_detail.py.)

Parameters of one model: length (mm), diameter (mm), profile (name).

Needs: numpy, matplotlib. For STEP files: cadquery (pip install cadquery).
Without cadquery the script writes STL and PNG only and says so.

Profile definition (normalized):
    t   = position along the long axis, -1 (tip) to +1 (tip)
    rho = radius divided by the maximum radius, 0 to 1
    rho(t)^2 = 1 - sum_k a_k * t^(2k),  k = 1..K,  with sum_k a_k = 1
An ellipse has a = [1]. The curve is symmetric, has rho(1) = 0 and a round tip.
"""
import argparse
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
INCH = 25.4

# ---------------------------------------------------------------------------
# Profiles. Coefficients a_k are least-squares fits to the photo outlines
# (mean of the left and right half, |t| <= 0.985). "measured" is the photo
# outline itself (t, rho), kept here for the check.
# ---------------------------------------------------------------------------
_T = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.985]
PROFILES = {
    # Rugby Match Ball, size 5, photo DSC_0477.jpg. Photo length/width = 1.566.
    "size5": {
        "a": [1.02604, 0.14784, -0.49829, 0.51219],
        "photo_ratio": 1.5655,
        "measured": [0.9997, 0.9951, 0.9789, 0.9522, 0.9133, 0.8599, 0.7920, 0.7043, 0.6513,
                     0.5896, 0.5165, 0.4272, 0.3581, 0.3036, 0.2348, 0.1682],
    },
    # Midi Rugby Ball, photo DSC_0510.jpg. Photo length/width = 1.808.
    "midi": {
        "a": [1.34466, -0.38805, 0.43510, -0.59151],
        "photo_ratio": 1.8077,
        "measured": [1.0001, 0.9937, 0.9732, 0.9394, 0.8906, 0.8264, 0.7447, 0.6419, 0.5810,
                     0.5124, 0.4342, 0.3432, 0.2803, 0.2372, 0.1947, 0.1479],
    },
    # Mini Rugby Ball, photo DSC_0452.jpg. Photo length/width = 1.794.
    "mini": {
        "a": [1.28921, -0.15347, 0.07048, -0.33822],
        "photo_ratio": 1.7944,
        "measured": [1.0006, 0.9937, 0.9749, 0.9411, 0.8925, 0.8291, 0.7469, 0.6431, 0.5810,
                     0.5108, 0.4320, 0.3427, 0.2830, 0.2387, 0.1883, 0.1355],
    },
    # Reference shape: prolate spheroid.
    "ellipse": {"a": [], "photo_ratio": None, "measured": None},
}

# ---------------------------------------------------------------------------
# Standard models. Edit the numbers here or use the command line.
# mass_g is from the maker's product text. It is used for the picture only.
# ---------------------------------------------------------------------------
MODELS = {
    "rugby_size5": dict(length=290.0, diameter=185.0, profile="size5", mass_g=455,
                        label="Size 5 (match ball)"),
    "rugby_midi": dict(length=215.0, diameter=119.0, profile="midi", mass_g=200,
                       label="Midi (size 2)"),
    "rugby_mini": dict(length=160.0, diameter=89.0, profile="mini", mass_g=120,
                       label="Mini (size 1)"),
    # Sizes 4 and 3: no photo of the maker. The size-5 profile shape is scaled to
    # the published length and diameter (Gilbert / Sports Ball Shop / W Rugby).
    "rugby_size4": dict(length=275.0, diameter=175.0, profile="size5", mass_g=375,
                        label="Size 4 (size-5 profile, scaled)"),
    "rugby_size3": dict(length=255.0, diameter=171.0, profile="size5", mass_g=320,
                        label="Size 3 (size-5 profile, scaled)"),
}
# Source of mass_g when it is not the maker's text (picture label only).
MASS_SOURCE = {"rugby_size4": "other makers", "rugby_size3": "other makers"}
REFERENCE_CIRCLE_MM = 150.0   # 2026 game piece: 5.91 in foam ball

# Colours (fixed order, text always in the text ink).
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
SERIES = ["#257de0", "#f47230", "#00b894", "#8e5bd0", "#d64f8c"]


def coeffs(profile):
    """Full coefficient list. The last one makes the sum equal to 1."""
    a = list(PROFILES[profile]["a"])
    return a + [1.0 - sum(a)]


def rho(profile, t):
    """Normalized radius at the normalized position t (array, -1..1)."""
    t = np.asarray(t, dtype=float)
    r2 = np.ones_like(t)
    for k, ak in enumerate(coeffs(profile), start=1):
        r2 = r2 - ak * t ** (2 * k)
    return np.sqrt(np.clip(r2, 0.0, None))


def outline(length, diameter, profile, n=81):
    """Points (x, r) of the upper outline from tip to tip. Dense near the tips."""
    th = np.linspace(-math.pi / 2, math.pi / 2, n)
    t = np.sin(th)
    t[0], t[-1] = -1.0, 1.0
    r = rho(profile, t) * diameter / 2.0
    r[0] = r[-1] = 0.0
    return t * length / 2.0, r


def properties(length, diameter, profile, n=40001):
    """Analytic properties of the solid of revolution (mm, mm^2, mm^3)."""
    th = np.linspace(-math.pi / 2, math.pi / 2, n)
    x = np.sin(th) * length / 2.0
    r = rho(profile, np.sin(th)) * diameter / 2.0
    ds = np.hypot(np.diff(x), np.diff(r))
    rm = (r[1:] + r[:-1]) / 2.0
    seam = float(ds.sum())
    c = sum(2 * k * ak for k, ak in enumerate(coeffs(profile), start=1))
    return dict(
        length=length, diameter=diameter, ratio=length / diameter,
        girth_width=math.pi * diameter,          # around the middle
        girth_long=2.0 * seam,                   # end to end, around both tips
        seam=seam,                               # tip to tip along the surface
        area=float((2.0 * math.pi * rm * ds).sum()),
        volume=float(np.sum(math.pi * ((r[1:] ** 2 + r[:-1] ** 2) / 2.0) * np.diff(x))),
        tip_radius=c * diameter ** 2 / (4.0 * length),
        r_at_80=float(rho(profile, 0.8)) * diameter / 2.0,
        r_at_90=float(rho(profile, 0.9)) * diameter / 2.0,
    )


# ---------------------------------------------------------------------------
# Geometry output
# ---------------------------------------------------------------------------
def lathe_mesh(length, diameter, profile, n_ax=161, n_ang=144):
    """Triangle mesh of the solid (vertices, faces). Used for the STL files."""
    x, r = outline(length, diameter, profile, n_ax)
    ang = np.linspace(0, 2 * math.pi, n_ang, endpoint=False)
    verts = [(x[0], 0.0, 0.0)]
    for i in range(1, n_ax - 1):
        for a in ang:
            verts.append((x[i], r[i] * math.cos(a), r[i] * math.sin(a)))
    verts.append((x[-1], 0.0, 0.0))
    last = len(verts) - 1
    ring = lambda i, j: 1 + (i - 1) * n_ang + (j % n_ang)
    faces = []
    for j in range(n_ang):
        faces.append((0, ring(1, j + 1), ring(1, j)))
        faces.append((last, ring(n_ax - 2, j), ring(n_ax - 2, j + 1)))
    for i in range(1, n_ax - 2):
        for j in range(n_ang):
            a, b, c, d = ring(i, j), ring(i, j + 1), ring(i + 1, j + 1), ring(i + 1, j)
            faces.append((a, b, c))
            faces.append((a, c, d))
    return np.array(verts, dtype=float), np.array(faces, dtype=np.int64)


def write_stl(path, verts, faces):
    tri = verts[faces]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nrm, axis=1)
    nrm = nrm / np.where(ln == 0, 1, ln)[:, None]
    with open(path, "wb") as f:
        f.write(b"rugby ball model, units mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(faces)))
        rec = np.zeros(len(faces), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = nrm, tri
        f.write(rec.tobytes())


def read_stl(path):
    """Read a binary or ASCII STL. Returns the triangles (n, 3, 3)."""
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0] if len(data) >= 84 else -1
    if len(data) == 84 + 50 * n:
        rec = np.frombuffer(data, offset=84, count=n,
                            dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        return rec["v"].astype(float)
    pts = [list(map(float, ln.split()[1:4])) for ln in data.decode("ascii", "replace").splitlines()
           if ln.strip().startswith("vertex")]
    return np.array(pts, dtype=float).reshape(-1, 3, 3)


def mesh_stats(tri):
    lo, hi = tri.reshape(-1, 3).min(axis=0), tri.reshape(-1, 3).max(axis=0)
    vol = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
    return dict(bbox=[float(v) for v in (hi - lo)], volume=abs(vol), triangles=int(len(tri)))


def build_solid(length, diameter, profile, n=81):
    """cadquery solid: a spline of the outline, revolved about the X axis.

    The spline parameter is the angle theta, with x = (L/2) sin(theta). With this
    parameter the outline is smooth at the tips. The end tangents are exact:
    dr/dtheta = (D/2) sqrt(c/2) at the tip, c = sum(2 k a_k). The tangent at a
    tip is perpendicular to the axis, thus the tip is round and not a cone.
    """
    import cadquery as cq
    x, r = outline(length, diameter, profile, n)
    th = np.linspace(-math.pi / 2, math.pi / 2, n)
    c = sum(2 * k * ak for k, ak in enumerate(coeffs(profile), start=1))
    v = diameter / 2.0 * math.sqrt(c / 2.0)
    pts = list(zip(x.tolist(), r.tolist()))
    wp = (cq.Workplane("XY")
          .spline(pts, tangents=[(0, v), (0, -v)], parameters=th.tolist(), scale=False)
          .close())
    return wp.revolve(360, (0, 0, 0), (1, 0, 0))


def make_one(name, length, diameter, profile, mass_g=None, label=None, outdir=HERE):
    base = os.path.join(outdir, name)
    done = {}
    try:
        import cadquery as cq
        solid = build_solid(length, diameter, profile)
        cq.exporters.export(solid, base + ".step")
        done["step"] = base + ".step"
    except ImportError:
        print("NOTE: cadquery is not installed. No STEP file for %s. STL only." % name)
    # The STL mesh comes from the same outline: 160 x 144 segments, chord error < 0.05 mm.
    write_stl(base + ".stl", *lathe_mesh(length, diameter, profile))
    done["stl"] = base + ".stl"
    draw_model(base + ".png", name, length, diameter, profile, mass_g, label)
    done["png"] = base + ".png"
    return done


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------
def _dim(ax, p0, p1, text, off=(0, 0), ha="center", va="bottom", rot=0):
    ax.annotate("", xy=p0, xytext=p1, arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.9,
                                                      shrinkA=0, shrinkB=0))
    mx, my = (p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1]
    ax.text(mx, my, text, ha=ha, va=va, rotation=rot, color=INK, fontsize=10)


def _shaded(ax, length, diameter, profile, color):
    """Small shaded 3D view of the lathe mesh."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    v, f = lathe_mesh(length, diameter, profile, n_ax=61, n_ang=48)
    tri = v[f]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    light = np.array([0.35, -0.55, 0.75])
    light /= np.linalg.norm(light)
    sh = 0.45 + 0.55 * np.clip(nrm @ light, 0, 1)
    rgb = np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    cols = 1 - (1 - rgb[None, :]) * 0.55 * np.ones((len(sh), 1))
    cols = cols * sh[:, None]
    ax.add_collection3d(Poly3DCollection(tri, facecolors=cols, edgecolors=cols, linewidths=0.3))
    h = length / 2
    ax.set_xlim(-h, h); ax.set_ylim(-h, h); ax.set_zlim(-h, h)
    ax.set_box_aspect((1, 1, 1), zoom=1.55)
    ax.set_proj_type("ortho")
    ax.view_init(elev=22, azim=-58)
    ax.set_axis_off()


def draw_model(path, name, length, diameter, profile, mass_g=None, label=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = properties(length, diameter, profile)
    x, r = outline(length, diameter, profile, 241)
    color = SERIES[list(MODELS).index(name)] if name in MODELS else SERIES[0]
    fig = plt.figure(figsize=(12, 6.2), dpi=150, facecolor="white")
    ax = fig.add_axes([0.03, 0.05, 0.60, 0.80])
    ax.fill_between(x, r, -r, color=color, alpha=0.18, lw=0)
    ax.plot(np.r_[x, x[::-1]], np.r_[r, -r[::-1]], color=color, lw=2)
    ax.plot([-length / 2 - 0.06 * length, length / 2 + 0.06 * length], [0, 0],
            color=GRID, lw=0.8, ls=(0, (8, 3, 2, 3)))
    ax.plot([0, 0], [-diameter / 2 - 0.05 * length, diameter / 2 + 0.05 * length],
            color=GRID, lw=0.8, ls=(0, (8, 3, 2, 3)))
    yd = -diameter / 2 - 0.13 * length
    for xe in (-length / 2, length / 2):
        ax.plot([xe, xe], [0, yd - 0.02 * length], color=GRID, lw=0.8)
    _dim(ax, (-length / 2, yd), (length / 2, yd),
         "length %.0f mm (%.2f in)" % (length, length / INCH), off=(0, 0.012 * length))
    xd = length / 2 + 0.10 * length
    for ye in (-diameter / 2, diameter / 2):
        ax.plot([0, xd + 0.02 * length], [ye, ye], color=GRID, lw=0.8)
    _dim(ax, (xd, -diameter / 2), (xd, diameter / 2),
         "max. diameter %.0f mm (%.2f in)" % (diameter, diameter / INCH),
         off=(0.012 * length, 0), ha="left", va="center", rot=90)
    # radius at 80 % and 90 % of the half length
    for tv, rv in ((0.8, p["r_at_80"]), (0.9, p["r_at_90"])):
        xv = tv * length / 2
        ax.plot([-xv, -xv], [-rv, rv], color=INK2, lw=0.8)
        up = tv == 0.9                         # 90 % label above, 80 % label below
        ax.text(-xv, (rv + 0.02 * length) * (1 if up else -1), "%d %%" % round(tv * 100),
                ha="right", va="bottom" if up else "top", color=INK2, fontsize=8)
    ax.set_aspect("equal")
    ax.set_xlim(-length / 2 - 0.10 * length, length / 2 + 0.26 * length)
    ax.set_ylim(yd - 0.08 * length, diameter / 2 + 0.12 * length)
    ax.set_axis_off()
    ax3 = fig.add_axes([0.63, 0.47, 0.34, 0.45], projection="3d")
    _shaded(ax3, length, diameter, profile, color)
    fig.text(0.03, 0.93, "%s  -  %s" % (name, label or profile), color=INK, fontsize=15,
             fontweight="bold")
    fig.text(0.03, 0.885, "Solid of revolution. Outline from the maker's side photo (profile "
             "\"%s\"). Scale from published size tables, not from the photo." % profile,
             color=INK2, fontsize=9.5)
    lines = [
        "Length                 %6.1f mm   %5.2f in" % (length, length / INCH),
        "Max. diameter          %6.1f mm   %5.2f in" % (diameter, diameter / INCH),
        "Length / diameter      %6.3f" % p["ratio"],
        "Girth, width           %6.0f mm   %5.2f in" % (p["girth_width"], p["girth_width"] / INCH),
        "Girth, end to end      %6.0f mm   %5.2f in" % (p["girth_long"], p["girth_long"] / INCH),
        "Tip to tip on surface  %6.0f mm   %5.2f in" % (p["seam"], p["seam"] / INCH),
        "Diameter at 80 %%       %6.1f mm   %5.2f in" % (2 * p["r_at_80"], 2 * p["r_at_80"] / INCH),
        "Diameter at 90 %%       %6.1f mm   %5.2f in" % (2 * p["r_at_90"], 2 * p["r_at_90"] / INCH),
        "Tip radius (fit)       %6.1f mm   %5.2f in" % (p["tip_radius"], p["tip_radius"] / INCH),
        "Volume                 %6.2f L" % (p["volume"] / 1e6),
        "Surface                %6.0f cm2" % (p["area"] / 100),
    ]
    if mass_g:
        src = MASS_SOURCE.get(name, "maker text")
        lines.append(("Mass (%s)" % src).ljust(23) + "%6.0f g" % mass_g)
    fig.text(0.655, 0.43, "\n".join(lines), color=INK, fontsize=9.5, family="monospace",
             va="top", linespacing=1.45)
    fig.text(0.03, 0.02, "80 % and 90 %: positions at 80 % and 90 % of the half length, measured "
             "from the centre. All values are for the model, not for a measured ball.",
             color=INK2, fontsize=8.5)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def draw_compare(path, models=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = models or MODELS
    fig, ax = plt.subplots(figsize=(13, 5.6), dpi=150, facecolor="white")
    gap, x0 = 45.0, 0.0
    floor = 0.0
    for i, (name, m) in enumerate(models.items()):
        L, D = m["length"], m["diameter"]
        x, r = outline(L, D, m["profile"], 241)
        cx, cy = x0 + L / 2, floor + D / 2
        col = SERIES[i % len(SERIES)]
        ax.fill_between(cx + x, cy + r, cy - r, color=col, alpha=0.18, lw=0)
        ax.plot(cx + np.r_[x, x[::-1], x[:1]], cy + np.r_[r, -r[::-1], r[:1]], color=col, lw=2)
        ax.text(cx, floor - 16, m.get("label", name), ha="center", va="top", color=INK,
                fontsize=11, fontweight="bold")
        ax.text(cx, floor - 34, "%.0f x %.0f mm\n%.2f x %.2f in" % (L, D, L / INCH, D / INCH)
                + ("\n%d g" % m["mass_g"] if m.get("mass_g") else ""),
                ha="center", va="top", color=INK2, fontsize=10, linespacing=1.4)
        x0 += L + gap
    d = REFERENCE_CIRCLE_MM
    th = np.linspace(0, 2 * math.pi, 361)
    cx, cy = x0 + d / 2, floor + d / 2
    ax.plot(cx + d / 2 * np.cos(th), cy + d / 2 * np.sin(th), color=INK2, lw=1.6, ls=(0, (5, 3)))
    ax.text(cx, floor - 16, "2026 game piece", ha="center", va="top", color=INK, fontsize=11,
            fontweight="bold")
    ax.text(cx, floor - 34, "circle %.0f mm\n%.2f in\n(foam ball, for scale)" % (d, d / INCH),
            ha="center", va="top", color=INK2, fontsize=10, linespacing=1.4)
    x1 = x0 + d
    ax.plot([-20, x1 + 20], [floor, floor], color=GRID, lw=1.0)
    # scale bar
    ax.plot([0, 100], [-112, -112], color=INK, lw=2)
    ax.text(50, -117, "100 mm", ha="center", va="top", color=INK, fontsize=9)
    ax.set_aspect("equal")
    ax.set_xlim(-30, x1 + 30)
    ax.set_ylim(-135, max(m["diameter"] for m in models.values()) + 45)
    ax.set_axis_off()
    ax.set_title("Rugby ball models, side view, same scale (best-estimate dimensions)",
                 loc="left", color=INK, fontsize=14, fontweight="bold")
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check_one(name, length, diameter, profile, outdir=HERE):
    """Read the STEP and STL files back. Compare with the analytic values."""
    p = properties(length, diameter, profile)
    out = dict(name=name, expected=dict(bbox=[length, diameter, diameter], volume=p["volume"]))
    stl = os.path.join(outdir, name + ".stl")
    if os.path.exists(stl):
        out["stl"] = mesh_stats(read_stl(stl))
    step = os.path.join(outdir, name + ".step")
    if os.path.exists(step):
        try:
            import cadquery as cq
            s = cq.importers.importStep(step).val()
            bb = s.BoundingBox()
            out["step"] = dict(bbox=[bb.xlen, bb.ylen, bb.zlen], volume=s.Volume(),
                               valid=bool(s.isValid()), solids=len(s.Solids()),
                               faces=len(s.Faces()))
        except ImportError:
            out["step"] = "cadquery is not installed, STEP not read back"
    m = PROFILES[profile].get("measured")
    if m:
        dev = np.abs(rho(profile, np.array(_T)) - np.array(m)) * diameter / 2.0
        out["fit_vs_photo_table_max_pct_of_length"] = float(dev.max() / length * 100)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", help="base name of a custom model (no extension)")
    ap.add_argument("--length", type=float, help="length in mm")
    ap.add_argument("--diameter", type=float, help="maximum diameter in mm")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="size5")
    ap.add_argument("--mass", type=float, default=None, help="mass in g (text on the picture)")
    ap.add_argument("--outdir", default=HERE)
    ap.add_argument("--check", action="store_true", help="read the files back, print the checks")
    ap.add_argument("--only", nargs="+", choices=sorted(MODELS), help="make only these standard models")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    if a.name:
        if not (a.length and a.diameter):
            sys.exit("--name needs --length and --diameter")
        todo = {a.name: dict(length=a.length, diameter=a.diameter, profile=a.profile,
                             mass_g=a.mass, label="custom")}
    elif a.only:
        todo = {k: MODELS[k] for k in a.only}
    else:
        todo = MODELS
    for name, m in todo.items():
        if not a.check:
            make_one(name, m["length"], m["diameter"], m["profile"], m.get("mass_g"),
                     m.get("label"), a.outdir)
        res = check_one(name, m["length"], m["diameter"], m["profile"], a.outdir)
        res["properties"] = properties(m["length"], m["diameter"], m["profile"])
        print(json.dumps(res, indent=1))
    if not a.name and not a.only and not a.check:
        draw_compare(os.path.join(a.outdir, "compare.png"))


if __name__ == "__main__":
    main()
