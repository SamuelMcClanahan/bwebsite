#!/usr/bin/env python3
"""Detailed rugby ball models: 4 panels, seam grooves, valve recess, tip bumps.

Usage (one command for any ball):
    python make_detail.py                         # detail models of the 5 standard classes
    python make_detail.py --only rugby_size5      # one or more standard classes
    python make_detail.py --name my_ball --length 280 --diameter 190 --profile size5
    python make_detail.py --name my_ball --length 280 --diameter 190 --profile size5 --smooth
    python make_detail.py --check                 # read the *_detail.step files back
    python make_detail.py --name my_ball --length 215 --diameter 134 --profile midi \\
        --groove-width 2 --groove-depth 1 --valve-diameter 8 --bump-height 2.5

--smooth makes the plain solid of revolution (make_models.py: STEP, STL, PNG).
Without --smooth the output is <name>_detail.step, <name>_detail.stl, <name>_detail.png.
Profiles: size5, midi, mini, ellipse (see make_models.py and DIMENSIONS.md).

Geometry (units mm, long axis = X, centre at the origin):
  * Body: the profile of make_models.py, revolved. The overall length stays L.
    The body is L - 2h long and the tip bumps (height h) add the rest.
  * Seam grooves: 4 seams in the planes y = 0 and z = 0 (angles 0, 90, 180, 270 deg).
    Each groove is the part of a slab (width w) that is outside the body offset
    inward by the depth d. Flat bottom, square walls. w = 1.5, d = 0.7 (GUESS).
  * Valve recess: a cylinder (diameter 8 mm, depth 1.5 mm below the surface, GUESS)
    at the middle of the panel between the seams at 0 and 90 deg (direction 45 deg).
  * Tip bumps: a sphere of diameter b on each tip. It stands h out of the body tip
    (defaults h = 0.012 L, b = 0.07 D, GUESS). All 4 seams end under the bump.
All detail sizes are GUESSES. No maker drawing exists. See ENVELOPE.md.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_models as mm  # noqa: E402

INCH = 25.4

DETAIL_DEFAULTS = dict(groove_width=1.5, groove_depth=0.7, valve_diameter=8.0,
                       valve_depth=1.5, bump_height=None, bump_diameter=None)


def body_outline(length, diameter, profile, n=81):
    """Outline (x, r) of the body without the bumps."""
    return mm.outline(length, diameter, profile, n)


def offset_outline(length, diameter, profile, d, n=161):
    """Outline moved inward by d along the normal. Points (x, r), tip to tip."""
    th = np.linspace(-math.pi / 2, math.pi / 2, n)
    t = np.sin(th)
    x = t * length / 2.0
    r = mm.rho(profile, t) * diameter / 2.0
    r[0] = r[-1] = 0.0
    dx = np.gradient(x, th)
    dr = np.gradient(r, th)
    # At the tips the tangent is perpendicular to the axis (dx = 0 there).
    dx[0] = dx[-1] = 0.0
    dr[0], dr[-1] = 1.0, -1.0
    ln = np.hypot(dx, dr)
    nx, nr = -dr / ln, dx / ln            # normal to the left of the direction = outward
    # Make sure the normal points outward (positive r at the middle).
    if nr[n // 2] < 0:
        nx, nr = -nx, -nr
    xo, ro = x - d * nx, r - d * nr
    ro[0] = ro[-1] = 0.0
    return xo, ro


def _revolve(x, r):
    import cadquery as cq
    pts = list(zip(np.asarray(x).tolist(), np.asarray(r).tolist()))
    return (cq.Workplane("XY").spline(pts, includeCurrent=False).close()
            .revolve(360, (0, 0, 0), (1, 0, 0)))


def build_detail(length, diameter, profile, groove_width=1.5, groove_depth=0.7,
                 valve_diameter=8.0, valve_depth=1.5, bump_height=None, bump_diameter=None,
                 verbose=False):
    """Return (cadquery Workplane with one solid, dict of the used parameters)."""
    import cadquery as cq
    h = 0.012 * length if bump_height is None else bump_height
    b = 0.07 * diameter if bump_diameter is None else bump_diameter
    Lb = length - 2.0 * h                                  # body length
    body = mm.build_solid(Lb, diameter, profile)
    info = dict(length=length, diameter=diameter, profile=profile, body_length=Lb,
                groove_width=groove_width, groove_depth=groove_depth,
                valve_diameter=valve_diameter, valve_depth=valve_depth,
                bump_height=h, bump_diameter=b)
    # --- seam grooves -------------------------------------------------------
    if groove_width > 0 and groove_depth > 0:
        xo, ro = offset_outline(Lb, diameter, profile, groove_depth)
        inner = _revolve(xo, ro)
        big = 2.0 * length
        slab_y = cq.Workplane("XY").box(big, groove_width, big)     # plane y = 0
        slab_z = cq.Workplane("XY").box(big, big, groove_width)     # plane z = 0
        cutter = slab_y.union(slab_z).cut(inner)
        body = body.cut(cutter)
    # --- valve recess (direction 45 deg between the seams at +Y and +Z) ----
    if valve_diameter > 0 and valve_depth > 0:
        R = diameter / 2.0
        a = math.radians(45.0)
        direc = cq.Vector(0, math.cos(a), math.sin(a))
        start = direc * (R - valve_depth)
        plane = cq.Plane(origin=start, xDir=cq.Vector(1, 0, 0), normal=direc)
        valve = cq.Workplane(plane).circle(valve_diameter / 2.0).extrude(valve_depth + 10.0)
        body = body.cut(valve)
    # --- tip bumps (spheres) ---------------------------------------------------
    # A sphere of diameter b. Its outer point is at x = +-L/2, thus it stands h
    # out of the body tip. Needs b/2 > h (the centre is inside the body).
    if h > 0 and b > 0:
        if b / 2.0 <= h:
            raise ValueError("bump diameter must be larger than 2 x bump height")
        for sgn in (1, -1):
            c = cq.Vector(sgn * (length / 2.0 - b / 2.0), 0, 0)
            bump = cq.Workplane("XY").add(cq.Solid.makeSphere(b / 2.0, c, angleDegrees1=-90,
                                                              angleDegrees2=90))
            body = body.union(bump)
    return body, info


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------
def tess_faces(shape, tol, ang=0.1):
    """Triangles and vertex normals. Normals are smooth inside each CAD face and
    sharp between faces (groove walls stay crisp)."""
    tris, nrms = [], []
    for face in shape.Faces():
        v, f = face.tessellate(tol, ang)
        if not f:
            continue
        v = np.array([(p.x, p.y, p.z) for p in v])
        f = np.array(f, dtype=np.int64)
        t = v[f]
        fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        vn = np.zeros_like(v)
        for k in range(3):
            np.add.at(vn, f[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        tris.append(t)
        nrms.append(vn[f])
    return np.concatenate(tris), np.concatenate(nrms)


def render(tri, nrm, view, up, center, half, px=700, color="#257de0",
           light=(0.4, -0.5, 0.75)):
    """Orthographic z-buffer picture (RGBA array). view = direction to the viewer."""
    w = np.asarray(view, float); w /= np.linalg.norm(w)
    u = np.cross(up, w); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    P = tri - np.asarray(center, float)
    sx = (P @ u / half + 1) * px / 2
    sy = (1 - P @ v / half) * px / 2
    sz = P @ w
    lv = np.asarray(light, float); lv /= np.linalg.norm(lv)
    # light is fixed to the camera: (right, up, toward viewer)
    lw = lv[0] * u + lv[1] * v + lv[2] * w
    zbuf = np.full((px, px), -np.inf)
    nbuf = np.zeros((px, px, 3))
    keep = (sx.max(1) >= 0) & (sx.min(1) < px) & (sy.max(1) >= 0) & (sy.min(1) < px)
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) @ w
    keep &= fn > 0                                     # back faces off
    for k in np.nonzero(keep)[0]:
        x, y, z = sx[k], sy[k], sz[k]
        x0, x1 = max(int(x.min()), 0), min(int(x.max()) + 1, px - 1)
        y0, y1 = max(int(y.min()), 0), min(int(y.max()) + 1, px - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12:
            continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        c = 1 - a - b
        m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        if not m.any():
            continue
        zz = a * z[0] + b * z[1] + c * z[2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        m &= zz > sub
        if not m.any():
            continue
        sub[m] = zz[m]
        nn = (a[..., None] * nrm[k, 0] + b[..., None] * nrm[k, 1] + c[..., None] * nrm[k, 2])
        nbuf[y0:y1 + 1, x0:x1 + 1][m] = nn[m]
    hit = np.isfinite(zbuf)
    n = nbuf / np.maximum(np.linalg.norm(nbuf, axis=2), 1e-12)[..., None]
    diff = np.clip(n @ lw, 0, 1)
    spec = np.clip(n @ ((lw + w) / np.linalg.norm(lw + w)), 0, 1) ** 40
    rgb = np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    base = 1 - (1 - rgb) * 0.65
    img = np.ones((px, px, 4))
    shade = (0.30 + 0.70 * diff)[..., None] * base + 0.25 * spec[..., None]
    img[..., :3][hit] = np.clip(shade[hit], 0, 1)
    img[..., 3] = np.where(hit, 1.0, 0.0)
    return img


def draw_detail(path, name, shape, info, label=None, color="#257de0"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    L, D = info["length"], info["diameter"]
    tri, nrm = tess_faces(shape, 0.0015 * D, 0.08)
    fig = plt.figure(figsize=(13, 6.4), dpi=150, facecolor="white")
    # Main view
    view = (math.cos(math.radians(30)) * math.cos(math.radians(-60)),
            math.cos(math.radians(30)) * math.sin(math.radians(-60)), math.sin(math.radians(30)))
    ax = fig.add_axes([0.0, 0.02, 0.56, 0.86])
    ax.imshow(render(tri, nrm, view, (0, 0, 1), (0, 0, 0), 0.56 * L, 900, color,
                     light=(-0.35, 0.55, 0.75)))
    ax.set_axis_off()
    # Close-up of one tip
    ax2 = fig.add_axes([0.55, 0.40, 0.22, 0.45])
    win = max(0.12 * D, 2.2 * info["bump_diameter"])
    ax2.imshow(render(tri, nrm, (1, -0.45, 0.45), (0, 0, 1), (L / 2 - 0.3 * win, 0, 0), win,
                      600, color))
    ax2.set_axis_off()
    fig.text(0.56, 0.86, "Tip: bump and 4 seam grooves", color=mm.INK2, fontsize=9)
    # Close-up of the valve
    ax3 = fig.add_axes([0.77, 0.40, 0.22, 0.45])
    R = D / 2
    c = np.array([0, R * math.cos(math.pi / 4), R * math.sin(math.pi / 4)])
    w2 = 2.0 * info["valve_diameter"]
    ax3.imshow(render(tri, nrm, c + np.array([0.35 * R, -0.25 * R, 0.0]), (1, 0, 0), c, w2,
                      600, color, light=(-0.3, 0.6, 0.75)))
    ax3.set_axis_off()
    fig.text(0.78, 0.86, "Valve recess (one panel)", color=mm.INK2, fontsize=9)
    fig.text(0.02, 0.94, "%s  -  %s, detailed model" % (name, label or info["profile"]),
             color=mm.INK, fontsize=15, fontweight="bold")
    fig.text(0.02, 0.905, "4 panels, seam grooves, valve recess, tip bumps. Detail sizes are "
             "GUESSES (no maker drawing). Shape: profile \"%s\"." % info["profile"],
             color=mm.INK2, fontsize=9.5)
    lines = [
        "Length (with bumps)    %6.1f mm  %5.2f in" % (L, L / INCH),
        "Max. diameter          %6.1f mm  %5.2f in" % (D, D / INCH),
        "Body length            %6.1f mm" % info["body_length"],
        "Seam groove w x d      %4.1f x %.1f mm (GUESS)" % (info["groove_width"], info["groove_depth"]),
        "Valve recess           d %.1f, %.1f deep (GUESS)" % (info["valve_diameter"], info["valve_depth"]),
        "Tip bump h x d         %4.1f x %.1f mm (GUESS)" % (info["bump_height"], info["bump_diameter"]),
    ]
    if "volume" in info:
        lines.append("Volume (STEP)          %6.3f L" % (info["volume"] / 1e6))
    fig.text(0.57, 0.33, "\n".join(lines), color=mm.INK, fontsize=9.5, family="monospace",
             va="top", linespacing=1.5)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
def check_step(path):
    import cadquery as cq
    s = cq.importers.importStep(path).val()
    bb = s.BoundingBox()
    return dict(bbox=[round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3)],
                volume_mm3=round(s.Volume(), 1), valid=bool(s.isValid()),
                solids=len(s.Solids()), faces=len(s.Faces()), shells=len(s.Shells()))


def make_detail(name, length, diameter, profile, label=None, outdir=HERE, stl=True, **kw):
    import cadquery as cq
    params = dict(DETAIL_DEFAULTS)
    params.update({k: v for k, v in kw.items() if v is not None})
    wp, info = build_detail(length, diameter, profile, **params)
    shape = wp.val()
    info["valid_before_export"] = bool(shape.isValid())
    info["solids"] = len(wp.solids().vals())
    base = os.path.join(outdir, name + "_detail")
    cq.exporters.export(wp, base + ".step")
    if stl:
        cq.exporters.export(wp, base + ".stl", tolerance=0.05, angularTolerance=0.1)
    info["volume"] = shape.Volume()
    color = mm.SERIES[list(mm.MODELS).index(name) % len(mm.SERIES)] if name in mm.MODELS \
        else mm.SERIES[0]
    draw_detail(base + ".png", name, shape, info, label, color)
    info["readback"] = check_step(base + ".step")
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    ap.add_argument("--name")
    ap.add_argument("--length", type=float)
    ap.add_argument("--diameter", type=float)
    ap.add_argument("--profile", choices=sorted(mm.PROFILES), default="size5")
    ap.add_argument("--only", nargs="+", choices=sorted(mm.MODELS))
    ap.add_argument("--smooth", action="store_true", help="plain solid of revolution, no detail")
    ap.add_argument("--no-stl", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--outdir", default=HERE)
    for k in DETAIL_DEFAULTS:
        ap.add_argument("--" + k.replace("_", "-"), type=float, default=None)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    if a.name:
        if not (a.length and a.diameter):
            sys.exit("--name needs --length and --diameter")
        todo = {a.name: dict(length=a.length, diameter=a.diameter, profile=a.profile,
                             label="custom")}
    else:
        todo = {k: mm.MODELS[k] for k in (a.only or mm.MODELS)}
    for name, m in todo.items():
        if a.check:
            res = check_step(os.path.join(a.outdir, name + "_detail.step"))
        elif a.smooth:
            res = mm.make_one(name, m["length"], m["diameter"], m["profile"], m.get("mass_g"),
                              m.get("label"), a.outdir)
            res["check"] = mm.check_one(name, m["length"], m["diameter"], m["profile"], a.outdir)
        else:
            kw = {k: getattr(a, k) for k in DETAIL_DEFAULTS}
            res = make_detail(name, m["length"], m["diameter"], m["profile"], m.get("label"),
                              a.outdir, stl=not a.no_stl, **kw)
        print(json.dumps({name: res}, indent=1, default=str))


if __name__ == "__main__":
    main()
