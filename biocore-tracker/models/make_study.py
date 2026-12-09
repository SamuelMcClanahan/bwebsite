#!/usr/bin/env python3
"""Robot-design study for the rugby ball classes.

Usage:
    python make_study.py            # prints the envelope numbers (Markdown) and writes
                                    # robot_fit.png, drawing_size5.png, drawing_midi.png
    python make_study.py --frame 26 # other frame size in inches (square)

The numbers go into ENVELOPE.md (copied by hand). Geometry: make_models.py profiles.
Detail sizes (seams, valve, tip bump): make_detail.py defaults (GUESS).
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_models as mm  # noqa: E402
import make_detail as md  # noqa: E402

INCH = 25.4

# Best estimate and range of each class. Sources: DIMENSIONS.md.
CLASSES = {
    "rugby_size5": dict(label="Size 5", L=290, Lr=(280, 300), D=185, Dr=(182, 197.4),
                        mass=(440, 455), mass_src="maker text"),
    "rugby_size4": dict(label="Size 4", L=275, Lr=(270, 280), D=175, Dr=(173.5, 176.7),
                        mass=(360, 390), mass_src="other makers"),
    "rugby_size3": dict(label="Size 3", L=255, Lr=(250, 260), D=171, Dr=(170.3, 171.9),
                        mass=(300, 340), mass_src="other makers"),
    "rugby_midi": dict(label="Midi (size 2)", L=215, Lr=(205, 250), D=119, Dr=(119, 140),
                       mass=(190, 210), mass_src="maker text"),
    "rugby_mini": dict(label="Mini (size 1)", L=160, Lr=(150, 170), D=89, Dr=(75, 100),
                       mass=(115, 125), mass_src="maker text"),
}
ORDER = list(CLASSES)


def prof(name):
    return mm.MODELS[name]["profile"]


def radius_fn(name, L, D):
    p = prof(name)
    return lambda x: mm.rho(p, np.clip(np.asarray(x) / (L / 2), -1, 1)) * D / 2 * \
        (np.abs(np.asarray(x)) <= L / 2)


def outline_pts(name, L, D, n=721):
    x, r = mm.outline(L, D, prof(name), n)
    return np.r_[x, x[::-1]], np.r_[r, -r[::-1]]


def square_across(name, L, D):
    """Smallest square that holds the side outline (ball axis in the square plane)."""
    X, Y = outline_pts(name, L, D)
    best = (1e9, 0)
    for a in np.radians(np.linspace(0, 90, 901)):
        c, s = math.cos(a), math.sin(a)
        u, v = X * c - Y * s, X * s + Y * c
        side = max(u.max() - u.min(), v.max() - v.min())
        if side < best[0]:
            best = (side, math.degrees(a))
    return best


def circle_across(name, L, D):
    X, Y = outline_pts(name, L, D)
    return 2 * float(np.hypot(X, Y).max())


def nest_pitch(name, L, D):
    """Row pitch when the next row is shifted by L/2 (balls lie, axes parallel)."""
    r = radius_fn(name, L, D)
    x = np.linspace(0, L / 2, 4001)
    return float((r(x) + r(x - L / 2)).max())


def counts(name, L, D, W):
    """Number of balls in one layer in a W x W square."""
    out = {}
    nL, nD = int(W // L), int(W // D)
    out["lying_grid"] = nL * nD
    best = (0, 0)
    for i in range(nL + 1):                       # i columns along X, the rest along Y
        n = i * nD + int((W - i * L) // D) * nL
        best = max(best, (n, i))
    out["lying_mix"], out["mix_cols"] = best
    dy = nest_pitch(name, L, D)
    rows = 1 + int((W - D) // dy)
    n0, n1 = nL, int((W - L / 2) // L)
    out["lying_nested"] = sum(n0 if k % 2 == 0 else n1 for k in range(rows))
    out["nest_rows"], out["nest_dy"] = rows, dy
    out["standing_grid"] = nD * nD
    hrows = 1 + int((W - D) // (D * math.sqrt(3) / 2))
    out["standing_hex"] = sum(nD if k % 2 == 0 else int((W - D / 2) // D) for k in range(hrows))
    return out


def envelope(W):
    rows = []
    for name in ORDER:
        c = CLASSES[name]
        L, D = c["L"], c["D"]
        p = mm.properties(L, D, prof(name))
        sq, ang = square_across(name, L, D)
        sqx, _ = square_across(name, c["Lr"][1], c["Dr"][1])
        rows.append(dict(name=name, c=c, p=p, sq=sq, ang=ang, sq_max=sqx,
                         circ=circle_across(name, L, D),
                         circ_max=circle_across(name, c["Lr"][1], c["Dr"][1]),
                         cnt=counts(name, L, D, W),
                         cnt_max=counts(name, c["Lr"][1], c["Dr"][1], W),
                         nest=nest_pitch(name, L, D),
                         nest_max=nest_pitch(name, c["Lr"][1], c["Dr"][1])))
    return rows


def print_tables(rows, W):
    f = lambda v: "%.0f" % v
    fi = lambda v: "%.2f" % (v / INCH)
    for r in rows:
        c, p, k, km = r["c"], r["p"], r["cnt"], r["cnt_max"]
        L, D = c["L"], c["D"]
        print("\n### %s\n" % c["label"])
        print("| Quantity | Best estimate | Range or design value | Level |")
        print("|---|---|---|---|")
        print("| Length $L$ | %s mm (%s in) | %s to %s mm | |" % (f(L), fi(L), f(c["Lr"][0]), f(c["Lr"][1])))
        print("| Diameter $D$ | %s mm (%s in) | %.1f to %.1f mm | |" % (f(D), fi(D), *c["Dr"]))
        print("| Mass | %d to %d g (%s) | | |" % (*c["mass"], c["mass_src"]))
        print("| Volume $V$ | %.2f L | | |" % (p["volume"] / 1e6))
        print("| Girth, middle | %s mm (%s in) | %.0f to %.0f mm | |" % (f(p["girth_width"]), fi(p["girth_width"]), math.pi * c["Dr"][0], math.pi * c["Dr"][1]))
        print("| Girth, end to end | %s mm (%s in) | | |" % (f(p["girth_long"]), fi(p["girth_long"])))
        print("| Tube along the axis (square side or round ID) | %s mm (%s in) | %.0f mm | |" % (f(D), fi(D), c["Dr"][1]))
        print("| Round tube across | %s mm (%s in) | %.0f mm | |" % (f(r["circ"]), fi(r["circ"]), r["circ_max"]))
        print("| Square tube across, axis parallel to a side | %s mm (%s in) | %.0f mm | |" % (f(L), fi(L), c["Lr"][1]))
        print("| Square tube across, axis on the diagonal | %s mm (%s in) at %.0f deg | %.0f mm | |" % (f(r["sq"]), fi(r["sq"]), r["ang"], r["sq_max"]))
        g = lambda cc, d: (1 - cc) * d
        lo, hi = g(0.25, c["Dr"][1]), g(0.10, c["Dr"][0])
        win = ("window %.0f to %.0f mm" % (lo, hi)) if lo <= hi else \
            ("no common gap (%.0f > %.0f mm)" % (lo, hi))
        print("| Roller gap $g$ (10 to 25 %% compression) | %.0f to %.0f mm (%.2f to %.2f in) | %s | |" % (
            g(0.25, D), g(0.10, D), g(0.25, D) / INCH, g(0.10, D) / INCH, win))
        print("| Balls in %.0f in square, lying, grid | %d | %d (max size) | |" % (W / INCH, k["lying_grid"], km["lying_grid"]))
        print("| Lying, 2 orientations mixed | %d | %d | |" % (k["lying_mix"], km["lying_mix"]))
        print("| Lying, nested rows (shift $L/2$) | %d (%d rows, pitch %.0f mm) | %d | |" % (k["lying_nested"], k["nest_rows"], k["nest_dy"], km["lying_nested"]))
        print("| Standing on a tip, square grid / hex | %d / %d | %d / %d | |" % (k["standing_grid"], k["standing_hex"], km["standing_grid"], km["standing_hex"]))
        print("| Stack pitch, lying, axes parallel | %s mm (%s in) | %.0f mm | |" % (f(D), fi(D), c["Dr"][1]))
        print("| Stack pitch, end to end | %s mm (%s in) | %.0f mm | |" % (f(L), fi(L), c["Lr"][1]))
        print("| Stack pitch, nested zig-zag (magazine width $1.5L$) | %.0f mm (%.2f in) | %.0f mm | |" % (r["nest"], r["nest"] / INCH, r["nest_max"]))


# ---------------------------------------------------------------------------
def draw_robot_fit(path, rows, W):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, Polygon
    fig, axs = plt.subplots(2, 5, figsize=(21, 10.6), dpi=130, facecolor="white",
                            gridspec_kw=dict(hspace=0.28))
    for j, r in enumerate(rows):
        name, c, k = r["name"], r["c"], r["cnt"]
        L, D = c["L"], c["D"]
        col = mm.SERIES[j % len(mm.SERIES)]
        X, Y = outline_pts(name, L, D, 181)
        # Top row: lying, best of the 3 layouts
        ax = axs[0, j]
        opts = {"grid": k["lying_grid"], "mix": k["lying_mix"], "nested": k["lying_nested"]}
        kind = max(opts, key=lambda q: (opts[q], q == "grid"))
        cen = []
        if kind == "nested":
            dy = k["nest_dy"]
            for row in range(k["nest_rows"]):
                y = D / 2 + row * dy
                x0 = L / 2 if row % 2 == 0 else L
                while x0 + L / 2 <= W + 1e-9:
                    cen.append((x0, y, 0)); x0 += L
        else:
            ncol = k["mix_cols"] if kind == "mix" else int(W // L)
            nD = int(W // D)
            for i in range(ncol):
                for q in range(nD):
                    cen.append((i * L + L / 2, q * D + D / 2, 0))
            if kind == "mix":
                x_left = ncol * L
                for i in range(int((W - x_left) // D)):
                    for q in range(int(W // L)):
                        cen.append((x_left + i * D + D / 2, q * L + L / 2, 90))
        for (cx, cy, rot) in cen:
            if rot:
                pts = np.c_[cx + Y, cy + X]
            else:
                pts = np.c_[cx + X, cy + Y]
            ax.add_patch(Polygon(pts, closed=True, fc=col, alpha=0.30, ec=col, lw=1.0))
        ax.add_patch(Rectangle((0, 0), W, W, fill=False, ec=mm.INK, lw=2))
        ax.set_title("%s  %d x %d mm\nlying: %d balls (%s)" % (c["label"], L, D, len(cen), kind),
                     color=mm.INK, fontsize=11, loc="left")
        # Bottom row: standing on a tip, best of square grid and hex packing
        ax2 = axs[1, j]
        nD = int(W // D)
        hexa = k["standing_hex"] > k["standing_grid"]
        pitch = D * math.sqrt(3) / 2 if hexa else D
        nrow = 1 + int((W - D) // pitch)
        n = 0
        for q in range(nrow):
            y = D / 2 + q * pitch
            x0 = D if (hexa and q % 2) else D / 2
            while x0 + D / 2 <= W + 1e-9:
                ax2.add_patch(Circle((x0, y), D / 2, fc=col, alpha=0.30, ec=col, lw=1.0))
                n += 1; x0 += D
        ax2.set_title("standing on a tip: %d balls (%s)" % (n, "hex" if hexa else "grid"),
                      color=mm.INK, fontsize=11, loc="left")
        ax2.add_patch(Rectangle((0, 0), W, W, fill=False, ec=mm.INK, lw=2))
        for a in (ax, ax2):
            a.set_xlim(-25, W + 25); a.set_ylim(-25, W + 25)
            a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
    fig.suptitle("Top view: one layer of balls in a %.0f in x %.0f in (%.0f mm) square. "
                 "Best-estimate sizes, rigid balls, no clearance, no frame tube." %
                 (W / INCH, W / INCH, W), x=0.01, ha="left", color=mm.INK, fontsize=14,
                 fontweight="bold")
    fig.text(0.01, 0.01, "The square is the full frame perimeter. The usable inside is smaller "
             "(frame tube, bumpers, mechanisms). Counts for the largest ball of each range "
             "are in ENVELOPE.md.", color=mm.INK2, fontsize=10)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.04, wspace=0.08, hspace=0.25)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def _dim(ax, p0, p1, text, off, ha="center", va="center", rot=0, fs=9.5):
    ax.annotate("", xy=p0, xytext=p1, arrowprops=dict(arrowstyle="<->", color=mm.INK, lw=0.8,
                                                      shrinkA=0, shrinkB=0))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], text, ha=ha, va=va,
            rotation=rot, color=mm.INK, fontsize=fs)


def mmin(v):
    return "%.1f mm (%.2f in)" % (v, v / INCH)


def draw_drawing(path, name):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Arc
    c = CLASSES[name]
    L, D = c["L"], c["D"]
    p = prof(name)
    dd = dict(md.DETAIL_DEFAULTS)
    h, b = 0.012 * L, 0.07 * D
    Lb = L - 2 * h
    pr = mm.properties(L, D, p)
    x, r = mm.outline(Lb, D, p, 401)
    fig = plt.figure(figsize=(16.5, 8.6), dpi=140, facecolor="white")
    ax = fig.add_axes([0.02, 0.10, 0.62, 0.78])
    lw = 1.6
    ax.plot(x, r, color=mm.INK, lw=lw); ax.plot(x, -r, color=mm.INK, lw=lw)
    th = np.linspace(0, 2 * math.pi, 200)
    for s in (1, -1):
        cx = s * (L / 2 - b / 2)
        ax.plot(cx + b / 2 * np.cos(th), b / 2 * np.sin(th), color=mm.INK, lw=1.0)
    # seam seen from the front (plane y = 0 seam is at the viewer: line on the axis)
    ax.plot(x, 0 * x + dd["groove_width"] / 2, color=mm.INK2, lw=0.6)
    ax.plot(x, 0 * x - dd["groove_width"] / 2, color=mm.INK2, lw=0.6)
    # valve at 45 deg: seen as an ellipse at y = R cos45
    R = D / 2
    vy = R * math.cos(math.pi / 4)
    ax.plot(dd["valve_diameter"] / 2 * np.cos(th), vy + dd["valve_diameter"] / 2 * math.sin(math.pi / 4) * np.sin(th),
            color=mm.INK, lw=0.8)
    ax.text(dd["valve_diameter"], vy + 4, "valve recess d %.0f (GUESS)" % dd["valve_diameter"],
            fontsize=8.5, color=mm.INK2, ha="left", va="bottom")
    # centre lines
    ext = 0.08 * L
    ax.plot([-L / 2 - ext, L / 2 + ext], [0, 0], color=mm.INK2, lw=0.6, ls=(0, (10, 3, 2, 3)))
    ax.plot([0, 0], [-R - ext, R + ext], color=mm.INK2, lw=0.6, ls=(0, (10, 3, 2, 3)))
    # overall length
    yd = -R - 0.17 * L
    for xe in (-L / 2, L / 2):
        ax.plot([xe, xe], [-3, yd - 4], color=mm.INK2, lw=0.6)
    _dim(ax, (-L / 2, yd), (L / 2, yd), "L = " + mmin(L), (0, -0.035 * L), va="top", fs=11)
    # body length
    yb = -R - 0.09 * L
    for xe in (-Lb / 2, Lb / 2):
        ax.plot([xe, xe], [-2, yb - 4], color=mm.INK2, lw=0.6)
    _dim(ax, (-Lb / 2, yb), (Lb / 2, yb), "body " + mmin(Lb), (0, -0.03 * L), va="top", fs=9)
    # diameter
    xd = L / 2 + 0.12 * L
    for ye in (-R, R):
        ax.plot([0, xd + 4], [ye, ye], color=mm.INK2, lw=0.6)
    _dim(ax, (xd, -R), (xd, R), "D = " + mmin(D), (0.03 * L, 0), ha="left", rot=90, fs=11)
    # diameters at 80 % and 90 % of the half length
    for tv, key in ((0.8, "r_at_80"), (0.9, "r_at_90")):
        xv = -tv * Lb / 2
        rv = float(mm.rho(p, tv)) * R
        _dim(ax, (xv, -rv), (xv, rv), "", (0, 0))
        txt = "%.1f mm (%.2f in)\nat %d %% of L/2" % (2 * rv, 2 * rv / INCH, tv * 100)
        if tv == 0.8:
            ax.text(xv, rv + 0.025 * L, txt, ha="center", va="bottom", fontsize=8.5, color=mm.INK)
        else:
            ax.text(xv, -rv - 0.025 * L, txt, ha="center", va="top", fontsize=8.5, color=mm.INK)
    # tip radius
    c2 = sum(2 * k * a for k, a in enumerate(mm.coeffs(p), start=1))
    rt = c2 * D ** 2 / (4 * Lb)
    ax.text(-L / 2 - 0.14 * L, R + 0.02 * L, "tip radius (body) R %.0f\n(%.2f in)\n\ntip bump d %.0f,\nheight %.1f (GUESS)" %
            (rt, rt / INCH, b, h), fontsize=8.5, color=mm.INK, ha="left", va="bottom")
    ax.annotate("", xy=(-L / 2 + 0.01 * L, 0.03 * L), xytext=(-L / 2 - 0.08 * L, R + 0.015 * L),
                arrowprops=dict(arrowstyle="->", color=mm.INK2, lw=0.6))
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_xlim(-L / 2 - 0.16 * L, L / 2 + 0.26 * L)
    ax.set_ylim(yd - 0.09 * L, R + 0.12 * L)
    ax.set_title("SIDE VIEW", loc="left", color=mm.INK, fontsize=11, fontweight="bold")
    # End view
    ax2 = fig.add_axes([0.64, 0.36, 0.34, 0.54])
    ax2.add_patch(Circle((0, 0), R, fill=False, ec=mm.INK, lw=lw))
    gw = dd["groove_width"]
    for a in (0, 90, 180, 270):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for off in (-gw / 2, gw / 2):
            ax2.plot([b / 2 * ca - off * sa, R * ca - off * sa], [b / 2 * sa + off * ca, R * sa + off * ca],
                     color=mm.INK2, lw=0.6)
    ax2.add_patch(Circle((0, 0), b / 2, fill=False, ec=mm.INK, lw=1.0))
    va = math.radians(45)
    ax2.plot([(R - 1.5) * math.cos(va) - 4 * math.sin(va), R * math.cos(va) - 4 * math.sin(va)],
             [(R - 1.5) * math.sin(va) + 4 * math.cos(va), R * math.sin(va) + 4 * math.cos(va)], color=mm.INK, lw=0.8)
    ax2.text(R * 0.72, R * 0.80, "valve", fontsize=8.5, color=mm.INK2, ha="left")
    ax2.plot([-R - 12, R + 12], [0, 0], color=mm.INK2, lw=0.5, ls=(0, (10, 3, 2, 3)))
    ax2.plot([0, 0], [-R - 12, R + 12], color=mm.INK2, lw=0.5, ls=(0, (10, 3, 2, 3)))
    ang = math.radians(200)
    _dim(ax2, (R * math.cos(ang), R * math.sin(ang)), (-R * math.cos(ang), -R * math.sin(ang)),
         "", (0, 0))
    ax2.text(-0.95 * R, -1.18 * R, "D = " + mmin(D) + "\ngirth $\\pi D$ = " + mmin(pr["girth_width"]),
             fontsize=10, color=mm.INK, ha="left", va="top")
    ax2.text(0.12 * R, -0.75 * R, "4 seams\n%.1f wide,\n%.1f deep\n(GUESS)" % (gw, dd["groove_depth"]),
             fontsize=8.5, color=mm.INK2, ha="left")
    ax2.set_aspect("equal"); ax2.set_axis_off()
    ax2.set_xlim(-R - 25, R + 25); ax2.set_ylim(-1.55 * R, R + 15)
    ax2.set_title("END VIEW", loc="left", color=mm.INK, fontsize=11, fontweight="bold")
    # title block
    tb = ["%s rugby ball  (model %s_detail.step)" % (c["label"], name),
          "Units mm (in). Profile \"%s\"." % p,
          "End-to-end girth %s." % mmin(pr["girth_long"]),
          "L/D = %.3f.  Volume %.2f L.\nMass %d to %d g (%s)." % (L / D, pr["volume"] / 1e6, *c["mass"], c["mass_src"]),
          "Range: L %d to %d mm, D %.0f to %.0f mm.\nBest estimate, not a measured ball."
          % (*c["Lr"], *c["Dr"]),
          "Inflatable: shape changes under load.\nSeams, valve, tip bump: GUESS."]
    fig.text(0.645, 0.27, "\n".join(tb), fontsize=9, color=mm.INK, va="top", family="monospace",
             linespacing=1.55, bbox=dict(boxstyle="square,pad=0.6", fc="white", ec=mm.INK, lw=1))
    fig.text(0.02, 0.95, "Drawing: %s rugby ball (candidate game piece, not confirmed)" % c["label"],
             fontsize=15, fontweight="bold", color=mm.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--frame", type=float, default=28.0, help="square frame size in inches")
    ap.add_argument("--outdir", default=HERE)
    a = ap.parse_args()
    W = a.frame * INCH
    rows = envelope(W)
    print_tables(rows, W)
    draw_robot_fit(os.path.join(a.outdir, "robot_fit.png"), rows, W)
    draw_drawing(os.path.join(a.outdir, "drawing_size5.png"), "rugby_size5")
    draw_drawing(os.path.join(a.outdir, "drawing_midi.png"), "rugby_midi")


if __name__ == "__main__":
    main()
