# -*- coding: utf-8 -*-
"""
极光雪夜 · 粒子圣诞树（matplotlib + numpy，纯代码生成，不需要任何素材）
运行：python xmas_tree_3d.py

画面：极光夜空 + 雪山剪影 + 湖面倒影，白色粒子螺旋圣诞树从树顶星光向下生长，
白色灯带盘绕，彩球闪烁，雪花飘落，底部花体 Merry Christmas。
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Ellipse, Polygon as MplPolygon

# ---------------- 画布与几何 ----------------
W, H = 16.0, 9.0            # 画布世界坐标（16:9）
HORIZON = 4.15              # 地平线（水面）高度
BASE_Y = 4.02               # 树底高度
TREE_H = 10.0               # 树高（3D 单位）
TREE_R = 3.05               # 树底半径（3D 单位）
Z_SCALE = 0.36              # 3D 高度 -> 画布高度
X_SCALE = 0.62              # 3D 半径 -> 画布宽度
COILS = 7.0                 # 灯带盘绕圈数
FPS = 12
SEED = 20241225
BG_W, BG_H = 1152, 648

SKY_TOP = np.array([0.006, 0.012, 0.040])
SKY_LOW = np.array([0.045, 0.062, 0.130])
PARTICLE_RGB = np.array([0.82, 0.89, 1.00])
BULB_COLORS = ["#ff3f5f", "#ffd166", "#ff8fd6", "#e74c3c", "#9ad8ff", "#ffb347"]

CODE_LINES = [
    "def snowflake(angle, height):",
    "    band = 1 - 0.5 * cos(angle * 4)",
    "    drift = 0.18 * sin(time * 0.6)",
    "    return band, height + drift",
    "",
    "def bloom(size, radius):",
    "    if size < radius:",
    "        return 1 - size / radius",
    "    return 0.0",
    "",
    "def starlight(angle, time):",
    "    pulse = 0.85 + 0.14 * cos(time)",
    "    rays = sin(cos(4 * angle)) ** 2",
    "    return radius * (pulse + rays)",
    "",
    "def garland(height, time):",
    "    turn = 38 * pi * height",
    "    phase = turn * time * 0.25",
    "    return radius * (1 - height) * cos(phase)",
    "",
    "def snowflakes(time, height):",
    "    drift = sin(time * 0.6) * 0.18",
    "    fall = (time * 0.08) % 1",
    "    return drift, height - fall",
]


# ================= 工具 =================
def _box_blur(a, k):
    """可分离的箱式模糊，用于柔化极光/倒影。"""
    if k < 3:
        return a
    k = int(k) | 1
    pad = k // 2
    p = np.pad(a, ((pad, pad), (0, 0)), mode="edge")
    c = np.cumsum(p, axis=0)
    c = np.vstack([np.zeros((1, a.shape[1])), c])
    a = (c[k:] - c[:-k]) / k
    p = np.pad(a, ((0, 0), (pad, pad)), mode="edge")
    c = np.cumsum(p, axis=1)
    c = np.hstack([np.zeros((a.shape[0], 1)), c])
    return (c[:, k:] - c[:, :-k]) / k


def _add_glow(img, cx, cy, rx, ry, color, strength, power=2.2):
    """把一团椭圆光晕直接叠加进背景图（省掉每帧重绘的图片开销）。"""
    h, w, _ = img.shape
    x0, x1 = max(0, int(cx - rx)), min(w, int(cx + rx) + 1)
    y0, y1 = max(0, int(cy - ry)), min(h, int(cy + ry) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    gx = (np.arange(x0, x1) - cx) / rx
    gy = (np.arange(y0, y1) - cy) / ry
    gxx, gyy = np.meshgrid(gx, gy)
    alpha = np.clip(1 - np.hypot(gxx, gyy), 0, 1) ** power * strength
    img[y0:y1, x0:x1] += alpha[..., None] * np.array(color)


def _ridge(w, rng, coarse=44):
    """随机起伏的山脊曲线，归一化到 0~1。"""
    ctrl = rng.normal(0.0, 1.0, coarse)
    ctrl = np.convolve(ctrl, np.ones(3) / 3.0, mode="same")
    ridge = np.interp(np.arange(w), np.linspace(0, w - 1, coarse), ctrl)
    ridge = _box_blur(ridge[None, :], 5)[0]
    ridge -= ridge.min()
    return ridge / (ridge.max() + 1e-9)


# ================= 背景：极光 / 雪山 / 湖面 =================
def _make_background(rng):
    w, h = BG_W, BG_H
    img = np.zeros((h, w, 3), dtype=np.float64)
    horizon_px = int(h * (1.0 - HORIZON / H))
    sky_h = horizon_px

    # 夜空渐变
    t = np.clip(np.linspace(0.0, 1.0, h), 0, 1) ** 1.35
    img[:] = SKY_TOP[None, None, :] + (SKY_LOW - SKY_TOP)[None, None, :] * t[:, None, None]

    yy = np.arange(sky_h)[:, None] / sky_h            # 0=天顶 1=地平线
    xx = np.linspace(0.0, 1.0, w)[None, :]

    # 极光：柔和光带 + 缓慢水平起伏
    bands = [
        ((0.26, 1.00, 0.66), 0.30, 0.075, 1.5, 0.075, 0.72),
        ((0.14, 0.82, 0.86), 0.18, 0.090, 1.0, 0.095, 0.62),
        ((0.62, 0.28, 0.92), 0.10, 0.055, 2.1, 0.070, 0.48),
        ((0.92, 0.36, 0.72), 0.42, 0.070, 1.7, 0.060, 0.34),
        ((0.18, 0.92, 0.74), 0.50, 0.050, 0.8, 0.150, 0.34),
        ((0.30, 1.00, 0.72), 0.06, 0.045, 1.2, 0.100, 0.40),
        ((0.55, 0.95, 0.70), 0.24, 0.060, 2.6, 0.085, 0.30),
    ]
    aurora = np.zeros((sky_h, w, 3))
    for color, base, amp, freq, sigma, inten in bands:
        p1, p2, p3 = rng.uniform(0, 2 * np.pi, 3)
        center = (base
                  + amp * np.sin(2 * np.pi * freq * xx + p1)
                  + 0.4 * amp * np.sin(2 * np.pi * freq * 2.7 * xx + p2))
        prof = np.exp(-((yy - center) ** 2) / (2 * sigma ** 2))
        var = 0.55 + 0.45 * np.sin(2 * np.pi * 1.3 * xx + p3) * np.sin(2 * np.pi * 2.9 * xx + p1)
        glow = prof * var * inten * (1.0 - yy) ** 0.7
        aurora += glow[..., None] * np.array(color)

    # 竖向光帘质感（很淡，模糊后只留柔丝）
    curtain = (np.sin(2 * np.pi * 26 * xx + rng.uniform(0, 6.28))
               * np.sin(2 * np.pi * 41 * xx + rng.uniform(0, 6.28))) ** 2
    curtain = _box_blur(curtain, 21)[0][None, :, None]
    vert = np.exp(-((yy - 0.22) / 0.30) ** 2)[..., None]
    aurora += curtain * 0.07 * np.array([0.20, 0.85, 0.70])[None, None, :] * vert

    for c in range(3):
        aurora[..., c] = _box_blur(aurora[..., c], 11)
    img[:sky_h] += aurora

    # 天空碎星
    n_star = 520
    for _ in range(n_star):
        x = rng.integers(0, w)
        y = rng.integers(0, int(sky_h * 0.92))
        b = rng.uniform(0.05, 0.85) ** 2.2
        img[y, x] += b
        img[y, min(w - 1, x + 1)] += b * 0.35
        img[min(h - 1, y + 1), x] += b * 0.35

    _add_mountains(img, horizon_px, rng)
    _add_lake(img, horizon_px)
    return np.clip(img, 0.0, 1.0)


def _add_mountains(img, horizon_px, rng):
    h, w, _ = img.shape
    rows = np.arange(h)[:, None]

    layers = (
        # (起伏px, 基准px, 颜色, 积雪强度)
        (38.0, 20.0, np.array([0.046, 0.060, 0.102]), 0.75),
        (26.0, 6.0, np.array([0.016, 0.022, 0.050]), 0.30),
    )
    for amp, base, color, snow_amt in layers:
        ridge = _ridge(w, rng)
        top = horizon_px - (base + amp * ridge)
        mask = rows >= top[None, :]
        img[mask] = color

        d = np.clip(rows - top[None, :], 0, None)
        snow = np.exp(-d / 3.0) * np.clip((ridge - 0.70) / 0.30, 0, 1)[None, :] * mask
        img += snow[..., None] * np.array([0.40, 0.50, 0.66]) * snow_amt
    return img


def _add_lake(img, horizon_px):
    h, w, _ = img.shape
    rows = np.arange(horizon_px, h)
    depth = (rows - horizon_px) / max(1, h - horizon_px)

    lake = np.zeros((len(rows), w, 3))
    for i, row in enumerate(rows):
        src = int(np.clip(2 * horizon_px - row, 0, horizon_px - 1))
        shift = int(round(2.2 * np.sin(row * 0.22) + 1.2 * np.sin(row * 0.07)))
        lake[i] = np.roll(img[src], shift, axis=0)

    for c in range(3):
        lake[..., c] = _box_blur(lake[..., c], 5)

    fade = (0.30 * (1.0 - 0.68 * depth))[:, None, None]
    img[horizon_px:] = lake * fade + np.array([0.008, 0.014, 0.040])[None, None, :] * (1 - depth)[:, None, None]

    # 水面横向反光
    for _ in range(40):
        y = int(np.random.default_rng(int(rows[0]) + _).integers(horizon_px + 3, h))
        x0 = int(np.random.default_rng(y).integers(0, w // 2))
        x1 = x0 + int(np.random.default_rng(y + 1).integers(w // 8, w // 3))
        img[y, x0:x1] += 0.05
    return img


# ================= 树体 =================
def _make_tree(rng):
    """圆锥壳上的密集粒子，越靠近白色灯带越亮，构成有体积感的发光树。"""
    n = 6500
    t = rng.random(n) ** 0.85
    theta = rng.uniform(0.0, 2 * np.pi, n)
    r_surface = TREE_R * (1.0 - t) ** 0.95
    r = r_surface * (0.50 + 0.50 * np.sqrt(rng.random(n)))
    z = TREE_H * t + rng.normal(0.0, 0.05, n)

    # 与灯带的角距离 -> 亮度加成
    coil_theta = t * 2 * np.pi * COILS
    dtheta = np.abs(np.angle(np.exp(1j * (theta - coil_theta))))
    near = np.exp(-(dtheta / 0.55) ** 2)

    bright = np.clip(0.42 + 0.58 * near * rng.uniform(0.55, 1.0, n), 0, 1)
    sizes = 2.2 + 7.0 * near * rng.uniform(0.4, 1.0, n)

    pts = np.column_stack([r * np.cos(theta), r * np.sin(theta), z, t])
    colors = np.zeros((n, 4))
    colors[:, :3] = PARTICLE_RGB[None, :] * (0.40 + 0.70 * bright)[:, None]
    colors[:, 3] = np.clip(0.40 + 0.60 * bright, 0, 1)

    # 锥体内薄雾，让树体有连续的光感
    m = 900
    tt = rng.random(m) ** 0.8
    ang = rng.uniform(0, 2 * np.pi, m)
    rr = TREE_R * (1 - tt) * (0.2 + 0.8 * np.sqrt(rng.random(m)))
    mist = np.column_stack([rr * np.cos(ang), rr * np.sin(ang),
                            TREE_H * tt + rng.normal(0, 0.08, m), tt])
    mist_sizes = rng.uniform(0.5, 1.8, m)
    mist_alpha = rng.uniform(0.12, 0.32, m)
    mist_colors = np.column_stack([PARTICLE_RGB[None, :] * mist_alpha[:, None] * 1.6,
                                   mist_alpha * 1.5])
    mist_colors = np.clip(mist_colors, 0, 1)

    # 少量更亮的星点
    m2 = 170
    ts = rng.random(m2) ** 0.9
    th = ts * 2 * np.pi * COILS + rng.normal(0, 0.12, m2)
    rs = TREE_R * (1 - ts) ** 0.95
    spark = np.column_stack([
        rs * np.cos(th), rs * np.sin(th), TREE_H * ts + rng.normal(0, 0.06, m2), ts
    ])
    spark_sizes = rng.uniform(6.0, 15.0, m2)
    spark_colors = np.tile([0.95, 0.98, 1.0, 0.95], (m2, 1))

    pts = np.vstack([pts, mist, spark])
    sizes = np.concatenate([sizes, mist_sizes, spark_sizes])
    colors = np.vstack([colors, mist_colors, spark_colors])
    return pts, sizes, colors


def _project(pts, theta=0.0):
    """绕竖直轴旋转后投影到画布；返回 (x, y, depth)。"""
    c, s = np.cos(theta), np.sin(theta)
    rx = pts[:, 0] * c + pts[:, 1] * s
    ry = pts[:, 1] * c - pts[:, 0] * s
    px = W / 2 + rx * X_SCALE
    py = BASE_Y + pts[:, 2] * Z_SCALE + ry * 0.05
    return px, py, ry


def _helix_curve(n=1600):
    t = np.linspace(0.0, 1.0, n)
    theta = t * 2 * np.pi * COILS
    r = TREE_R * (1 - t) ** 0.95
    return np.column_stack([r * np.cos(theta), r * np.sin(theta), TREE_H * t, t])


def _pick_font(candidates, fallback):
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            return name
    return fallback


def create_figure():
    rng = np.random.default_rng(SEED)
    bg = _make_background(rng)

    # 树体柔光与树顶星芒的光晕直接烘进背景图，避免每帧重绘大图
    star_y = BASE_Y + TREE_H * Z_SCALE
    upp = BG_W / W
    _add_glow(bg, W / 2 * upp, (1 - (BASE_Y + star_y) / 2 / H) * BG_H,
              4.8 * upp, (star_y - BASE_Y) * 0.66 * upp,
              (0.50, 0.68, 1.00), 0.26, 1.7)
    # 树底在水面上的一团反光
    _add_glow(bg, W / 2 * upp, (1 - (BASE_Y - 0.35) / H) * BG_H,
              3.4 * upp, 0.9 * upp, (0.60, 0.76, 1.00), 0.22, 1.8)
    for size, strength in ((2.6, 0.10), (1.6, 0.20), (0.9, 0.38)):
        _add_glow(bg, W / 2 * upp, (1 - star_y / H) * BG_H,
                  size * upp, size * upp, (0.85, 0.94, 1.00), strength, 2.4)
    bg = np.clip(bg, 0.0, 1.0)

    fig = plt.figure(figsize=(12.8, 7.2), dpi=90)
    fig.patch.set_facecolor("#000000")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(bg, extent=(0, W, 0, H), origin="upper",
              interpolation="bilinear", aspect="auto", zorder=0)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.set_axis_off()

    # 左侧装饰代码（整段一次性绘制，避免每帧渲染几十个文字对象）
    code_font = _pick_font(["Consolas", "Cascadia Mono", "DejaVu Sans Mono"], "monospace")
    ax.text(0.32, 0.90 * H, "\n".join(CODE_LINES), fontsize=6.0, color="#8ea6c8",
            alpha=0.18, family=code_font, va="top", zorder=2, linespacing=1.78)

    # 湖面涟漪
    ripples = []
    for _ in range(4):
        ring = Ellipse((W / 2, BASE_Y + 0.01), 1.0, 0.20, fill=False,
                       edgecolor="#d7e8ff", lw=0.8, alpha=0.0, zorder=1)
        ax.add_patch(ring)
        ripples.append(ring)

    # 白色灯带（三层描边做发光，随生长动画逐段画出，并跟随自转）
    helix_pts = _helix_curve()
    gx0, gy0, _ = _project(helix_pts)
    garland_glow, = ax.plot(gx0, gy0, color="#ffffff", lw=6.0, alpha=0.06,
                            solid_capstyle="round", zorder=3)
    garland_mid, = ax.plot(gx0, gy0, color="#dcecff", lw=3.0, alpha=0.12,
                           solid_capstyle="round", zorder=4)
    garland, = ax.plot(gx0, gy0, color="#ffffff", lw=1.2, alpha=0.40,
                       solid_capstyle="round", zorder=5)

    # 树体粒子（按深度排序）
    pts, sizes, colors = _make_tree(rng)
    order = np.argsort(pts[:, 1])
    pts, sizes, colors = pts[order], sizes[order], colors[order]
    px, py, _d = _project(pts)
    twinkle_phase = rng.uniform(0, 2 * np.pi, len(px))
    grow_delay = (1.0 - pts[:, 3]) * 55.0
    particles = ax.scatter(px, py, s=sizes, c=np.clip(colors, 0, 1), linewidths=0, zorder=6)

    # 湖面里的树影（镜像、压暗、越深越淡）
    refl_idx = np.arange(0, len(px), 4)
    refl_y = 2 * BASE_Y - py[refl_idx]
    refl_sizes = sizes[refl_idx] * 0.85
    refl_colors = colors[refl_idx].copy()
    refl_depth = np.clip(BASE_Y - refl_y, 0, None)
    refl_colors[:, 3] = np.clip(0.22 * (1 - refl_depth / 3.2), 0, 1)
    reflection = ax.scatter(px[refl_idx], refl_y, s=refl_sizes,
                            c=np.clip(refl_colors, 0, 1), linewidths=0, zorder=2)
    refl_delay = grow_delay[refl_idx]
    garland_refl, = ax.plot([], [], color="#bfd6ff", lw=1.0, alpha=0.10, zorder=2)

    # 彩球
    n_bulb = 36
    bt = rng.uniform(0.02, 0.97, n_bulb)
    btheta = bt * 2 * np.pi * COILS + rng.normal(0, 0.09, n_bulb)
    br = TREE_R * (1 - bt) ** 0.95 * 1.03
    bulb_pts = np.column_stack([br * np.cos(btheta), br * np.sin(btheta), TREE_H * bt, bt])
    bx, by, _bd = _project(bulb_pts)
    bulb_colors = [BULB_COLORS[i] for i in rng.integers(0, len(BULB_COLORS), n_bulb)]
    bulb_size = rng.uniform(12, 36, n_bulb)
    bulb_phase = rng.uniform(0, 2 * np.pi, n_bulb)
    bulb_delay = (1.0 - bt) * 55.0
    bulbs_glow = ax.scatter(bx, by, s=bulb_size * 4.0, c=bulb_colors, alpha=0.22,
                            linewidths=0, zorder=7)
    bulbs = ax.scatter(bx, by, s=bulb_size, c=bulb_colors, alpha=0.95,
                       linewidths=0, zorder=8)

    # 树顶星光（光晕已烘进背景，这里只画星形与光芒）
    star_verts = np.array([[0.0, 1.0], [0.17, 0.17], [1.0, 0.0], [0.17, -0.17],
                           [0.0, -1.0], [-0.17, -0.17], [-1.0, 0.0], [-0.17, 0.17]]) * 0.52
    star = MplPolygon(star_verts + np.array([W / 2, star_y]), closed=True,
                      facecolor="#ffffff", edgecolor="none", alpha=0.95, zorder=12)
    ax.add_patch(star)

    rays = []
    for ang in (0.0, np.pi / 2, np.pi, -np.pi / 2):
        for f0, f1, a, lw in ((0.54, 0.85, 0.55, 1.5), (0.85, 1.10, 0.30, 1.1), (1.10, 1.32, 0.13, 0.8)):
            ln, = ax.plot([W / 2 + f0 * np.cos(ang), W / 2 + f1 * np.cos(ang)],
                          [star_y + f0 * np.sin(ang), star_y + f1 * np.sin(ang)],
                          color="#ffffff", alpha=a, lw=lw, solid_capstyle="round", zorder=11)
            rays.append((ln, a))
    for ang in (np.pi / 4, 3 * np.pi / 4, 5 * np.pi / 4, 7 * np.pi / 4):
        ln, = ax.plot([W / 2 + 0.20 * np.cos(ang), W / 2 + 0.46 * np.cos(ang)],
                      [star_y + 0.20 * np.sin(ang), star_y + 0.46 * np.sin(ang)],
                      color="#ffffff", alpha=0.40, lw=1.0, solid_capstyle="round", zorder=11)
        rays.append((ln, 0.40))

    # 雪花
    n_snow = 220
    snow_xy = np.column_stack([rng.uniform(0, W, n_snow), rng.uniform(0, H, n_snow)])
    snow_spd = rng.uniform(0.012, 0.055, n_snow)
    snow_drift = rng.uniform(-0.006, 0.006, n_snow)
    snow = ax.scatter(snow_xy[:, 0], snow_xy[:, 1], s=rng.uniform(2, 11, n_snow),
                      c="#e8f2ff", alpha=0.5, linewidths=0, zorder=9)

    # 文案
    script_font = _pick_font(["Segoe Script", "Brush Script MT", "Lucida Handwriting",
                              "Gabriola", "Ink Free"], "DejaVu Sans")
    ax.text(W / 2, 0.85, "Merry Christmas", fontsize=36, color="#f4f8ff",
            ha="center", va="bottom", family=script_font, zorder=13,
            style="italic" if script_font == "DejaVu Sans" else "normal")

    state = {"snow": snow_xy, "rng": np.random.default_rng(SEED + 7)}

    def animate(frame):
        grow = np.clip((frame - grow_delay) / 14.0, 0.0, 1.0)
        twinkle = 0.80 + 0.28 * np.sin(frame * 0.15 + twinkle_phase)
        # 整棵树立体自转
        theta = frame * 0.010
        px, py, _d = _project(pts, theta)
        particles.set_offsets(np.column_stack([px, py]))
        particles.set_sizes(sizes * grow * twinkle)

        refl_y = 2 * BASE_Y - py[refl_idx]
        reflection.set_offsets(np.column_stack([px[refl_idx], refl_y]))
        grow_refl = np.clip((frame - refl_delay) / 14.0, 0.0, 1.0)
        reflection.set_sizes(refl_sizes * grow_refl * twinkle[refl_idx])

        hx, hy, _hd = _project(helix_pts, theta)
        drawn = np.clip((frame - 2) / 70.0, 0.0, 1.0)
        k = max(2, int(len(hx) * drawn))
        garland.set_data(hx[-k:], hy[-k:])
        garland_mid.set_data(hx[-k:], hy[-k:])
        garland_glow.set_data(hx[-k:], hy[-k:])
        hy_r = 2 * BASE_Y - hy
        vis = hy_r > BASE_Y - 2.6
        garland_refl.set_data(np.where(vis, hx, np.nan), np.where(vis, hy_r, np.nan))

        bb_x, bb_y, _bdd = _project(bulb_pts, theta)
        alive = np.clip((frame - bulb_delay) / 14.0, 0.0, 1.0)
        beat = 0.82 + 0.32 * np.sin(frame * 0.17 + bulb_phase)
        bulbs.set_offsets(np.column_stack([bb_x, bb_y]))
        bulbs_glow.set_offsets(np.column_stack([bb_x, bb_y]))
        bulbs.set_sizes(bulb_size * alive * beat)
        bulbs_glow.set_sizes(bulb_size * alive * beat * 4.0)

        pulse = 0.86 + 0.14 * np.sin(frame * 0.10)
        for ln, a in rays:
            ln.set_alpha(a * pulse)
        sc = 0.94 + 0.10 * np.sin(frame * 0.10)
        star.set_xy(star_verts * sc + np.array([W / 2, star_y]))

        s = state["snow"]
        s[:, 1] -= snow_spd
        s[:, 0] += snow_drift + 0.004 * np.sin(frame * 0.05 + s[:, 1])
        out = s[:, 1] < -0.2
        if np.any(out):
            n = int(out.sum())
            s[out, 0] = state["rng"].uniform(0, W, n)
            s[out, 1] = H + state["rng"].uniform(0.0, 0.6, n)
        snow.set_offsets(s)

        for i, ring in enumerate(ripples):
            phase = (frame * 0.010 + i / len(ripples)) % 1.0
            wdt = 1.0 + phase * 6.0
            ring.set_width(wdt)
            ring.set_height(wdt * 0.18)
            ring.set_alpha(0.18 * (1 - phase) ** 1.7)

        return (particles, reflection, garland_glow, garland_mid, garland, garland_refl,
                bulbs_glow, bulbs, star, snow, *[ln for ln, _a in rays], *ripples)

    animate(0)
    return fig, animate


def main():
    fig, animate = create_figure()
    global _animation
    _animation = FuncAnimation(fig, animate, interval=1000 // FPS, blit=True,
                               cache_frame_data=False)
    plt.show()


if __name__ == "__main__":
    main()
