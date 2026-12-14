# -*- coding: utf-8 -*-
"""Small action-camera Bluetooth remote shell for AC6321A.

Face layout matches a pocket remote: screen on top, three round keys,
USB-C centered on the bottom edge. Units are millimeters.
"""

from __future__ import annotations

from pathlib import Path

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Plane,
    Pos,
    RectangleRounded,
    export_step,
    export_stl,
    extrude,
    loft,
)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
STAGE = Path(r"C:\Users\Public\ac6321a-stage")

BOARD_W, BOARD_H, BOARD_R = 46.0, 56.0, 2.5
BOARD_T = 1.6
OW, OH = 52.0, 62.0
WALL = 1.9
OR = 10.0
IR = OR - WALL
IW, IH = OW - 2 * WALL, OH - 2 * WALL

T = 12.6
FLOOR = 1.5
PCB_BOTTOM = 4.8
PCB_TOP = 6.4
BACK_TOP = 10.4
FRONT_Z = 10.75

SCREEN = (24.0, 37.5)
GLASS_W, GLASS_H = 31.0, 17.6
RECESS = (34.0, 20.0)
WINDOW = (23.6, 13.4)
POCKET = (31.8, 18.4)
BUTTONS = ((12.0, 15.5), (24.0, 15.5), (36.0, 15.5))
SIDE_R, MID_R = 4.15, 5.25
WELL_R = (5.05, 6.15, 5.05)
HOLE_R = 2.15
SCREWS = ((3.8, 4.2), (42.2, 4.2), (3.8, 43.0), (41.5, 27.0))
ANT = (32.0, 49.0, 46.0, 56.0)  # x0, y0, x1, y1
FPC = (24.0, 26.0)
PINS = ((11.0, 37.5), (37.0, 37.5))


def vol(part) -> float:
    return float(part.volume)


def sx(x: float) -> float:
    return x - BOARD_W / 2


def sy(y: float) -> float:
    return y - BOARD_H / 2


def rounded_solid(w, h, r, z0, height):
    with BuildPart() as part:
        with BuildSketch(Plane.XY.offset(z0)):
            RectangleRounded(w, h, r)
        extrude(amount=height)
    return part.part


def z_tube(radius, z0, height, x, y):
    with BuildPart() as part:
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius)
        extrude(amount=height)
    return Pos(x, y, 0) * part.part


def box_at(cx, cy, cz, lx, ly, lz):
    return Pos(cx, cy, cz) * Box(lx, ly, lz)


def cut_checked(part, tool, name, minimum):
    before = vol(part)
    trial = part - tool
    delta = before - vol(trial)
    print(f"  cut {name}: {delta:.1f} mm^3")
    if delta < minimum:
        raise RuntimeError(f"{name} missed the solid ({delta:.1f})")
    return trial


def make_back():
    print("back")
    part = rounded_solid(OW, OH, OR, 0, BACK_TOP)
    part = part - rounded_solid(IW, IH, IR, FLOOR, BACK_TOP - FLOOR + 0.4)
    for bx, by in SCREWS:
        x, y = sx(bx), sy(by)
        part = part + z_tube(3.3, FLOOR, PCB_BOTTOM - FLOOR, x, y)
        part = cut_checked(part, z_tube(1.25, 0, PCB_BOTTOM + 0.3, x, y), f"screw {bx:.0f},{by:.0f}", 12)
        with BuildPart() as cs:
            with BuildSketch(Plane.XY):
                Circle(2.15)
            with BuildSketch(Plane.XY.offset(1.2)):
                Circle(1.25)
            loft()
        part = part - Pos(x, y, 0) * cs.part

    # 3.2 mm cell, kept off the antenna corner and the USB
    x0, x1 = sx(14), sx(33)
    y0, y1 = sy(22), sy(40)
    rib_z = FLOOR + 1.4
    t = 1.2
    part = part + box_at((x0 + x1) / 2, y0, rib_z, x1 - x0, t, 2.8)
    part = part + box_at((x0 + x1) / 2, y1, rib_z, x1 - x0, t, 2.8)
    part = part + box_at(x0, (y0 + y1) / 2, rib_z, t, y1 - y0, 2.8)
    part = part + box_at(x1, (y0 + y1) / 2, rib_z, t, y1 - y0, 2.8)

    usb = box_at(0, -OH / 2, 8.0, 9.2, 8, 3.15)
    part = cut_checked(part, usb, "usb", 25)
    for fx, fy in ((-15, -16), (15, -16), (-15, 14), (15, 14)):
        part = part - z_tube(2.4, -0.01, 0.45, fx, fy)
    print(f"  volume {vol(part):.0f}")
    return part


