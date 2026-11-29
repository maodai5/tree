# -*- coding: utf-8 -*-
"""
粉色圣诞树 · 分层裙边闪光版（pygame 粒子 3D）
运行: python pink_tree_tornado.py

效果: 龙卷粒子开场 -> 蓝白金配色螺旋弹簧圣诞树 -> 流星砸中树尖 -> 冲击波 -> 树顶金色空心爱心
      光粒子飞出在树旁画出一颗大爱心，满树四芒星闪光，地面星系漩涡浪环，雪花飘落
操作: 鼠标拖拽旋转 / 滚轮缩放 / 方向键旋转俯仰 / +- 缩放
      F11 全屏  R 重播开场  Q 或 ESC 退出
依赖: pip install pygame-ce
"""

import math
import os
import random
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
try:
    import pygame
except ImportError:
    sys.exit(
        "没有找到 pygame。\n"
        "终端执行: pip install pygame-ce\n"
        "(Python 3.14 装 pygame 会编译失败，用 pygame-ce 替代，代码不用改)"
    )

# ---------------- 参数 ----------------
BASE_W, BASE_H = 1200, 760
FPS = 60
BG = (3, 6, 14)
TURNS = 7.5         # 螺旋圈数（弹簧状盘绕）
SPIRAL_DOTS = 5200  # 螺旋带粒子数
FILL_DOTS = 1200    # 树身内部空气感粒子
TIP_DOTS = 400      # 顶部收尖粒子
SPARKLE_P = 0.045   # 粒子成为四芒星闪光的概率
GROUND_DOTS = 2200  # 地面星尘
RING_COUNT = 12     # 地面漩涡浪环圈数
STARS = 520         # 背景星星
SNOW = 260          # 飘落雪花数量
HEART_PTS = 36      # 树顶空心爱心的轮廓粒子数
BESIDE_HEART_PTS = 84   # 树旁大爱心的轮廓粒子数
AUTO_SPIN = 1       # 自动旋转，改 0 就纯手动

# 开场时间轴 (秒)，改这些就能调节奏
T_VORTEX = 0.45     # 龙卷开始凝聚
VORTEX_DUR = 1.75   # 每个粒子从地面螺旋升到落点所需时间
T_METEOR = 2.3      # 流星开始坠落的时刻
T_IMPACT = 3.5      # 砸中树尖的时刻（冲击波、白光、光晕都从这里开始）

WHITE = [
    (255, 255, 255),
    (235, 242, 255),
    (212, 227, 255),
    (190, 212, 250),
    (172, 196, 240),
]
PINK = [
    (185, 225, 255),
    (150, 205, 255),
    (115, 180, 250),
    (85, 150, 235),
    (60, 115, 210),
]
RED = [
    (255, 235, 160),
    (255, 218, 105),
    (248, 198, 70),
]

WIDTH, HEIGHT = BASE_W, BASE_H
S = 1.0
CX, CY = BASE_W / 2.0, BASE_H * 0.5
TR_H, TR_R = 420.0, 172.0
K = 1.0


def layout(w, h):
    global WIDTH, HEIGHT, S, CX, CY, K
    WIDTH, HEIGHT = w, h
    S = min(w / BASE_W, h / BASE_H)
    CX, CY = w / 2.0, h * 0.5
    K = (h * 0.60) / TR_H


