import io, re, sys
from pathlib import Path
from PIL import Image
import resvg_py

REPO = Path(sys.argv[1])
GREEN, NAVY, WHITE = "#C1CB30", "#0F4068", "#FFFFFF"

HALF = [
    "M102,36 C160,8 210,0 265,0 C380,0 450,40 525,115 L975,573 L1430,100 C1500,30 1570,0 1670,0 C1720,0 1770,12 1806,27 L1002,850 L910,850 Z",
    "M102,119 C45,148 0,190 0,232 C0,270 30,310 50,330 L634,933 L910,933 Z",
    "M1806,110 C1880,140 1932,190 1932,245 C1932,280 1915,310 1895,330 L1297,933 L1002,933 Z",
]


def xform(d, f):
    def pair(m):
        x, y = f(float(m.group(1)), float(m.group(2)))
        return f"{x:.2f},{y:.2f}"
    return re.sub(r"(-?[\d.]+),(-?[\d.]+)", pair, d)


def mark(x, y, size, top=GREEN, bottom=NAVY):
    s = size / 1932
    top_d = " ".join(xform(d, lambda a, b: (x + a * s, y + b * s)) for d in HALF)
    bot_d = " ".join(xform(d, lambda a, b: (x + (1932 - a) * s, y + (1932 - b) * s)) for d in HALF)
    return [("fill", top_d, top), ("fill", bot_d, bottom)]


def rrect(x, y, w, h, r):
    return (f"M{x+r:.2f},{y:.2f} L{x+w-r:.2f},{y:.2f} A{r},{r} 0 0 1 {x+w:.2f},{y+r:.2f} "
            f"L{x+w:.2f},{y+h-r:.2f} A{r},{r} 0 0 1 {x+w-r:.2f},{y+h:.2f} L{x+r:.2f},{y+h:.2f} "
            f"A{r},{r} 0 0 1 {x:.2f},{y+h-r:.2f} L{x:.2f},{y+r:.2f} A{r},{r} 0 0 1 {x+r:.2f},{y:.2f} Z")


def monitor(small=False, color=NAVY, k=1.0, ox=0.0, oy=0.0):
    """Monitor + X content in a 100-unit box, scaled by k and offset by (ox, oy)."""
    if small:
        scr, sw, neck, base, mk = (9, 14, 82, 56, 8), 8, (44, 70, 12, 8), (28, 78, 44, 8, 4), (29, 21, 42)
    else:
        scr, sw, neck, base, mk = (13, 16, 74, 52, 7), 5, (45, 68, 10, 9), (32, 77, 36, 6, 3), (32, 24, 36)
    T = lambda v: ox + v * k
    S = lambda v: v * k
    shapes = [
        ("stroke", rrect(T(scr[0]), oy + scr[1] * k, S(scr[2]), S(scr[3]), S(scr[4])), color, S(sw)),
        ("fill", rrect(T(neck[0]), oy + neck[1] * k, S(neck[2]), S(neck[3]), 0.001), color),
        ("fill", rrect(T(base[0]), oy + base[1] * k, S(base[2]), S(base[3]), S(base[4])), color),
    ]
    return shapes + mark(T(mk[0]), oy + mk[1] * k, S(mk[2]))


def tile(small=False, k=1.0, o=0.0, rounded=True, border=True):
    r = 22 * k if rounded else 0.001
    shapes = [("fill", rrect(o, o, 100 * k, 100 * k, r), WHITE)]
    if border:
        shapes.append(("stroke", rrect(o + 0.5 * k, o + 0.5 * k, 99 * k, 99 * k, r - 0.5 * k), "#0F40681F", k))
    return shapes + monitor(small, k=k, ox=o, oy=o)


def svg(shapes, vb=100):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}">']
    for s in shapes:
        if s[0] == "fill":
            out.append(f'<path fill="{s[2]}" d="{s[1]}"/>')
        else:
            col = s[2]
            op = ""
            if len(col) == 9:
                op = f' stroke-opacity="{int(col[7:], 16) / 255:.3f}"'
                col = col[:7]
            out.append(f'<path fill="none" stroke="{col}"{op} stroke-width="{s[3]:.2f}" d="{s[1]}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def render(shapes, px, vb=100):
    data = resvg_py.svg_to_bytes(svg_string=svg(shapes, vb), width=px, height=px)
    return Image.open(io.BytesIO(bytes(data))).convert("RGBA")


def app(px):
    return render(tile(small=px <= 32), px)


def silhouette(img, rgb):
    a = img.getchannel("A")
    out = Image.new("RGBA", img.size, rgb + (0,))
    out.putalpha(a)
    return out


def save(img, rel, mode=None):
    p = REPO / rel
    if mode == "RGB":
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img).convert("RGB")
    elif mode == "LA":
        img = img.convert("LA")
    img.save(p)
    print("wrote", rel, img.size)