def make_front():
    print("front")
    part = rounded_solid(OW, OH, OR, FRONT_Z, T - FRONT_Z)
    scx, scy = sx(SCREEN[0]), sy(SCREEN[1])

    recess = Pos(scx, scy, 0) * rounded_solid(RECESS[0], RECESS[1], 3.2, 12.15, 2)
    part = cut_checked(part, recess, "screen recess", 40)
    pocket = Pos(scx, scy, 0) * rounded_solid(POCKET[0], POCKET[1], 1.4, 10.5, 0.7)
    part = cut_checked(part, pocket, "glass pocket", 20)
    window = Pos(scx, scy, 0) * rounded_solid(WINDOW[0], WINDOW[1], 1.6, 10.2, 4)
    part = cut_checked(part, window, "window", 15)
    # FPC leaves the glass toward the buttons
    part = part - box_at(scx, scy - POCKET[1] / 2, 11.0, 8, 4, 1.2)

    for (bx, by), well in zip(BUTTONS, WELL_R):
        x, y = sx(bx), sy(by)
        part = part - z_tube(well, 12.22, 2, x, y)
        part = cut_checked(part, z_tube(HOLE_R, 10.2, 3.2, x, y), f"key {bx:.0f}", 8)

    for bx, by in SCREWS:
        x, y = sx(bx), sy(by)
        part = part + z_tube(3.0, PCB_TOP, 12.15 - PCB_TOP, x, y)
        part = part - z_tube(1.6, PCB_TOP, 3.6, x, y)

    sk_ow, sk_oh = IW - 0.8, IH - 0.8
    sk_iw, sk_ih = sk_ow - 2.6, sk_oh - 2.6
    skirt = rounded_solid(sk_ow, sk_oh, max(IR - 0.4, 1), 9.55, FRONT_Z + 0.15 - 9.55)
    skirt = skirt - rounded_solid(sk_iw, sk_ih, max(IR - 1.7, 1), 9.4, 2.2)
    part = part + skirt
    print(f"  volume {vol(part):.0f}")
    return part


def cap(head_r, head_h=1.35):
    """Foot, stem, low dome. Foot is the large end so the cap stays in the hole."""
    with BuildPart() as part:
        with BuildSketch(Plane.XY):
            Circle(2.45)
        extrude(amount=0.85)
        with BuildSketch(Plane.XY.offset(0.85)):
            Circle(1.6)
        extrude(amount=2.15)
        with BuildSketch(Plane.XY.offset(3.0)):
            Circle(head_r)
        extrude(amount=head_h * 0.65)
        with BuildSketch(Plane.XY.offset(3.0 + head_h * 0.65)):
            Circle(head_r * 0.72)
        extrude(amount=head_h * 0.35)
    return part.part


def make_center_cap():
    cap_part = cap(MID_R, 1.45)
    # record dot
    return cap_part - z_tube(1.5, 3.9, 1.2, 0, 0)


def make_spacer():
    height = 2.9
    frame = rounded_solid(33.2, 20.2, 2.0, 0, height)
    frame = frame - rounded_solid(24.0, 12.0, 1.2, -0.2, height + 0.4)
    for dx in (-13.0, 13.0):
        frame = frame + z_tube(0.7, height, 1.3, dx, 0)
    return frame


def make_pcb():
    board = rounded_solid(BOARD_W, BOARD_H, BOARD_R, PCB_BOTTOM, BOARD_T)
    for bx, by in SCREWS:
        board = board - z_tube(1.2, PCB_BOTTOM - 0.2, BOARD_T + 0.4, sx(bx), sy(by))
    for bx, by in PINS:
        board = board - z_tube(1.05, PCB_BOTTOM - 0.2, BOARD_T + 0.4, sx(bx), sy(by))
    return board


