# Design envelope for the rugby ball classes

Date: 2026-12-09.

**Read this first.** The true game piece is not known. These values are for the catalog balls of one maker (Sporting Syndicate International), with the dimensions of `DIMENSIONS.md`. No ball was measured. The ball is inflatable. A real ball changes shape under load and is not equal to the rigid model.

Levels: CONFIRMED = read in a source. LIKELY = good evidence, no proof. GUESS = estimate.

All numbers come from `make_study.py` (run `python make_study.py`). The shape is the profile of `make_models.py`.

## 1. Formulas

$L$ is the length. $D$ is the maximum diameter. $r(x)$ is the radius of the outline at the position $x$ along the axis, $-L/2 \le x \le L/2$.

- Volume: $V = \pi \int_{-L/2}^{L/2} r(x)^2 \, dx$
- Girth around the middle: $G_w = \pi D$
- End-to-end girth (around both tips): $G_e = 2 \int_{-L/2}^{L/2} \sqrt{1 + r'(x)^2}\, dx$
- Tube along the long axis (square inner side $s$ or round inner diameter $d$): $s_\parallel = d_\parallel = D$
- Round tube across the long axis: $d_\perp = 2 \max_x \sqrt{x^2 + r(x)^2} = L$ (for these profiles the maximum is at the tips)
- Square tube across, ball axis parallel to a side: $s_\perp = L$
- Square tube across, ball axis on the diagonal: $s_{\perp,\min} = \min_\theta \max\big(w_x(\theta), w_y(\theta)\big)$, where $w_x, w_y$ are the widths of the side outline turned by the angle $\theta$. For an ellipse this is $\sqrt{(L^2 + D^2)/2}$ at $\theta = 45°$.
- Roller gap for an intake that squeezes the ball across its diameter: $g = (1 - c)\,D$, with the compression $c = 0.10$ to $0.25$ (GUESS).
- Gap window for the full range of $D$: $0.75\,D_{\max} \le g \le 0.90\,D_{\min}$. If $0.75\,D_{\max} > 0.90\,D_{\min}$, no single fixed gap gives 10 to 25% compression for all balls of the range.
- Balls in one layer in a square of side $W = 28\ \text{in} = 711.2\ \text{mm}$:
  - lying, all axes parallel (grid): $n = \lfloor W/L \rfloor \cdot \lfloor W/D \rfloor$
  - lying, 2 orientations: $n = \max_i \Big( i \lfloor W/D \rfloor + \Big\lfloor \frac{W - iL}{D} \Big\rfloor \lfloor W/L \rfloor \Big)$, where $i$ is the number of columns with the axis along $x$
  - lying, nested rows (each row shifted by $L/2$): row pitch $p_n = \max_{0 \le x \le L/2} \big( r(x) + r(x - L/2) \big)$, rows $= 1 + \lfloor (W - D)/p_n \rfloor$
  - standing on a tip: square grid $\lfloor W/D \rfloor^2$, hexagonal rows with pitch $\tfrac{\sqrt{3}}{2} D$
- Stack pitch in a magazine: lying with parallel axes $p = D$; end to end $p = L$; nested zig-zag (balls alternate left and right, magazine width $1.5L$) $p = p_n$.

"Range or design value" is the value for the range of $L$ and $D$ in `DIMENSIONS.md`. For the tubes, the pitches and the counts it is the value for the largest ball ($L_{\max}$, $D_{\max}$). Add your own clearance to the tube sizes and pitches.

## 2. Tables

### Size 5

| Quantity | Best estimate | Range or design value | Level |
|---|---|---|---|
| Length $L$ | 290 mm (11.42 in) | 280 to 300 mm | LIKELY (range CONFIRMED, Law 2) |
| Diameter $D$ | 185 mm (7.28 in) | 182.0 to 197.4 mm | LIKELY (range CONFIRMED, Law 2) |
| Mass | 440 to 455 g (maker text) | | CONFIRMED (maker text) |
| Volume $V$ | 5.14 L | | LIKELY |
| Girth, middle | 581 mm (22.88 in) | 572 to 620 mm | LIKELY |
| Girth, end to end | 753 mm (29.64 in) | | LIKELY |
| Tube along the axis (square side or round ID) | 185 mm (7.28 in) | 197 mm | LIKELY |
| Round tube across | 290 mm (11.42 in) | 300 mm | LIKELY |
| Square tube across, axis parallel to a side | 290 mm (11.42 in) | 300 mm | LIKELY |
| Square tube across, axis on the diagonal | 242 mm (9.52 in) at 45 deg | 252 mm | LIKELY |
| Roller gap $g$ (10 to 25 % compression) | 139 to 166 mm (5.46 to 6.56 in) | window 148 to 164 mm | GUESS |
| Balls in 28 in square, lying, grid | 6 | 6 (max size) | GUESS (rigid ball, full 28 in square) |
| Lying, 2 orientations mixed | 7 | 7 | GUESS |
| Lying, nested rows (shift $L/2$) | 6 (4 rows, pitch 159 mm) | 6 | GUESS |
| Standing on a tip, square grid / hex | 9 / 12 | 9 / 12 | GUESS |
| Stack pitch, lying, axes parallel | 185 mm (7.28 in) | 197 mm | LIKELY |
| Stack pitch, end to end | 290 mm (11.42 in) | 300 mm | LIKELY |
| Stack pitch, nested zig-zag (magazine width $1.5L$) | 159 mm (6.27 in) | 170 mm | LIKELY |


### Size 4

| Quantity | Best estimate | Range or design value | Level |
|---|---|---|---|
| Length $L$ | 275 mm (10.83 in) | 270 to 280 mm | CONFIRMED (other makers), LIKELY for this maker; range GUESS |
| Diameter $D$ | 175 mm (6.89 in) | 173.5 to 176.7 mm | CONFIRMED (other makers), LIKELY for this maker |
| Mass | 360 to 390 g (other makers) | | LIKELY (other makers) |
| Volume $V$ | 4.36 L | | GUESS (scaled size-5 profile) |
| Girth, middle | 550 mm (21.64 in) | 545 to 555 mm | LIKELY |
| Girth, end to end | 713 mm (28.09 in) | | GUESS (scaled size-5 profile) |
| Tube along the axis (square side or round ID) | 175 mm (6.89 in) | 177 mm | LIKELY |
| Round tube across | 275 mm (10.83 in) | 280 mm | LIKELY |
| Square tube across, axis parallel to a side | 275 mm (10.83 in) | 280 mm | LIKELY |
| Square tube across, axis on the diagonal | 229 mm (9.02 in) at 45 deg | 233 mm | GUESS (scaled size-5 profile) |
| Roller gap $g$ (10 to 25 % compression) | 131 to 158 mm (5.17 to 6.20 in) | window 133 to 156 mm | GUESS |
| Balls in 28 in square, lying, grid | 8 | 8 (max size) | GUESS (rigid ball, full 28 in square) |
| Lying, 2 orientations mixed | 8 | 8 | GUESS |
| Lying, nested rows (shift $L/2$) | 8 (4 rows, pitch 151 mm) | 8 | GUESS |
| Standing on a tip, square grid / hex | 16 / 14 | 16 / 14 | GUESS |
| Stack pitch, lying, axes parallel | 175 mm (6.89 in) | 177 mm | LIKELY |
| Stack pitch, end to end | 275 mm (10.83 in) | 280 mm | LIKELY |
| Stack pitch, nested zig-zag (magazine width $1.5L$) | 151 mm (5.93 in) | 152 mm | GUESS (scaled size-5 profile) |


### Size 3

| Quantity | Best estimate | Range or design value | Level |
|---|---|---|---|
| Length $L$ | 255 mm (10.04 in) | 250 to 260 mm | CONFIRMED (other makers), LIKELY for this maker; range GUESS |
| Diameter $D$ | 171 mm (6.73 in) | 170.3 to 171.9 mm | CONFIRMED (other makers), LIKELY for this maker |
| Mass | 300 to 340 g (other makers) | | LIKELY (other makers) |
| Volume $V$ | 3.86 L | | GUESS (scaled size-5 profile) |
| Girth, middle | 537 mm (21.15 in) | 535 to 540 mm | LIKELY |
| Girth, end to end | 674 mm (26.52 in) | | GUESS (scaled size-5 profile) |
| Tube along the axis (square side or round ID) | 171 mm (6.73 in) | 172 mm | LIKELY |
| Round tube across | 255 mm (10.04 in) | 260 mm | LIKELY |
| Square tube across, axis parallel to a side | 255 mm (10.04 in) | 260 mm | LIKELY |
| Square tube across, axis on the diagonal | 216 mm (8.50 in) at 45 deg | 219 mm | GUESS (scaled size-5 profile) |
| Roller gap $g$ (10 to 25 % compression) | 128 to 154 mm (5.05 to 6.06 in) | window 129 to 153 mm | GUESS |
| Balls in 28 in square, lying, grid | 8 | 8 (max size) | GUESS (rigid ball, full 28 in square) |
| Lying, 2 orientations mixed | 10 | 10 | GUESS |
| Lying, nested rows (shift $L/2$) | 8 (4 rows, pitch 147 mm) | 8 | GUESS |
| Standing on a tip, square grid / hex | 16 / 14 | 16 / 14 | GUESS |
| Stack pitch, lying, axes parallel | 171 mm (6.73 in) | 172 mm | LIKELY |
| Stack pitch, end to end | 255 mm (10.04 in) | 260 mm | LIKELY |
| Stack pitch, nested zig-zag (magazine width $1.5L$) | 147 mm (5.79 in) | 148 mm | GUESS (scaled size-5 profile) |


### Midi (size 2)

| Quantity | Best estimate | Range or design value | Level |
|---|---|---|---|
| Length $L$ | 215 mm (8.46 in) | 205 to 250 mm | LIKELY |
| Diameter $D$ | 119 mm (4.69 in) | 119.0 to 140.0 mm | GUESS |
| Mass | 190 to 210 g (maker text) | | CONFIRMED (maker text) |
| Volume $V$ | 1.47 L | | GUESS |
| Girth, middle | 374 mm (14.72 in) | 374 to 440 mm | GUESS |
| Girth, end to end | 523 mm (20.61 in) | | GUESS |
| Tube along the axis (square side or round ID) | 119 mm (4.69 in) | 140 mm | GUESS |
| Round tube across | 215 mm (8.46 in) | 250 mm | GUESS |
| Square tube across, axis parallel to a side | 215 mm (8.46 in) | 250 mm | GUESS |
| Square tube across, axis on the diagonal | 166 mm (6.53 in) at 45 deg | 193 mm | GUESS |
| Roller gap $g$ (10 to 25 % compression) | 89 to 107 mm (3.51 to 4.22 in) | window 105 to 107 mm | GUESS |
| Balls in 28 in square, lying, grid | 15 | 10 (max size) | GUESS (rigid ball, full 28 in square) |
| Lying, 2 orientations mixed | 17 | 12 | GUESS |
| Lying, nested rows (shift $L/2$) | 18 (7 rows, pitch 98 mm) | 10 | GUESS |
| Standing on a tip, square grid / hex | 25 / 30 | 25 / 23 | GUESS |
| Stack pitch, lying, axes parallel | 119 mm (4.69 in) | 140 mm | GUESS |
| Stack pitch, end to end | 215 mm (8.46 in) | 250 mm | GUESS |
| Stack pitch, nested zig-zag (magazine width $1.5L$) | 98 mm (3.87 in) | 116 mm | GUESS |


### Mini (size 1)

| Quantity | Best estimate | Range or design value | Level |
|---|---|---|---|
| Length $L$ | 160 mm (6.30 in) | 150 to 170 mm | LIKELY |
| Diameter $D$ | 89 mm (3.50 in) | 75.0 to 100.0 mm | GUESS |
| Mass | 115 to 125 g (maker text) | | CONFIRMED (maker text) |
| Volume $V$ | 0.61 L | | GUESS |
| Girth, middle | 280 mm (11.01 in) | 236 to 314 mm | GUESS |
| Girth, end to end | 390 mm (15.36 in) | | GUESS |
| Tube along the axis (square side or round ID) | 89 mm (3.50 in) | 100 mm | GUESS |
| Round tube across | 160 mm (6.30 in) | 170 mm | GUESS |
| Square tube across, axis parallel to a side | 160 mm (6.30 in) | 170 mm | GUESS |
| Square tube across, axis on the diagonal | 124 mm (4.87 in) at 45 deg | 133 mm | GUESS |
| Roller gap $g$ (10 to 25 % compression) | 67 to 80 mm (2.63 to 3.15 in) | no common gap (75 > 68 mm) | GUESS |
| Balls in 28 in square, lying, grid | 28 | 28 (max size) | GUESS (rigid ball, full 28 in square) |
| Lying, 2 orientations mixed | 31 | 29 | GUESS |
| Lying, nested rows (shift $L/2$) | 32 (9 rows, pitch 74 mm) | 28 | GUESS |
| Standing on a tip, square grid / hex | 49 / 63 | 49 / 52 | GUESS |
| Stack pitch, lying, axes parallel | 89 mm (3.50 in) | 100 mm | GUESS |
| Stack pitch, end to end | 160 mm (6.30 in) | 170 mm | GUESS |
| Stack pitch, nested zig-zag (magazine width $1.5L$) | 74 mm (2.91 in) | 83 mm | GUESS |

## 3. Summary for a robot of 28 in x 28 in

| Class | $L \times D$ (mm) | Tube along axis | Tube across (round) | Roller gap $g$ | Lying, best | Standing, best |
|---|---|---|---|---|---|---|
| Size 5 | $290 \times 185$ | 185 (197 max) | 290 (300 max) | 139 to 166 | 7 | 12 |
| Size 4 | $275 \times 175$ | 175 (177 max) | 275 (280 max) | 131 to 158 | 8 | 16 |
| Size 3 | $255 \times 171$ | 171 (172 max) | 255 (260 max) | 128 to 154 | 10 | 16 |
| Midi | $215 \times 119$ | 119 (140 max) | 215 (250 max) | 89 to 107 | 18 | 30 |
| Mini | $160 \times 89$ | 89 (100 max) | 160 (170 max) | 67 to 80 | 32 | 63 |

Values in mm. Picture: `robot_fit.png`.

## 4. Notes and limits

- **Frame area.** The counts use the full $28 \times 28$ in square. The usable space inside the frame is smaller (frame tube, bumpers, mechanisms). The counts are upper limits. (GUESS)
- **Rigid balls.** Inflatable balls can be squeezed. A soft ball can fit in a slightly smaller space, but it also sags under the weight of other balls. The counts and pitches do not include this.
- **Standing on a tip** is not stable without a guide. It is shown only as a limit.
- **Midi and mini diameter.** The range of $D$ is large (119 to 140 mm and 75 to 100 mm). For the mini, no fixed roller gap gives 10 to 25% compression over the full range (75 mm > 68 mm). Use a sprung or adjustable roller, or wait for the real dimensions.
- **Sizes 4 and 3.** No photo of the maker exists. The shape is the size-5 profile, scaled to the published length and diameter (Gilbert, Sports Ball Shop, W Rugby). The model end-to-end girths (713 and 674 mm) are 1% below the published values (720 and 680 mm). The length ranges ($\pm 5$ mm) are a GUESS.
- **Seams, valve, tip bump.** The detail models (`*_detail.step`) have a seam groove of $1.5 \times 0.7$ mm, a valve recess of 8 mm diameter and 1.5 mm depth, and a tip bump (sphere of diameter $0.07\,D$, standing $0.012\,L$ out of the body tip). All are GUESSES. The overall length of a detail model is $L$, with the bumps. The body is $L - 2h$ long, thus the detail volume is 2 to 3% smaller than the smooth volume. Use the smooth model volume in this file.
- **Roller compression** of 10 to 25% is a common starting value for foam and inflatable game pieces. It is a GUESS for this ball. Test with a real ball.
