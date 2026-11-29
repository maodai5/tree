# -*- coding: utf-8 -*-
"""
粉色圣诞树 · 龙卷开场（pygame 粒子 3D）
运行: python pink_tree_tornado.py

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
BG = (9, 2, 6)
TURNS = 5.4         # 螺旋圈数
STRANDS = 3
STRAND_DOTS = 640
TIERS = 7           # 树的层数（像一层层的裙边）
FUZZ_DOTS = 4000    # 树身浮尘
GROUND_DOTS = 2200  # 地面星尘
RING_COUNT = 16     # 地面同心圆圈数
STARS = 210         # 背景星星
AUTO_SPIN = 1       # 自动旋转，改 0 就纯手动

# 开场时间轴 (秒)，改这些就能调节奏
T_VORTEX = 0.45     # 龙卷开始凝聚
VORTEX_DUR = 1.75   # 每个粒子从地面螺旋升到落点所需时间
T_METEOR = 2.3      # 流星开始坠落的时刻
T_IMPACT = 3.5      # 砸中树尖的时刻（冲击波、白光、光晕都从这里开始）

WHITE = [
    (255, 230, 240),
    (255, 205, 225),
    (255, 175, 205),
    (255, 145, 185),
    (245, 115, 165),
]
PINK = [
    (255, 180, 210),
    (255, 150, 190),
    (255, 120, 170),
    (235, 90, 145),
    (215, 60, 120),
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
    """(x, y, z, 尺寸, 颜色, 出现时刻, 时长, 半径, 角度) —— y 向上，树底 y=0，地面 y=-2"""
    pts = []

    def add(x, y, z, size, color, app, dur):
        pts.append((x, y, z, size, color, app, dur, math.hypot(x, z), math.atan2(z, x)))

    # 螺旋光带
    for sd in range(STRANDS):
        ao = sd * 2 * math.pi / STRANDS
        for i in range(STRAND_DOTS):
            f = i / float(STRAND_DOTS - 1)
            base_r = TR_R * pow(1.0 - f, 1.05)
            scallop = 1.0 + 0.14 * math.sin(f * TURNS * TIERS * 0.9)
            r = base_r * scallop
            th = f * TURNS * 2 * math.pi + ao
            app = T_VORTEX + random.uniform(0.0, 0.55)
            dur = VORTEX_DUR * random.uniform(0.85, 1.15)
            sz = random.choice([1.3, 1.7, 2.1])
            c = random.choices(WHITE[0:3], weights=(0.42, 0.34, 0.24))[0]
            add(math.cos(th) * r, f * TR_H, math.sin(th) * r, sz, c, app, dur)
            sz2 = random.choice([1.2, 1.5, 1.9])
            c2 = random.choices(WHITE[1:4], weights=(0.4, 0.36, 0.24))[0]
            add(math.cos(th) * r * 0.9, f * TR_H, math.sin(th) * r * 0.9, sz2, c2, app, dur)

    # 树身浮尘
    for _ in range(FUZZ_DOTS):
        f = random.random() ** 0.8
        base_r = TR_R * pow(1.0 - f, 1.05)
        r = base_r * random.uniform(0.55, 1.02)
        th = random.uniform(0, 2 * math.pi)
        sz = random.choice([1.2, 1.6])
        c = random.choices(WHITE[1:4], weights=(0.4, 0.38, 0.22))[0]
        add(math.cos(th) * r, f * TR_H, math.sin(th) * r, sz, c,
            T_VORTEX + random.uniform(0.0, 0.7), VORTEX_DUR * random.uniform(0.85, 1.2))

    # 地面粉色星尘
    for _ in range(GROUND_DOTS):
        ang = random.uniform(0, 2 * math.pi)
        rad = (random.random() ** 0.45) * TR_R * 3.6
        sz = random.choice([1.2, 1.6])
        c = random.choices(PINK, weights=(0.3, 0.3, 0.2, 0.12, 0.08))[0]
        add(math.cos(ang) * rad, -2, math.sin(ang) * rad, sz, c,
            0.15 + (rad / (TR_R * 3.6)) * 0.65, 1.0)

    # 地面同心星环
    for ring in range(RING_COUNT):
        rad = TR_R * (0.55 + ring * 0.21)
        n = int(110 + ring * 34)
        app = 0.18 + (rad / (TR_R * 3.6)) * 0.7
        for i in range(n):
            ang = i / n * 2 * math.pi + ring * 0.42
            jit = random.uniform(-1.5, 1.5)
            sz = random.choice([1.2, 1.6])
            c = random.choices(PINK[0:4], weights=(0.32, 0.3, 0.24, 0.14))[0]
            add(math.cos(ang) * (rad + jit), -2, math.sin(ang) * (rad + jit), sz, c,
                app + random.uniform(-0.06, 0.06), 1.15)

    return pts


def build_star_shape():
    outer, inner = 1.0, 0.42
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = outer if i % 2 == 0 else inner
        pts.append((math.cos(ang) * r, math.sin(ang) * r))
    dense = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        for k in range(9):
            t = k / 9.0
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    filled = []
    while len(filled) < 260:
        rx, ry = random.uniform(-0.95, 0.95), random.uniform(-0.95, 0.95)
        hits = 0
        for j in range(len(pts)):
            a, b = pts[j], pts[(j + 1) % len(pts)]
            if (a[1] > ry) != (b[1] > ry):
                if rx < a[0] + (ry - a[1]) / (b[1] - a[1] + 1e-9) * (b[0] - a[0]):
                    hits += 1
        if hits % 2 == 1:
            filled.append((rx, ry))
    return dense + filled


def make_glow(size=220):
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    c = size // 2
    for i in range(48, 0, -1):
        rad = int(c * i / 48.0)
        k = ((48 - i) / 48.0) ** 2.2
        pygame.draw.circle(surf, (int(255 * k * 0.7), int(160 * k * 0.6), int(210 * k * 0.6)), (c, c), rad)
    return surf


def make_sky(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range(STARS):
        x, y = random.uniform(0, w), random.uniform(0, h * 0.92)
        if random.random() < 0.14:
            r, a = random.choice((2, 3)), random.randint(180, 255)
        else:
            r, a = random.choice((1, 1, 2)), random.randint(60, 190)
        surf.fill((255, 220, 240, a), (int(x), int(y), r, r))
    return surf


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
    pygame.display.set_caption("粉色圣诞树 · 龙卷开场")
    layout(win_w, win_h)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, max(20, int(30 * max(S, 0.8))))
    sky = make_sky(WIDTH, HEIGHT)
    glow = make_glow()
    pts = build_points()
    star = build_star_shape()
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
        for (x, y, z, size, color, app, dur, r0, th0) in pts:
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
            bright = (0.42 + 0.85 * dep) * (1.0 + pulse)
            c = (min(255, int((color[0] + 255 * fresh * 0.6) * bright)),
                 min(255, int((color[1] + 255 * fresh * 0.6) * bright)),
                 min(255, int((color[2] + 255 * fresh * 0.6) * bright)))
            dsize = max(1, int(round(size * (0.6 + 0.8 * dep) * s_)))
            bi = int((1.0 - dep) * (BUCKETS - 1))
            bi = 0 if bi < 0 else (BUCKETS - 1 if bi >= BUCKETS else bi)
            buckets[bi].append((int(px), int(py), dsize, c))

        layer.fill((0, 0, 0, 0))
        for bkt in buckets:
            for px, py, dsize, c in bkt:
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
                layer.fill((int(255 * k), int(180 * k), int(220 * k)),
                           (int(mx), int(my), d, d))
            mx = sx0 + (tip_sx - sx0) * e
            my = sy0 + (tip_sy - sy0) * e
            layer.fill((255, 230, 245), (int(mx) - 3, int(my) - 3, 6, 6))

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
                layer.fill((int(255 * fade), int(170 * fade), int(210 * fade)),
                           (int(px), int(py), d, d))

        if t >= T_IMPACT:
            prog = min(1.0, (t - T_IMPACT) / 0.45)
            e = 1.0 - (1.0 - prog) ** 3
            tw = 40.0 * (0.65 + 0.35 * e) * (1.0 + 0.05 * math.sin(t * 1.8))
            for hx, hy in star:
                layer.fill((255, 255, 255),
                           (int(tip_sx + hx * tw), int(tip_sy - hy * tw), 2, 2))
        else:
            tw = 40.0 * (0.65 + 0.35 * min(1.0, max(0.0, (t - T_METEOR) / (T_IMPACT - T_METEOR))))

        screen.blit(layer, (0, 0))
        small = pygame.transform.smoothscale(layer, (WIDTH // 6, HEIGHT // 6))
        screen.blit(pygame.transform.smoothscale(small, (WIDTH, HEIGHT)), (0, 0),
                    special_flags=pygame.BLEND_ADD)

        if T_IMPACT <= t < T_IMPACT + 0.32:
            k = max(0.0, 1.0 - (t - T_IMPACT) / 0.32)
            flash = pygame.Surface((WIDTH, HEIGHT))
            flash.fill((255, 235, 245))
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
            gw = max(10, int(tw * 4.4))
            g = pygame.transform.smoothscale(glow, (gw, gw))
            screen.blit(g, (int(tip_sx - gw / 2), int(tip_sy - gw / 2)),
                        special_flags=pygame.BLEND_ADD)

        pad = int(26 * max(S, 0.72))
        if t > T_IMPACT:
            txt = font.render("Merry Christmas", True, (255, 225, 240))
            txt.set_alpha(int(255 * min(1.0, (t - T_IMPACT + 0.3) / 0.9)))
            screen.blit(txt, (pad, pad))

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