def check_layout():
    gx0, gx1 = SCREEN[0] - GLASS_W / 2, SCREEN[0] + GLASS_W / 2
    gy0, gy1 = SCREEN[1] - GLASS_H / 2, SCREEN[1] + GLASS_H / 2
    ax0, ay0, ax1, ay1 = ANT
    overlap = gx0 < ax1 and gx1 > ax0 and gy0 < ay1 and gy1 > ay0
    if overlap:
        raise RuntimeError("glass overlaps the antenna keepout")
    print(f"  glass x {gx0:.1f}-{gx1:.1f} y {gy0:.1f}-{gy1:.1f}")
    print(f"  antenna x {ax0:.1f}-{ax1:.1f} y {ay0:.1f}-{ay1:.1f}")


def write_dxf(path: Path):
    w, h, r = BOARD_W, BOARD_H, BOARD_R
    lines = [(r, 0, w - r, 0), (w, r, w, h - r), (w - r, h, r, h), (0, h - r, 0, r)]
    arcs = [(w - r, r, 270, 360), (w - r, h - r, 0, 90), (r, h - r, 90, 180), (r, r, 180, 270)]
    chunks = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for x1, y1, x2, y2 in lines:
        chunks += ["0", "LINE", "8", "OUTLINE", "10", f"{x1:.4f}", "20", f"{y1:.4f}", "30", "0", "11", f"{x2:.4f}", "21", f"{y2:.4f}", "31", "0"]
    for cx, cy, a0, a1 in arcs:
        chunks += ["0", "ARC", "8", "OUTLINE", "10", f"{cx:.4f}", "20", f"{cy:.4f}", "30", "0", "40", f"{r:.4f}", "50", str(a0), "51", str(a1)]
    chunks += ["0", "ENDSEC", "0", "EOF"]
    path.write_text("\n".join(chunks) + "\n", encoding="utf-8")


