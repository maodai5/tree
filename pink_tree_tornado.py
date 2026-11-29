# -*- coding: utf-8 -*-
"""
圣诞树 · 粗螺旋光带版（pygame 粒子 3D）
运行: python pink_tree_tornado.py

效果: 一束光粒子从底部螺旋升起 -> 抵达树顶后散开 -> 以爆点为起点自顶向下凝聚成形
      粗壮发光的螺旋光带盘绕锥形树身，内部有树干与分叉枝条骨架，外层稀疏裙边可透视
      树顶爱心亮起 -> 光粒子飞出在树旁画出一颗大爱心，雪花飘落，地面星环扩散
操作: 启动即全屏，F11 切换窗口模式
      鼠标拖拽旋转 / 滚轮缩放 / 方向键旋转俯仰 / +- 缩放
      R 重播开场  Q 或 ESC 退出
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
TURNS = 4.6         # 螺旋光带圈数（带子加粗后圈数略减）
RIBBONS = 2         # 螺旋光带条数
BAND_HALF = 14.0    # 光带半宽（越大火带越粗）
SPIRAL_DOTS = 5200  # 螺旋光带粒子总数
CORE_FILL = 700     # 内芯空气感填充粒子
TIERS = 7           # 外层裙边层数
TIER_DOTS_OUT = 320 # 每层外层裙边粒子数（稀疏可透视）
TIP_DOTS = 400      # 顶部收尖粒子
TRUNK_DOTS = 520    # 内部树干粒子
BRANCH_LEV = 8      # 内部枝条的层数
BRANCH_PER = 5      # 每层枝条数
SPARKLE_P = 0.045   # 粒子成为四芒星闪光的概率
GROUND_DOTS = 2200  # 地面星尘
RING_COUNT = 12     # 地面星环圈数
STARS = 520         # 背景星星
SNOW = 260          # 飘落雪花数量
HEART_PTS = 36      # 树顶空心爱心的轮廓粒子数
BESIDE_HEART_PTS = 84   # 树旁大爱心的轮廓粒子数
AUTO_SPIN = 0.55    # 自动旋转角速度 rad/s，改 0 就纯手动
BEAM_TURNS = 3.2    # 开场光束上升时盘绕的圈数
BEAM_TRAIL = 120    # 光束拖尾采样数

# 开场时间轴 (秒)，改这些就能调节奏
T_BEAM = 0.40       # 光束开始从底部升起
BEAM_DUR = 2.0      # 光束抵达树顶所需时间
T_BURST = T_BEAM + BEAM_DUR   # 抵达顶部后散开
T_FORM = T_BURST + 0.08       # 树开始自底向上凝聚成形
T_HEART = T_BURST + 1.45      # 树顶爱心亮起

WHITE = [
    (222, 240, 255),
    (195, 224, 255),
    (168, 206, 255),
    (142, 188, 250),
    (122, 170, 242),
]
PINK = [
    (148, 206, 255),
    (112, 183, 255),
    (82, 156, 245),
    (56, 128, 230),
    (38, 98, 205),
]
RED = [
    (250, 232, 160),
    (248, 214, 105),
    (240, 194, 70),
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

    # ---- 粗壮的螺旋光带（带芯亮白、带身浅蓝、带缘深蓝） ----
    for s in range(RIBBONS):
        phase = s * 2 * math.pi / RIBBONS
        for _ in range(SPIRAL_DOTS // RIBBONS):
            f = random.random()                       # 0=树底 -> 1=树顶
            u = random.uniform(-1.0, 1.0)             # 带内横向位置 -1..1
            u2 = u * (1.0 - 0.30 * f)                 # 顶部带宽略收窄
            th = f * TURNS * 2 * math.pi + phase + u2 * 0.05
            r = TR_R * pow(1.0 - f, 1.05) * (1.0 + 0.06 * random.gauss(0, 1.0))
            y = f * TR_H + u2 * BAND_HALF + random.gauss(0, 2.5)
            y = max(0.0, y)
            sz = random.choice([1.5, 1.8, 2.1, 2.5])
            au = abs(u)
            if au < 0.30:                             # 带芯：最亮
                c = random.choices(WHITE[0:2], weights=(0.62, 0.38))[0]
            elif au < 0.70:                           # 带身：浅蓝过渡
                c = random.choices(WHITE[2:3] + PINK[0:2], weights=(0.45, 0.35, 0.20))[0]
            else:                                     # 带缘：深蓝 + 少量金色星点
                c = random.choices(PINK[2:4] + RED[1:2], weights=(0.66, 0.28, 0.06))[0]
            spk = random.uniform(0, 6.28) if random.random() < SPARKLE_P else 0
            add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
                T_FORM + (1.0 - f) * 0.55 + random.uniform(0.0, 0.12),
                0.5 * random.uniform(0.85, 1.2), spk)

    # ---- 内芯空气感填充（让光带看起来更饱满） ----
    for _ in range(CORE_FILL):
        f = random.random() ** 0.9
        base_r = TR_R * pow(1.0 - f, 1.02)
        r = base_r * random.uniform(0.12, 0.75)
        th = random.uniform(0, 2 * math.pi)
        sz = random.choice([1.0, 1.2, 1.4])
        c = random.choices(WHITE[2:4] + [PINK[2]], weights=(0.5, 0.3, 0.2))[0]
        add(math.cos(th) * r, f * TR_H * 0.97, math.sin(th) * r, sz, c,
            T_FORM + (1.0 - f) * 0.55 + random.uniform(0.0, 0.2),
            0.5 * random.uniform(0.85, 1.2))

    # ---- 内部树干（中心立柱，底部粗顶部细） ----
    for _ in range(TRUNK_DOTS):
        f = random.random()
        y = f * TR_H * 0.60
        r = (9.0 - 5.0 * f) * random.uniform(0.55, 1.0) + random.gauss(0, 1.5)
        th = random.uniform(0, 2 * math.pi)
        sz = random.choice([1.0, 1.2, 1.5])
        c = random.choices(PINK[3:5] + WHITE[3:4], weights=(0.42, 0.34, 0.24))[0]
        add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
            T_FORM + (1.0 - f) * 0.40 + random.uniform(0.0, 0.15),
            0.5 * random.uniform(0.85, 1.2))

    # ---- 内部枝条（从树干伸向锥面、微微下垂的分叉骨架） ----
    for lv in range(BRANCH_LEV):
        f0 = 0.06 + 0.86 * lv / float(BRANCH_LEV - 1)
        y0 = f0 * TR_H
        r0 = TR_R * pow(1.0 - f0, 1.05)
        base_ang = lv * 0.9                        # 层与层交错
        for b in range(BRANCH_PER):
            ang = base_ang + b * 2 * math.pi / BRANCH_PER + random.gauss(0, 0.07)
            seg = int(30 + r0 * 0.10)              # 底层枝条更长、粒子更多
            for k in range(seg):
                s = k / float(max(1, seg - 1))
                r = r0 * 0.18 + (r0 * 0.80) * s ** 0.9 + random.gauss(0, 2.2)
                y = y0 - 15.0 * s ** 1.6 + random.gauss(0, 2.4)   # 枝条微微下垂
                th = ang + random.gauss(0, 0.03) + 0.10 * s        # 梢端略弯
                sz = 1.0 if s < 0.82 else 1.3
                if s > 0.88:                       # 枝梢带一点亮色
                    c = random.choices(WHITE[3:4] + [PINK[2]], weights=(0.5, 0.5))[0]
                else:                              # 枝身深蓝暗色
                    c = random.choices(PINK[3:5], weights=(0.62, 0.38))[0]
                spk = random.uniform(0, 6.28) if random.random() < SPARKLE_P * 0.4 else 0
                add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
                    T_FORM + (1.0 - f0) * 0.55 + s * 0.16 + random.uniform(0.0, 0.1),
                    0.5 * random.uniform(0.85, 1.2), spk)

    # ---- 外层：稀疏裙边分层（可透视看到内部螺旋光带） ----
    for ti in range(TIERS):
        f_rim = ti / float(TIERS)
        rim_r = TR_R * pow(1.0 - f_rim, 1.02) * 1.06   # 裙边略大于内芯锥面
        rim_y = TR_H * f_rim
        att_y = TR_H * (ti + 0.62) / float(TIERS)
        att_r = rim_r * 0.45
        f_mid = (f_rim + (ti + 0.62) / float(TIERS)) * 0.5
        for _ in range(TIER_DOTS_OUT):
            u = random.random() ** 0.5
            e = u ** 1.35
            r = att_r + (rim_r - att_r) * e + random.gauss(0, 4.0)
            y = att_y - (att_y - rim_y) * (u ** 0.85) - 6.0 * u ** 3 + random.gauss(0, 3.5)
            th = random.uniform(0, 2 * math.pi)
            sz = random.choice([1.0, 1.2, 1.5])        # 外层粒子小一号、偏暗
            if u > 0.7:                                # 裙边外缘淡淡高光
                c = random.choices(WHITE[2:3] + [PINK[1]], weights=(0.55, 0.45))[0]
            else:                                      # 内侧深蓝，不抢光带戏
                c = random.choices(PINK[2:4], weights=(0.6, 0.4))[0]
            spk = random.uniform(0, 6.28) if random.random() < SPARKLE_P * 0.5 else 0
            add(math.cos(th) * r, y, math.sin(th) * r, sz, c,
                T_FORM + (1.0 - f_mid) * 0.55 + random.uniform(0.0, 0.15),
                0.5 * random.uniform(0.85, 1.2), spk)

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
            T_FORM + random.uniform(0.0, 0.10),
            0.5 * random.uniform(0.85, 1.2), spk)

    # ---- 地面星尘（光束散开后自内向外荡开） ----
    for _ in range(GROUND_DOTS):
        ang = random.uniform(0, 2 * math.pi)
        rad = (random.random() ** 0.55) * TR_R * 3.2
        sz = random.choice([1.2, 1.6])
        c = random.choices(WHITE[1:3] + PINK[0:3] + RED[1:2],
                           weights=(0.30, 0.24, 0.18, 0.14, 0.08, 0.06))[0]
        add(math.cos(ang) * rad, -2, math.sin(ang) * rad, sz, c,
            T_BURST + (rad / (TR_R * 3.2)) * 0.55, 0.9)

    # ---- 地面星环（多重波浪叠加的浪花轮廓，随冲击自内向外展开） ----
    for ring in range(RING_COUNT):
        base = TR_R * (0.50 + ring * 0.24)
        n = int(100 + ring * 26)
        app = T_BURST + (base / (TR_R * 3.6)) * 0.6
        for i in range(n):
            ang = i / n * 2 * math.pi + ring * 0.42
            wave = (1.0 + 0.10 * math.sin(3 * ang + ring * 1.7)
                    + 0.06 * math.sin(7 * ang - ring * 2.3)
                    + 0.05 * math.sin(11 * ang + ring * 0.9))
            rad = base * wave + random.gauss(0, 7.0)
            th2 = ang + random.gauss(0, 0.02)
            sz = random.choice([1.2, 1.6, 2.0])
            c = random.choices(WHITE[0:3] + [PINK[0], PINK[2]],
                               weights=(0.36, 0.28, 0.18, 0.10, 0.08))[0]
            add(math.cos(th2) * rad, -2, math.sin(th2) * rad, sz, c,
                app + random.uniform(-0.05, 0.05), 0.9)

    return pts


def make_burst(n=170):
    """树顶散开粒子的方向与速度: [(dx, dy, dz, speed)]，偏向上方扩散"""
    ds = []
    for _ in range(n):
        th = random.uniform(0, 2 * math.pi)
        ph = math.acos(random.uniform(-0.55, 1.0))
        sp = random.uniform(120, 340)
        ds.append((math.sin(ph) * math.cos(th), math.cos(ph),
                   math.sin(ph) * math.sin(th), sp))
    return ds


def make_glow(size=220, tint=(120, 190, 255)):
    surf = pygame.Surface((size, size))
    surf.fill((0, 0, 0))
    c = size // 2
    for i in range(48, 0, -1):
        rad = int(c * i / 48.0)
        k = ((48 - i) / 48.0) ** 2.2
        pygame.draw.circle(surf, (int(tint[0] * k * 0.8), int(tint[1] * k * 0.75), int(tint[2] * k * 0.85)), (c, c), rad)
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
        surf.fill((204, 226, 255, a), (int(x), int(y), r, r))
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


def star_outline_pts(n=130, inner=0.42):
    """五角星轮廓点集（顶点朝上）：[(x, y)]，单位坐标，y 向上"""
    verts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        r = 1.0 if i % 2 == 0 else inner
        verts.append((math.cos(ang) * r, math.sin(ang) * r))
    per = max(2, n // 10)
    pts = []
    for i in range(10):
        ax, ay = verts[i]
        bx, by = verts[(i + 1) % 10]
        for k in range(per):
            f = k / float(per)
            pts.append((ax + (bx - ax) * f, ay + (by - ay) * f))
    return pts


def fill_star_points(n=150, inner=0.42):
    """在五角星内部随机撒点（射线法判定内部）：[(x, y, 闪烁相位)]，单位坐标"""
    verts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        r = 1.0 if i % 2 == 0 else inner
        verts.append((math.cos(ang) * r, math.sin(ang) * r))
    xs = [p[0] for p in verts]
    ys = [p[1] for p in verts]
    pts = []
    while len(pts) < n:
        rx = random.uniform(min(xs), max(xs))
        ry = random.uniform(min(ys), max(ys))
        hits = 0
        for j in range(len(verts)):
            a, b = verts[j], verts[(j + 1) % len(verts)]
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
    is_full = True                                   # 启动即全屏
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("圣诞树 · 粗螺旋光带版")
    layout(*screen.get_size())                       # 按全屏实际分辨率布局，铺满整个屏幕
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, max(20, int(30 * max(S, 0.8))))
    sky = make_sky(WIDTH, HEIGHT)
    glow = make_glow()
    glow_y = make_glow(tint=(255, 205, 60))          # 树顶星星用的黄色光晕
    snow = make_snow(WIDTH, HEIGHT)
    star_out = star_outline_pts(130)
    star_fill = fill_star_points(150)
    pts = build_points()
    burst = make_burst()
    layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    BUCKETS = 56
    buckets = [[] for _ in range(BUCKETS)]

    yaw, pitch, zoom = 0.0, -0.32, 1.0
    t = 0.0
    dragging = False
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
                # 凝聚成形：从轴心快速展开到落位
                e = 1.0 - (1.0 - u) ** 2.4
                r_t = 20.0 + (r0 - 20.0) * e
                qy = -4.0 + (y + 4.0) * e
                th_t = th0 - (1.0 - e) * 1.2
                qx = math.cos(th_t) * r_t
                qz = math.sin(th_t) * r_t
                fresh = 1.0
            p = proj(qx, qy, qz)
            if p is None:
                continue
            px, py, s_, dep = p
            if T_BURST < t < T_BURST + 1.5:
                k = (t - T_BURST) * 620.0
                pulse = 1.3 * math.exp(-((k - (TR_H - y)) ** 2) / (2 * 68.0 ** 2))
            else:
                pulse = 0.0
            # 全局细碎闪烁 + 冲击脉冲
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

        # ---- 开场：一束光粒子从底部螺旋升起 ----
        head_gx = head_gy = None
        if T_BEAM < t < T_BURST:
            tau = t - T_BEAM
            for j in range(BEAM_TRAIL):
                tj = tau - j * 0.016
                if tj <= 0:
                    continue
                fh = min(1.0, tj / BEAM_DUR)
                e = fh ** 0.92                      # 稍微加速上升
                y_b = e * (TR_H * 1.04)
                ang_b = e * BEAM_TURNS * 2 * math.pi
                r_b = max(8.0, TR_R * pow(max(0.0, 1.0 - y_b / TR_H), 1.05) * 1.10 + 4.0)
                # 拖尾颗粒微散，带出粒束质感
                jit = math.sin(tj * 47.0 + j * 2.7) * 2.2
                bx = math.cos(ang_b) * (r_b + jit)
                bz = math.sin(ang_b) * (r_b + jit)
                p = proj(bx, y_b + jit, bz)
                if p is None:
                    continue
                px, py, s_, dep = p
                k = max(0.0, 1.0 - j / float(BEAM_TRAIL)) ** 1.35
                d = max(1, int((2.2 + 2.4 * (1.0 - j / float(BEAM_TRAIL))) * s_))
                layer.fill((int(205 * k), int(236 * k), int(255 * k)),
                           (int(px), int(py), d, d))
            # 头部亮核
            fh = min(1.0, tau / BEAM_DUR)
            e = fh ** 0.92
            y_b = e * (TR_H * 1.04)
            ang_b = e * BEAM_TURNS * 2 * math.pi
            r_b = max(8.0, TR_R * pow(max(0.0, 1.0 - y_b / TR_H), 1.05) * 1.10 + 4.0)
            p = proj(math.cos(ang_b) * r_b, y_b, math.sin(ang_b) * r_b)
            if p:
                px, py, s_, dep = p
                layer.fill((240, 248, 255), (int(px) - 3, int(py) - 3, 7, 7))
                head_gx, head_gy = px, py

        # ---- 抵达树顶后散开 ----
        if T_BURST <= t < T_BURST + 1.3:
            tb = t - T_BURST
            fade = (1.0 - tb / 1.3) ** 1.6
            for (dx, dy, dz, spd) in burst:
                rr = spd * tb
                p = proj(dx * rr, TR_H * 1.04 + dy * rr, dz * rr)
                if p is None:
                    continue
                px, py, s_, dep = p
                d = max(1, int(2.5 * fade * s_))
                layer.fill((int(205 * fade), int(236 * fade), int(255 * fade)),
                           (int(px), int(py), d, d))

        # ---- 树顶散开时的地面冲击波 ----
        if T_BURST < t < T_BURST + 1.25:
            k = (t - T_BURST) / 1.25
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

        # ---- 树顶爱心 ----
        if t >= T_HEART:
            prog = min(1.0, (t - T_HEART) / 0.45)
            e = 1.0 - (1.0 - prog) ** 3
            tw = 23.0 * (0.6 + 0.4 * e) * (1.0 + 0.05 * math.sin(t * 2.4))
            # 树顶：金色粒子画的大五角星（双层勾线 + 闪烁）
            R_s = tw * (0.6 + 0.4 * e)
            cy_s = tip_sy - 8.0
            for i, (vx, vy) in enumerate(star_out):
                jit = math.sin(t * 3.4 + i * 1.9) * 1.2
                bx2 = tip_sx + (vx + jit * 0.08) * R_s
                by2 = cy_s - (vy + jit * 0.08) * R_s
                tk2 = 0.72 + 0.28 * math.sin(t * 4.2 + i * 2.1)
                if i % 9 == 0:                       # 少量亮金高光粒
                    c2 = (int(255 * tk2), int(248 * tk2), int(200 * tk2))
                    d2 = 3
                else:                                # 主金色（提亮）
                    c2 = (int(255 * tk2), int(218 * tk2), int(70 * tk2))
                    d2 = 2
                layer.fill(c2, (int(bx2), int(by2), d2, d2))
                # 内圈第二层，星形线条更厚实
                ix2 = tip_sx + vx * 0.88 * R_s
                iy2 = cy_s - vy * 0.88 * R_s
                layer.fill((int(255 * tk2), int(195 * tk2), int(55 * tk2)),
                           (int(ix2), int(iy2), 2, 2))
            # 内部填充满：高亮金色光粒铺满星形（亮到发光）
            for (fx, fy, fph) in star_fill:
                jit2 = math.sin(t * 3.0 + fph) * 0.8
                tk3 = 0.80 + 0.20 * math.sin(t * 2.8 + fph)
                if fph < 1.2:                        # 约两成接近白热的亮粒
                    c3 = (int(255 * tk3), int(248 * tk3), int(200 * tk3))
                else:                                # 其余亮金
                    c3 = (int(255 * tk3), int(224 * tk3), int(85 * tk3))
                layer.fill(c3,
                           (int(tip_sx + (fx + jit2 * 0.08) * R_s),
                            int(cy_s - (fy + jit2 * 0.08) * R_s), 2, 2))
            # 星心亮核：一团白热光，让整颗星看起来在发光
            ck = 0.85 + 0.15 * math.sin(t * 3.6)
            layer.fill((int(255 * ck), int(252 * ck), int(235 * ck)),
                       (int(tip_sx) - 2, int(cy_s) - 2, 4, 4))
        else:
            tw = 23.0 * (0.6 + 0.4 * min(1.0, max(0.0, (t - T_BURST) / (T_HEART - T_BURST))))

        # ---- 树旁光粒子爱心：粒子从树尖飞出，在树旁组成一颗大爱心 ----
        if t >= T_HEART + 0.7:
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
                    t0 = T_HEART + 0.7 + i * 0.022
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
            c = (min(255, int(185 + 45 * z)), min(255, int(220 * z + 55)), 255)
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

        # ---- 散开瞬间的白光一闪 ----
        if T_BURST <= t < T_BURST + 0.32:
            k = max(0.0, 1.0 - (t - T_BURST) / 0.32)
            flash = pygame.Surface((WIDTH, HEIGHT))
            flash.fill((225, 238, 255))
            flash.set_alpha(int(42 * k ** 2.6))
            screen.blit(flash, (0, 0))

        # ---- 光束头部 / 树顶尖的光晕 ----
        if T_BEAM < t < T_BURST and head_gx is not None:
            prog = (t - T_BEAM) / BEAM_DUR
            gw = max(14, int(130 * (0.45 + 0.55 * prog)))
            g = pygame.transform.smoothscale(glow, (gw, gw))
            screen.blit(g, (int(head_gx - gw / 2), int(head_gy - gw / 2)),
                        special_flags=pygame.BLEND_ADD)
        elif T_BURST <= t < T_BURST + 0.6:
            gw = int(180 * (1.0 - (t - T_BURST) / 0.6) + 40)
            g = pygame.transform.smoothscale(glow, (gw, gw))
            screen.blit(g, (int(tip_sx - gw / 2), int(tip_sy - gw / 2)),
                        special_flags=pygame.BLEND_ADD)
        elif t >= T_HEART:
            gw = max(10, int(tw * 1.1))
            g = pygame.transform.smoothscale(glow_y, (gw, gw))
            g.set_alpha(120)
            screen.blit(g, (int(tip_sx - gw / 2), int(cy_s - gw / 2)),
                        special_flags=pygame.BLEND_ADD)

        pad = int(26 * max(S, 0.72))
        if t > T_HEART:
            txt = font.render("Merry Christmas", True, (225, 238, 255))
            txt.set_alpha(int(255 * min(1.0, (t - T_HEART + 0.3) / 0.9)))
            screen.blit(txt, (pad, pad))

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