# ---------------- 造点 ----------------
def build_points():
    """(x, y, z, 尺寸, 颜色, 出现时刻, 时长, 半径, 角度, 闪光相位)
    y 向上，树底 y=0，地面 y=-2。闪光相位 0 = 普通粒子，>0 = 四芒星闪光"""
    pts = []

    def add(x, y, z, size, color, app, dur, spk=0):
        pts.append((x, y, z, size, color, app, dur, math.hypot(x, z), math.atan2(z, x), spk))

    # ---- 螺旋弹簧树身（带状螺旋，底粗顶细，圈间留缝） ----
    for _ in range(SPIRAL_DOTS):
        f = random.random()                       # 0=树底 -> 1=树顶
        th = f * TURNS * 2 * math.pi + random.gauss(0, 0.22)
        r = TR_R * pow(1.0 - f, 1.05) * (1.0 + 0.09 * random.gauss(0, 1.0))
        y = f * TR_H + random.gauss(0, 6.5)
        sz = random.choice([1.2, 1.4, 1.8, 2.2])
        roll = random.random()                    # 外缘亮白、内缘深蓝、穿插金色
        if roll < 0.55:
            c = random.choices(WHITE[0:2] + [PINK[0]], weights=(0.5, 0.32, 0.18))[0]
        elif roll < 0.88:
            c = random.choices(PINK[1:3], weights=(0.6, 0.4))[0]
        else:
            c = random.choices(RED[0:2], weights=(0.6, 0.4))[0]
        spk = random.uniform(0, 6.28) if random.random() < SPARKLE_P else 0
        add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
            T_VORTEX + random.uniform(0.0, 0.55), VORTEX_DUR * random.uniform(0.85, 1.15), spk)

    # ---- 内部空气感填充（稀疏、暗、小） ----
    for _ in range(FILL_DOTS):
        f = random.random() ** 0.9
        base_r = TR_R * pow(1.0 - f, 1.02)
        r = base_r * random.uniform(0.12, 0.8)
        th = random.uniform(0, 2 * math.pi)
        sz = random.choice([1.0, 1.2, 1.4])
        c = random.choices(WHITE[2:4] + [PINK[2], RED[0]], weights=(0.45, 0.3, 0.17, 0.08))[0]
        add(math.cos(th) * r, f * TR_H * 0.97, math.sin(th) * r, sz, c,
            T_VORTEX + random.uniform(0.0, 0.7), VORTEX_DUR * random.uniform(0.85, 1.2))

    # ---- 顶部收尖 ----
    for _ in range(TIP_DOTS):
        f = random.random()
        y = TR_H * (0.90 + 0.10 * f)
        r = TR_R * 0.09 * (1.0 - f) * random.uniform(0.25, 1.0)
        th = random.uniform(0, 2 * math.pi)
        sz = random.choice([1.2, 1.5, 1.9])
        c = random.choices(WHITE[0:2] + [PINK[0], RED[1]], weights=(0.42, 0.30, 0.16, 0.12))[0]
        spk = random.uniform(0, 6.28) if random.random() < SPARKLE_P * 1.4 else 0
        add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
            T_VORTEX + random.uniform(0.0, 0.55), VORTEX_DUR * random.uniform(0.85, 1.15), spk)

    # ---- 地面星尘（白粉混合，越靠中心越密） ----
    for _ in range(GROUND_DOTS):
        ang = random.uniform(0, 2 * math.pi)
        rad = (random.random() ** 0.55) * TR_R * 3.2
        sz = random.choice([1.2, 1.6])
        c = random.choices(WHITE[1:3] + PINK[0:3] + RED[1:2],
                           weights=(0.30, 0.24, 0.18, 0.14, 0.08, 0.06))[0]
        add(math.cos(ang) * rad, -2, math.sin(ang) * rad, sz, c,
            0.15 + (rad / (TR_R * 3.2)) * 0.65, 1.0)

    # ---- 地面星系漩涡浪环（波浪起伏的粒子带） ----
    for ring in range(RING_COUNT):
        base = TR_R * (0.50 + ring * 0.24)
        n = int(100 + ring * 26)
        app = 0.18 + (base / (TR_R * 3.6)) * 0.7
        for i in range(n):
            ang = i / n * 2 * math.pi + ring * 0.42
            # 多重波浪叠加 -> 图中那种翻涌的浪花轮廓
            wave = (1.0 + 0.10 * math.sin(3 * ang + ring * 1.7)
                    + 0.06 * math.sin(7 * ang - ring * 2.3)
                    + 0.05 * math.sin(11 * ang + ring * 0.9))
            rad = base * wave + random.gauss(0, 7.0)
            th2 = ang + random.gauss(0, 0.02)
            sz = random.choice([1.2, 1.6, 2.0])
            c = random.choices(WHITE[0:3] + [PINK[0], PINK[2]],
                               weights=(0.36, 0.28, 0.18, 0.10, 0.08))[0]
            add(math.cos(th2) * rad, -2, math.sin(th2) * rad, sz, c,
                app + random.uniform(-0.06, 0.06), 1.15)

    return pts