def write_csv(path: Path):
    rows = ["name,x_mm,y_mm,drill_mm,note"]
    for i, (x, y) in enumerate(SCREWS, 1):
        rows.append(f"MH{i},{x},{y},2.4,M2 clearance; keep dia 7 clear of copper on the top")
    for name, (x, y) in zip(("KEY_L", "KEY_M", "KEY_R"), BUTTONS):
        rows.append(f"{name},{x},{y},,6x6x2.5 tact center")
    rows += [
        "USB,24,0,,USB-C on the Y=0 edge, short mid-mount, body stays below Y=7",
        f"SCREEN,{SCREEN[0]},{SCREEN[1]},,landscape 1.14in glass 31.0 x 17.6",
        f"FPC,{FPC[0]},{FPC[1]},,8-pin 0.5 mm ZIF, fold the tail toward the keys",
        f"PIN1,{PINS[0][0]},{PINS[0][1]},2.1,spacer pin",
        f"PIN2,{PINS[1][0]},{PINS[1][1]},2.1,spacer pin",
        f"ANT_X0,{ANT[0]},{ANT[1]},,antenna keepout corner",
        f"ANT_X1,{ANT[2]},{ANT[3]},,antenna keepout opposite corner",
        "BATT,14,22,,battery corner, opposite is 33,40, thickness <= 3.2",
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8-sig")


def write_notes(path: Path):
    text = f"""AC6321A 小遥控器外壳
外形 {OW:.0f} × {OH:.0f} × {T:.1f} mm，圆角 R{OR:.0f}。
正面：屏幕在上，三个圆键在下。底边正中是 Type-C。螺丝全在背面。

屏幕
1.14 寸裸屏，135×240，ST7789，外形 17.6 × 31.0 × 1.6，FPC 8 pin、间距 0.5 mm。
横着装，31 mm 沿宽度方向。中心在 ({SCREEN[0]:.0f}, {SCREEN[1]:.0f})。
不要买带转接板的模块，那个放不进这个厚度。
玻璃从正面壳内侧放进窗口，背面用垫框托住，垫框顶上贴一圈 0.3 mm 双面胶。
FPC 朝按键方向折，座子放在 ({FPC[0]:.0f}, {FPC[1]:.0f})，8P 0.5 mm 上接。

按键
三颗 6×6×2.5 轻触，中心见 pcb_points.csv。
左右键帽打两只，中间键帽单独一只，建议用红色。
键帽从壳子里面装，底端的圆盘比孔大，不会掉出来。

板框
{BOARD_W:.0f} × {BOARD_H:.0f}，圆角 R{BOARD_R:.1f}，板厚 {BOARD_T:.1f}。
原点在左下角，Type-C 那条边是 Y=0，屏幕朝 Y 大的方向。
立创 EDA 导入 board_outline.dxf，单位毫米，只作板框。孔按表自己打。

天线
右上角净空：X {ANT[0]:.0f}–{ANT[2]:.0f}，Y {ANT[1]:.0f}–{ANT[3]:.0f}。
不放元件、不铺铜、电池不要伸进来，螺丝也不要打进这块。
芯片建议放在 (12, 27)，射频从左边绕到右上角。

电池
板子背面，X 14–33，Y 22–40，厚度不超过 3.2。软包可以选 301230 这一类。

打印
嘉立创 MJF 尼龙，单位毫米。
01 后盖、02 正面、05 垫框：黑色。
03 左右键帽：深灰，打 2 个。
04 中间键帽：红色，打 1 个。

螺丝
背面四颗沉头 M2×10。
热熔螺母 M2×3.5×3，装进正面四根柱子里。模型孔径 3.2，深 3.6。

装配
1. 螺母压进正面的柱子。
2. 玻璃放进窗口，垫框插上板子。
3. 三个键帽从正面壳内侧塞进孔里。
4. 板子放进后盖，落在四个螺柱上。
5. 扣上正面，从背面拧螺丝。
"""
    path.write_text(text, encoding="utf-8-sig")


def paint(part, color, name):
    part.color = Color(color)
    part.label = name
    return part


def export_both(part, name):
    STAGE.mkdir(parents=True, exist_ok=True)
    staged = STAGE / f"{name}.stl"
    ok = export_stl(part, str(staged), tolerance=0.025, angular_tolerance=0.08)
    if not ok or not staged.exists():
        raise RuntimeError(f"STL export failed for {name}")
    dest = OUT / f"{name}.stl"
    staged.replace(dest)
    export_step(part, str(OUT / f"{name}.step"))
    print("wrote", dest.name, f"{dest.stat().st_size/1024:.0f} KB")


def render_front(path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

    fig, ax = plt.subplots(figsize=(5.2, 6.4), dpi=160)
    fig.patch.set_facecolor("#f3f1ec")
    ax.set_facecolor("#f3f1ec")
    ax.set_aspect("equal")
    ax.axis("off")

    def rr(x, y, w, h, r, color):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle=f"round,pad=0,rounding_size={r}",
                facecolor=color,
                edgecolor="none",
            )
        )

    rr(-OW / 2, -OH / 2, OW, OH, OR, "#1b1b1d")
    scx, scy = sx(SCREEN[0]), sy(SCREEN[1])
    rr(scx - RECESS[0] / 2, scy - RECESS[1] / 2, RECESS[0], RECESS[1], 3.2, "#101012")
    rr(scx - WINDOW[0] / 2, scy - WINDOW[1] / 2, WINDOW[0], WINDOW[1], 1.6, "#070708")
    colors = ("#3a3a3c", "#d01218", "#3a3a3c")
    radii = (SIDE_R, MID_R, SIDE_R)
    for (bx, by), radius, color in zip(BUTTONS, radii, colors):
        ax.add_patch(Circle((sx(bx), sy(by)), radius + 0.7, facecolor="#141416", edgecolor="none"))
        ax.add_patch(Circle((sx(bx), sy(by)), radius, facecolor=color, edgecolor="none"))
    if color == "#d01218":
        pass
    ax.add_patch(Circle((sx(BUTTONS[1][0]), sy(BUTTONS[1][1])), 1.15, facecolor="#7a0c10", edgecolor="none"))
    ax.add_patch(Rectangle((-4.6, -OH / 2 + 0.15), 9.2, 1.7, facecolor="#0c0c0e", edgecolor="none"))
    ax.set_xlim(-34, 34)
    ax.set_ylim(-40, 40)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close()
    print("wrote", path.name)