# Vector masters
(REPO / "res/scalable.svg").write_text(svg(tile()), encoding="utf-8")
(REPO / "flutter/assets/icon.svg").write_text(svg(tile()), encoding="utf-8")
(REPO / "res/xeondesk-logo.svg").write_text(svg(mark(0, 0, 1932), 1932), encoding="utf-8")
print("wrote svgs")

# Desktop PNGs
save(app(1024), "res/icon.png")
for px, rel in [(32, "res/32x32.png"), (64, "res/64x64.png"), (128, "res/128x128.png"), (256, "res/128x128@2x.png"),
                (256, "fastlane/metadata/android/en-US/images/icon.png")]:
    save(app(px), rel)

# macOS: 824 tile on a 1024 canvas (Apple icon grid)
mac_shapes = tile(k=8.24, o=100)
save(render(mac_shapes, 1024, 1024), "res/mac-icon.png")
icns_sizes = [16, 32, 64, 128, 256, 512, 1024]
icns = [render(tile(small=s <= 32, k=s * 0.805 / 100, o=s * 0.0975), s, s) for s in icns_sizes]
icns[-1].save(REPO / "flutter/macos/Runner/AppIcon.icns", append_images=icns[:-1])
print("wrote AppIcon.icns")

# Windows ICO
ico_sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
ico = [app(s) for s in ico_sizes]
for rel in ["res/icon.ico", "flutter/windows/runner/resources/app_icon.ico"]:
    ico[-1].save(REPO / rel, sizes=[(s, s) for s in ico_sizes], append_images=ico[:-1])
    print("wrote", rel)

# Tray icons
app(32).save(REPO / "res/tray-icon.ico", sizes=[(32, 32)])
print("wrote res/tray-icon.ico")
for px, rel in [(60, "res/mac-tray-dark-x2.png"), (48, "res/mac-tray-light-x2.png")]:
    save(silhouette(render(mark(px * 0.08, px * 0.08, px * 0.84), px, px), (0, 0, 0)), rel)

# iOS (opaque, full-bleed; iOS applies the mask)
ios = "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset/"
for name, px in [("1024x1024@1x", 1024), ("20x20@1x", 20), ("20x20@2x", 40), ("20x20@3x", 60), ("29x29@1x", 29),
                 ("29x29@2x", 58), ("29x29@3x", 87), ("40x40@1x", 40), ("40x40@2x", 80), ("40x40@3x", 120),
                 ("60x60@2x", 120), ("60x60@3x", 180), ("76x76@1x", 76), ("76x76@2x", 152), ("83.5x83.5@2x", 167)]:
    save(render(tile(small=px <= 32, rounded=False, border=False), px), ios + f"Icon-App-{name}.png", "RGB")

# Android
dens = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
andr = "flutter/android/app/src/main/res/mipmap-{}/"
for d, f in dens.items():
    base = andr.format(d)
    save(app(int(48 * f)), base + "ic_launcher.png")
    round_shapes = [("fill", "M50,0 A50,50 0 1 1 50,100 A50,50 0 1 1 50,0 Z", WHITE)] + monitor(k=0.78, ox=11, oy=11)
    save(render(round_shapes, int(48 * f)), base + "ic_launcher_round.png")
    save(render(monitor(k=0.84, ox=12, oy=12), int(108 * f), 108), base + "ic_launcher_foreground.png")
    px = int(24 * f)
    save(silhouette(render(mark(1, 1, 22), px, 24), (255, 255, 255)), base + "ic_stat_logo.png", "LA")

# Android floating window bubble (vector drawable)
fw = [("fill", "M16,0 A16,16 0 1 1 16,32 A16,16 0 1 1 16,0 Z", WHITE)] + monitor(k=0.24, ox=4, oy=4)
lines = ['<vector xmlns:android="http://schemas.android.com/apk/res/android" android:height="320dp" '
         'android:viewportHeight="32" android:viewportWidth="32" android:width="320dp">']
for s in fw:
    if s[0] == "fill":
        lines.append(f'    <path android:fillColor="{s[2]}" android:pathData="{s[1]}"/>')
    else:
        lines.append(f'    <path android:fillColor="#00000000" android:strokeColor="{s[2]}" '
                     f'android:strokeWidth="{s[3]:.2f}" android:pathData="{s[1]}"/>')
lines.append("</vector>")
(REPO / "flutter/android/app/src/main/res/drawable/floating_window.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote floating_window.xml")