def make_glow(size=220):
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    c = size // 2
    for i in range(48, 0, -1):
        rad = int(c * i / 48.0)
        k = ((48 - i) / 48.0) ** 2.2
        pygame.draw.circle(surf, (int(120 * k * 0.8), int(190 * k * 0.75), int(255 * k * 0.85)), (c, c), rad)
    return surf


def make_sky(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(STARS):
        x, y = random.uniform(0, w), random.uniform(0, h * 0.92)
        roll = random.random()
        if roll < 0.06:                    # 大颗虚化光斑（bokeh）
            r, a = random.randint(3, 5), random.randint(120, 210)
        elif roll < 0.22:
            r, a = random.choice((2, 3)), random.randint(180, 255)
        else:
            r, a = random.choice((1, 1, 2)), random.randint(70, 200)
        surf.fill((226, 238, 255, a), (int(x), int(y), r, r))
    return surf


def make_snow(w, h):
    """雪花粒子: (x, y, 深度0.35~1, 摆动相位, 下落速度, 是否大雪花)"""
    flakes = []
    for _ in range(SNOW):
        z = random.uniform(0.35, 1.0)
        flakes.append([
            random.uniform(0, w),
            random.uniform(-h, h),
            z,
            random.uniform(0, 6.28),
            random.uniform(28, 55),          # 基础下落速度 px/s
            random.random() < 0.18,          # 少量大雪花（六芒样式）
        ])
    return flakes


def heart_outline_pts(n=64):
    """心形参数方程轮廓点集"""
    pts = []
    for i in range(n):
        th = i / float(n) * 2 * math.pi
        pts.append((16 * math.sin(th) ** 3,
                    13 * math.cos(th) - 5 * math.cos(2 * th)
                    - 2 * math.cos(3 * th) - math.cos(4 * th)))
    return pts


def fill_heart_points(n=190):
    """在心形内部随机撒点（射线法判定内部）：[(x, y, 闪烁相位)]"""
    outline = heart_outline_pts()
    xs = [p[0] for p in outline]
    ys = [p[1] for p in outline]
    pts = []
    while len(pts) < n:
        rx = random.uniform(min(xs), max(xs))
        ry = random.uniform(min(ys), max(ys))
        hits = 0
        for j in range(len(outline)):
            a, b = outline[j], outline[(j + 1) % len(outline)]
            if (a[1] > ry) != (b[1] > ry):
                if rx < a[0] + (ry - a[1]) / (b[1] - a[1] + 1e-9) * (b[0] - a[0]):
                    hits += 1
        if hits % 2 == 1:
            pts.append((rx, ry, random.uniform(0, 6.28)))
    return pts


# ---------------- 主程序 ----------------
def main():
    pygame.init()
    try:
        info = pygame.display.Info()
        desk_w, desk_h = info.current_w or BASE_W, info.current_h or BASE_H
    except Exception:
        desk_w, desk_h = BASE_W, BASE_H
    win_w = max(760, min(BASE_W, int(desk_w * 0.94)))
    win_h = max(520, min(BASE_H, int(desk_h * 0.88)))
    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    pygame.display.set_caption("粉色圣诞树 · 裙边闪光版")
    layout(win_w, win_h)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, max(20, int(30 * max(S, 0.8))))
    sky = make_sky(WIDTH, HEIGHT)
    glow = make_glow()
    snow = make_snow(WIDTH, HEIGHT)
    heart_fill = fill_heart_points(190)
    pts = build_points()
    layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    BUCKETS = 56
    buckets = [[] for _ in range(BUCKETS)]

    yaw, pitch, zoom = 0.0, -0.32, 1.0
    t = 0.0
    dragging = False
    is_full = False
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        t += dt
        yaw += dt * AUTO_SPIN * min(1.0, t / 2.0)
        if t < 3.0:
            pitch = -0.32 + 0.20 * (t / 3.0)

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            yaw -= dt * 2.2
        if keys[pygame.K_RIGHT]:
            yaw += dt * 2.2
        if keys[pygame.K_UP]:
            pitch = max(-0.8, pitch - dt * 1.4)
        if keys[pygame.K_DOWN]:
            pitch = min(0.8, pitch + dt * 1.4)
        if keys[pygame.K_PLUS] or keys[pygame.K_EQUALS]:
            zoom = min(1.9, zoom + dt * 0.9)
        if keys[pygame.K_MINUS]:
            zoom = max(0.6, zoom - dt * 0.9)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_q:
                    running = False
                elif event.key == pygame.K_F11:
                    is_full = not is_full
                    if is_full:
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
                    layout(*screen.get_size())
                    sky = make_sky(WIDTH, HEIGHT)
                    snow = make_snow(WIDTH, HEIGHT)
                    layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                elif event.key == pygame.K_r:
                    t = 0.0
                    yaw, pitch, zoom = 0.0, -0.32, 1.0
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    dragging = True
                elif event.button == 4:
                    zoom = min(1.9, zoom + 0.08)
                elif event.button == 5:
                    zoom = max(0.6, zoom - 0.08)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                yaw += event.rel[0] * 0.009
                pitch = max(-0.8, min(0.8, pitch + event.rel[1] * 0.008))
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((max(760, event.w), max(520, event.h)), pygame.RESIZABLE)
                layout(*screen.get_size())
                sky = make_sky(WIDTH, HEIGHT)
                snow = make_snow(WIDTH, HEIGHT)
                layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        screen.fill(BG)
        sky.set_alpha(int(255 * min(1.0, t / 0.9)))
        screen.blit(sky, (0, 0))

        cy_, sy_ = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cam_d = 2.6 * TR_H
        target_y = TR_H * 0.42
        kz = K * zoom

        def proj(x, y, z):
            x1 = x * cy_ + z * sy_
            z1 = -x * sy_ + z * cy_
            y2 = y * cp - z1 * sp
            z2 = y * sp + z1 * cp
            zc = cam_d + z2
            if zc < 40:
                return None
            s_ = cam_d / zc
            dep = 0.5 - z2 / (2.7 * TR_R)
            dep = 0.0 if dep < 0 else (1.0 if dep > 1 else dep)
            return CX + x1 * kz * s_, CY - (y2 - target_y) * kz * s_, s_, dep

        for b in buckets:
            b.clear()
        for (x, y, z, size, color, app, dur, r0, th0, spk) in pts:
            if t < app:
                continue
            u = (t - app) / dur
            if u >= 1.0:
                qx, qy, qz = x, y, z
                fresh = 1.0 - min(1.0, (t - app - dur) / 0.35)
            else:
                e = 1.0 - (1.0 - u) ** 2.4
                r_t = 20.0 + (r0 - 20.0) * e
                qy = -4.0 + (y + 4.0) * e
                th_t = th0 - (1.0 - e) * 2.0
                qx = math.cos(th_t) * r_t
                qz = math.sin(th_t) * r_t
                fresh = 1.0
            p = proj(qx, qy, qz)
            if p is None:
                continue
            px, py, s_, dep = p
            if T_IMPACT < t < T_IMPACT + 1.5:
                k = (t - T_IMPACT) * 620.0
                pulse = 1.3 * math.exp(-((k - (TR_H - y)) ** 2) / (2 * 68.0 ** 2))
            else:
                pulse = 0.0
            # 全局细碎闪烁 + 冲击波脉冲
            shimmer = 0.9 + 0.12 * math.sin(t * 2.2 + r0 * 0.031 + th0 * 2.7)
            bright = (0.42 + 0.85 * dep) * (1.0 + pulse) * shimmer
            c = (min(255, int((color[0] + 255 * fresh * 0.6) * bright)),
                 min(255, int((color[1] + 255 * fresh * 0.6) * bright)),
                 min(255, int((color[2] + 255 * fresh * 0.6) * bright)))
            dsize = max(1, int(round(size * (0.6 + 0.8 * dep) * s_)))
            # 四芒星闪光的臂长（随时间眨动）
            arm = 0
            if spk:
                twk = 0.55 + 0.45 * math.sin(t * 3.3 + spk)
                arm = max(2, int((3.5 + 4.5 * dep) * twk * s_ * 1.3))
            bi = int((1.0 - dep) * (BUCKETS - 1))
            bi = 0 if bi < 0 else (BUCKETS - 1 if bi >= BUCKETS else bi)
            buckets[bi].append((int(px), int(py), dsize, c, spk, arm))

        layer.fill((0, 0, 0, 0))
        for bkt in buckets:
            for px, py, dsize, c, spk, arm in bkt:
                if spk:
                    # 四芒星：中心亮点 + 横竖两条光芒
                    layer.fill(c, (px - arm, py, arm * 2 + 1, 1))
                    layer.fill(c, (px, py - arm, 1, arm * 2 + 1))
                    layer.fill((255, 255, 255), (px, py, 2, 2))
                else:
                    layer.fill(c, (px, py, dsize, dsize))

        tip_y = TR_H + 24
        tip_sx = CX
        tip_sy = CY - (tip_y * cp - target_y) * kz

        if T_METEOR < t < T_IMPACT:
            prog = (t - T_METEOR) / (T_IMPACT - T_METEOR)
            e = prog ** 1.35
            sx0, sy0 = CX - 0.58 * WIDTH, tip_sy - 0.10 * HEIGHT
            for j in range(48):
                ep = max(0.0, e - j * 0.011)
                mx = sx0 + (tip_sx - sx0) * ep
                my = sy0 + (tip_sy - sy0) * ep
                k = 1.0 - j / 48.0
                d = max(1, int(4.2 * k * (0.6 + 0.4 * prog)))
                layer.fill((int(180 * k), int(220 * k), int(255 * k)),
                           (int(mx), int(my), d, d))
            mx = sx0 + (tip_sx - sx0) * e
            my = sy0 + (tip_sy - sy0) * e
            layer.fill((235, 244, 255), (int(mx) - 3, int(my) - 3, 6, 6))

        if T_IMPACT < t < T_IMPACT + 1.25:
            k = (t - T_IMPACT) / 1.25
            rr = 60.0 + k * TR_R * 6.2
            fade = (1.0 - k) ** 1.8
            n = 200
            for i in range(n):
                a2 = i / n * math.pi * 2
                p = proj(math.cos(a2) * rr, -2, math.sin(a2) * rr)
                if p is None:
                    continue
                px, py, s_, dep = p
                d = max(1, int((2.6 - 1.4 * k) * s_))
                layer.fill((int(210 * fade), int(235 * fade), int(255 * fade)),
                           (int(px), int(py), d, d))

        if t >= T_IMPACT:
            prog = min(1.0, (t - T_IMPACT) / 0.45)
            e = 1.0 - (1.0 - prog) ** 3
            tw = 46.0 * (0.6 + 0.4 * e) * (1.0 + 0.06 * math.sin(t * 2.4))
            # 树顶：空心光粒子爱心（蓝色轮廓 + 白色高光粒）
            sc = tw / 42.0
            for i in range(HEART_PTS):
                fth = i / float(HEART_PTS) * 2 * math.pi
                hx = 16 * math.sin(fth) ** 3
                hy = 13 * math.cos(fth) - 5 * math.cos(2 * fth) \
                     - 2 * math.cos(3 * fth) - math.cos(4 * fth)
                jit = math.sin(t * 3.4 + i * 1.9) * 0.9
                bx2 = tip_sx + (hx + jit) * sc
                by2 = tip_sy - (hy + jit) * sc
                tk2 = 0.65 + 0.35 * math.sin(t * 4.2 + i * 2.1)
                if i % 5 == 0:
                    c2 = (int(255 * tk2), int(255 * tk2), int(255 * tk2))
                    d2 = 3
                else:
                    c2 = (int(150 * tk2), int(210 * tk2), int(255 * tk2))
                    d2 = 2
                layer.fill(c2, (int(bx2), int(by2), d2, d2))
            # 内部填充满：柔和的蓝白光粒铺满心形
            for (fx, fy, fph) in heart_fill:
                tk3 = 0.55 + 0.30 * math.sin(t * 2.8 + fph)
                c3 = (int(190 * tk3), int(230 * tk3), int(255 * tk3))
                layer.fill(c3, (int(tip_sx + fx * sc), int(tip_sy - fy * sc), 2, 2))
            # 内圈第二层，轮廓更厚实
            layer.fill((int(120 * tk2), int(175 * tk2), int(255 * tk2)),
                       (int(tip_sx + hx * 0.82 * sc), int(tip_sy - hy * 0.86 * sc), 2, 2))
        else:
            tw = 46.0 * (0.6 + 0.4 * min(1.0, max(0.0, (t - T_METEOR) / (T_IMPACT - T_METEOR))))

        # ---- 树旁光粒子爱心：粒子从树尖飞出，在树旁组成一颗大爱心 ----
        if t >= T_IMPACT + 0.7:
            pa = proj(TR_R * 1.55, TR_H * 0.52, 0.0)
            if pa:
                ax, ay, sa_, dep_a = pa
                hsize = 150.0 * kz * (0.75 + 0.25 * dep_a)
                sc_b = hsize / 42.0
                for i in range(BESIDE_HEART_PTS):
                    fth = i / float(BESIDE_HEART_PTS) * 2 * math.pi
                    hx = 16 * math.sin(fth) ** 3
                    hy = 13 * math.cos(fth) - 5 * math.cos(2 * fth) \
                         - 2 * math.cos(3 * fth) - math.cos(4 * fth)
                    tx = ax + hx * sc_b
                    ty = ay - hy * sc_b
                    t0 = T_IMPACT + 0.7 + i * 0.022
                    u = (t - t0) / 0.75
                    if u <= 0:
                        continue
                    if u < 1.0:
                        # 沿贝塞尔弧线从树尖飞向落点，带拖尾
                        ee = 1.0 - (1.0 - u) ** 2.2
                        cx2 = tip_sx + (tx - tip_sx) * 0.5
                        cy2 = min(tip_sy, ty) - 90.0
                        px2 = (1 - ee) ** 2 * tip_sx + 2 * (1 - ee) * ee * cx2 + ee ** 2 * tx
                        py2 = (1 - ee) ** 2 * tip_sy + 2 * (1 - ee) * ee * cy2 + ee ** 2 * ty
                        br = 1.0
                        ee2 = max(0.0, ee - 0.12)
                        px3 = (1 - ee2) ** 2 * tip_sx + 2 * (1 - ee2) * ee2 * cx2 + ee2 ** 2 * tx
                        py3 = (1 - ee2) ** 2 * tip_sy + 2 * (1 - ee2) * ee2 * cy2 + ee2 ** 2 * ty
                        layer.fill((int(150 * 0.5), int(210 * 0.5), int(255 * 0.5)),
                                   (int(px3), int(py3), 2, 2))
                    else:
                        # 到位后原地闪烁
                        px2, py2 = tx, ty
                        br = 0.55 + 0.45 * math.sin(t * 3.5 + i * 1.3)
                    if br < 0.12:
                        continue
                    if i % 5 == 0:
                        c2 = (int(255 * br), int(255 * br), int(255 * br))
                    else:
                        c2 = (int(150 * br), int(210 * br), int(255 * br))
                    # 线条浓厚：3x3 主粒子，到位后再补一圈内层粒子
                    layer.fill(c2, (int(px2) - 1, int(py2) - 1, 3, 3))
                    if u >= 1.0:
                        ix = ax + hx * 0.90 * sc_b
                        iy = ay - hy * 0.90 * sc_b
                        layer.fill(c2, (int(ix) - 1, int(iy) - 1, 2, 2))

        screen.blit(layer, (0, 0))
        small = pygame.transform.smoothscale(layer, (WIDTH // 5, HEIGHT // 5))
        screen.blit(pygame.transform.smoothscale(small, (WIDTH, HEIGHT)), (0, 0),
                    special_flags=pygame.BLEND_ADD)

        # ---- 飘雪 ----
        for fl in snow:
            fl[3] += dt * 1.7
            fl[1] += fl[4] * fl[2] * dt
            fl[0] += math.sin(fl[3]) * 14.0 * fl[2] * dt + 6.0 * fl[2] * dt
            if fl[1] > HEIGHT + 12:
                fl[1] = -12
                fl[0] = random.uniform(-30, WIDTH + 30)
            if fl[0] > WIDTH + 30:
                fl[0] = -30
        for fl in snow:
            sx, sy, z = fl[0], fl[1], fl[2]
            a = int(150 + 105 * z)
            r = 1 if z < 0.55 else (2 if z < 0.85 else 3)
            c = (min(255, int(215 + 40 * z)), min(255, int(235 * z + 40)), 255)
            if fl[5] and z > 0.6 and (t * 2.0 + sx * 0.05) % 2.0 < 1.2:
                # 大雪花：六芒样式
                arm = max(2, int(4.5 * z))
                for k6 in range(3):
                    ang6 = math.pi / 3 * k6 + 0.3
                    dx6 = math.cos(ang6) * arm
                    dy6 = math.sin(ang6) * arm
                    pygame.draw.line(screen, c, (sx - dx6, sy - dy6), (sx + dx6, sy + dy6), 1)
                screen.fill(c, (int(sx), int(sy), 2, 2))
            else:
                screen.fill(c, (int(sx), int(sy), r, r))

        # ---- 树底中心光源 ----
        base_py = CY + target_y * kz * cp
        flicker = 1.0 + 0.08 * math.sin(t * 2.7) + 0.05 * math.sin(t * 5.3)
        gw2 = max(60, int(240 * kz * flicker))
        g2 = pygame.transform.smoothscale(glow, (gw2, gw2))
        screen.blit(g2, (int(CX - gw2 / 2), int(base_py - gw2 * 0.34)),
                    special_flags=pygame.BLEND_ADD)

        if T_IMPACT <= t < T_IMPACT + 0.32:
            k = max(0.0, 1.0 - (t - T_IMPACT) / 0.32)
            flash = pygame.Surface((WIDTH, HEIGHT))
            flash.fill((225, 238, 255))
            flash.set_alpha(int(42 * k ** 2.6))
            screen.blit(flash, (0, 0))

        if T_METEOR < t < T_IMPACT:
            prog = (t - T_METEOR) / (T_IMPACT - T_METEOR)
            e2 = prog ** 1.35
            sx0, sy0 = CX - 0.58 * WIDTH, tip_sy - 0.10 * HEIGHT
            gx = sx0 + (tip_sx - sx0) * e2
            gy = sy0 + (tip_sy - sy0) * e2
            gw = max(14, int(150 * (0.4 + 0.6 * prog)))
            g = pygame.transform.smoothscale(glow, (gw, gw))
            screen.blit(g, (int(gx - gw / 2), int(gy - gw / 2)), special_flags=pygame.BLEND_ADD)
        elif t >= T_IMPACT:
            gw = max(10, int(tw * 3.0))
            g = pygame.transform.smoothscale(glow, (gw, gw))
            screen.blit(g, (int(tip_sx - gw / 2), int(tip_sy - gw / 2)),
                        special_flags=pygame.BLEND_ADD)

        pad = int(26 * max(S, 0.72))
        if t > T_IMPACT:
            txt = font.render("Merry Christmas", True, (225, 238, 255))
            txt.set_alpha(int(255 * min(1.0, (t - T_IMPACT + 0.3) / 0.9)))
            screen.blit(txt, (pad, pad))

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