def render_iso(path, parts):
    import matplotlib

    matplotlib.use("Agg")
    import numpy as np
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=(7.2, 6.2), facecolor="#f3f1ec")
    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor("#f3f1ec")
    clouds = []
    light = np.array([0.25, -0.4, 0.85])
    light = light / np.linalg.norm(light)
    for part, color in parts:
        verts, faces = part.tessellate(0.05)
        pts = np.array([(v.X, v.Y, v.Z) for v in verts])
        tri = np.array(faces, dtype=int)
        polys = pts[tri]
        n = np.cross(polys[:, 1] - polys[:, 0], polys[:, 2] - polys[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        ln[ln < 1e-9] = 1
        lam = np.clip((n / ln) @ light, 0, 1)
        rgb = np.array(color) * (0.35 + 0.65 * lam[:, None])
        coll = Poly3DCollection(polys, facecolors=rgb, edgecolors="none")
        ax.add_collection3d(coll)
        clouds.append(pts)
    pts = np.vstack(clouds)
    c = pts.mean(0)
    span = float(np.max(pts.max(0) - pts.min(0))) * 0.62
    ax.set_xlim(c[0] - span, c[0] + span)
    ax.set_ylim(c[1] - span, c[1] + span)
    ax.set_zlim(c[2] - span, c[2] + span)
    ax.view_init(elev=22, azim=-68)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close()
    print("wrote", path.name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        if old.is_file():
            old.unlink()
    check_layout()
    back = make_back()
    front = make_front()
    overlap = vol(back & front)
    print(f"overlap {overlap:.2f} mm^3")
    if overlap > 40:
        raise RuntimeError("front intersects back")

    side = cap(SIDE_R)
    center = make_center_cap()
    spacer = make_spacer()
    pcb = make_pcb()
    paint(back, "#355070", "后盖")
    paint(front, "#c7c2b8", "前面板")
    paint(pcb, "#2f9e44", "电路板")
    paint(spacer, "#e6a817", "屏幕垫块")
    paint(side, "#6d7278", "侧键")
    paint(center, "#d01218", "中键")

    export_both(back, "01_back_cover")
    export_both(front, "02_front_face")
    export_both(side, "03_button_side")
    export_both(center, "04_button_center")
    export_both(spacer, "05_screen_spacer")

    scx, scy = sx(SCREEN[0]), sy(SCREEN[1])
    spacer_assy = paint(Pos(scx, scy, PCB_TOP) * spacer, "#e6a817", "屏幕垫块")
    # head underside of the cap sits on the 0.38 mm well floor
    cap_z = 12.22 - 3.0
    key_style = (("#6d7278", "左键"), ("#d01218", "中键"), ("#9aa0a6", "右键"))
    keys = []
    for i, (x, y) in enumerate(BUTTONS):
        body = center if i == 1 else side
        color, name = key_style[i]
        keys.append(paint(Pos(sx(x), sy(y), cap_z) * body, color, name))
    assembly = Compound(
        children=[back, front, pcb, spacer_assy, *keys],
        label="遥控器",
    )
    export_step(assembly, str(OUT / "assembly.step"))
    write_dxf(OUT / "board_outline.dxf")
    write_csv(OUT / "pcb_points.csv")
    write_notes(OUT / "说明.txt")
    render_front(OUT / "front.png")
    try:
        render_iso(
            OUT / "hero.png",
            [
                (back, (0.21, 0.31, 0.44)),
                (front, (0.78, 0.76, 0.72)),
                (pcb, (0.18, 0.62, 0.27)),
                (spacer_assy, (0.90, 0.66, 0.09)),
                (keys[0], (0.43, 0.45, 0.47)),
                (keys[1], (0.82, 0.07, 0.09)),
                (keys[2], (0.60, 0.63, 0.65)),
            ],
        )
    except Exception as exc:
        print("iso preview failed", exc)
    bb = front.bounding_box()
    print(f"size {bb.max.X-bb.min.X:.1f} x {bb.max.Y-bb.min.Y:.1f} x {T:.1f}")


if __name__ == "__main__":
    main()
