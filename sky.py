import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280

PALETTES = {
    "A": {
        "name": "NEBULA ROSE",
        "bg": "#14042e",
        "neb_a": "#ff2e88",
        "neb_b": "#29e6ff",
        "accent": "#ff2e88",
        "accent2": "#29e6ff",
        "gold": "#ffc93c",
        "neb_c": "#b967ff",
        "star": "#ffffff",
        "highlight": "#ffffff",
    },
    "B": {
        "name": "VOID INDIGO",
        "bg": "#050214",
        "neb_a": "#2b1a6e",
        "neb_b": "#19f2d8",
        "accent": "#19f2d8",
        "accent2": "#8f7bff",
        "gold": "#dfe8ff",
        "neb_c": "#6a5cff",
        "star": "#cfe8ff",
        "highlight": "#ffffff",
    },
    "C": {
        "name": "SOLAR EMBER",
        "bg": "#1c0533",
        "neb_a": "#ff7a45",
        "neb_b": "#ffb347",
        "accent": "#ffb347",
        "accent2": "#ff7a45",
        "gold": "#ffd76a",
        "neb_c": "#ffb347",
        "star": "#fff2cc",
        "highlight": "#ffffff",
    },
}

def hex2rgb(hex_str):
    hex_str = hex_str.lstrip('#')
    return tuple(int(hex_str[i:i+2], 16) for i in (0, 2, 4))

def to_arr(img):
    return np.array(img, dtype=np.float32) / 255.0

def to_pil(arr):
    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def screen_blend(base_img, glow_img, opacity=0.7):
    b = to_arr(base_img)
    g = to_arr(glow_img)
    res = 1.0 - (1.0 - b) * (1.0 - g)
    final = b * (1.0 - opacity) + res * opacity
    return to_pil(final)

def glow_spot(img, cx, cy, r, colour, strength=1.0):
    if r <= 0:
        return img
    rgb = hex2rgb(colour)
    base_rgba = img.convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    
    peak_alpha = int(200 * strength)
    steps = max(4, int(r))
    for i in range(steps, 0, -1):
        curr_r = int(r * (i / steps))
        alpha = int(peak_alpha * (i / steps))
        if curr_r > 0:
            draw.ellipse([cx - curr_r, cy - curr_r, cx + curr_r, cy + curr_r], fill=(rgb[0], rgb[1], rgb[2], alpha))
            
    blur_radius = max(1.0, r * 0.3)
    layer = layer.filter(ImageFilter.GaussianBlur(blur_radius))
    out = Image.alpha_composite(base_rgba, layer)
    return out.convert("RGB")

def starfield(img, seed=42, count=150, bright_ratio=0.15):
    rng = random.Random(seed)
    draw = ImageDraw.Draw(img)
    for _ in range(count):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        if rng.random() < bright_ratio:
            r = rng.choice([1, 2])
            draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
            if r == 2:
                draw.point((x, y), fill=(200, 220, 255))
        else:
            draw.point((x, y), fill=(180, 190, 210))
    return img

def draw_stars(img, seed=42, count=150, bright_ratio=0.15):
    return starfield(img, seed=seed, count=count, bright_ratio=bright_ratio)

def nebula(img, pal, seed=42):
    rng = random.Random(seed)
    arr = to_arr(img)
    bg_rgb = np.array(hex2rgb(pal["bg"]), dtype=np.float32) / 255.0
    neb_a_rgb = np.array(hex2rgb(pal["neb_a"]), dtype=np.float32) / 255.0
    neb_b_rgb = np.array(hex2rgb(pal["neb_b"]), dtype=np.float32) / 255.0

    Y, X = np.ogrid[:H, :W]
    
    grad = Y.astype(np.float32) / H
    grad_factor = grad[:, :, np.newaxis]
    arr = arr * (1.0 - 0.3 * grad_factor) + bg_rgb * (0.3 * grad_factor)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    cloud_defs = [
        (rng.randint(int(W*0.2), int(W*0.8)), rng.randint(int(H*0.1), int(H*0.6)), int(W*0.7), int(H*0.55), pal["neb_a"], 0.5),
        (rng.randint(int(W*0.1), int(W*0.9)), rng.randint(int(H*0.2), int(H*0.8)), int(W*0.6), int(H*0.5), pal["neb_b"], 0.5),
        (rng.randint(int(W*0.2), int(W*0.8)), rng.randint(int(H*0.3), int(H*0.7)), int(W*0.5), int(H*0.4), pal["neb_a"], 0.5),
        (rng.randint(int(W*0.2), int(W*0.8)), rng.randint(int(H*0.1), int(H*0.5)), int(W*0.55), int(H*0.45), pal["neb_b"], 0.5),
    ]

    for cx, cy, rx, ry, col, strength in cloud_defs:
        c_rgb = hex2rgb(col)
        sub_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sub_draw = ImageDraw.Draw(sub_layer)
        sub_draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(c_rgb[0], c_rgb[1], c_rgb[2], int(120 * strength)))
        sub_layer = sub_layer.filter(ImageFilter.GaussianBlur(max(20, rx * 0.4)))
        layer = Image.alpha_composite(layer, sub_layer)

    band_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    band_draw = ImageDraw.Draw(band_layer)
    b_rgb = hex2rgb(pal["neb_b"])
    band_draw.ellipse([-W*0.1, int(H*0.05), int(W*1.1), int(H*0.35)], fill=(b_rgb[0], b_rgb[1], b_rgb[2], 75))
    band_layer = band_layer.filter(ImageFilter.GaussianBlur(50))
    layer = Image.alpha_composite(layer, band_layer)

    base_rgba = img.convert("RGBA")
    combined = Image.alpha_composite(base_rgba, layer)
    arr = to_arr(combined.convert(
        "RGB"
    ))

    sine_mod = np.sin(X.astype(np.float32) * 0.01) * np.cos(Y.astype(np.float32) * 0.01)
    sine_mod = sine_mod[:, :, np.newaxis] * 0.08
    arr = np.clip(arr + sine_mod, 0, 1)

    return to_pil(arr)

def draw_traveller(img, x, y, s, pal, facing=0):
    draw = ImageDraw.Draw(img)
    c_acc = hex2rgb(pal["accent"])
    c_high = hex2rgb(pal["highlight"])
    c_gold = hex2rgb(pal["gold"])
    c_cloak = (25, 20, 35)

    hh = int(60 * s)
    hw = int(18 * s)
    
    if facing == 0:
        left_sh = x - int(14 * s)
        right_sh = x + int(14 * s)
        top_h = y - hh
        
        cloak_poly = [
            (left_sh, top_h),
            (right_sh, top_h),
            (x + int(hw * 1.5), y + hh),
            (x - int(hw * 1.5), y + hh)
        ]
        draw.polygon(cloak_poly, fill=c_cloak)
        draw.line([(left_sh, top_h), (x - int(hw * 1.5), y + hh)], fill=c_acc, width=max(1, int(1 * s)))
        
        head_r = int(10 * s)
        draw.ellipse([x - head_r, top_h - int(head_r * 1.8), x + head_r, top_h + int(head_r * 0.5)], fill=(15, 10, 20))
        
        staff_x = x + int(22 * s)
        staff_y1 = y - int(hh * 1.2)
        staff_y2 = y + int(hh * 0.8)
        draw.line([(staff_x, staff_y1), (staff_x, staff_y2)], fill=(180, 180, 200), width=max(1, int(2 * s)))
        
        orb_r = int(9 * s)
        draw.ellipse([staff_x - orb_r, staff_y1 - orb_r, staff_x + orb_r, staff_y1 + orb_r], fill=c_gold)
        halo_r = int(orb_r * 1.6)
        draw.ellipse([staff_x - halo_r, staff_y1 - halo_r, staff_x + halo_r, staff_y1 + halo_r], outline=c_high)
    else:
        left_sh = x - int(12 * s)
        right_sh = x + int(12 * s)
        top_h = y - hh
        cloak_poly = [
            (left_sh, top_h),
            (right_sh, top_h),
            (x + int(hw * 1.2), y + hh),
            (x - int(hw * 1.2), y + hh)
        ]
        draw.polygon(cloak_poly, fill=c_cloak)
        draw.line([(left_sh, top_h), (x - int(hw * 1.2), y + hh)], fill=c_acc, width=max(1, int(1 * s)))
        
        head_r = int(10 * s)
        draw.ellipse([x - head_r, top_h - int(head_r * 1.8), x + head_r, top_h + int(head_r * 0.5)], fill=(30, 25, 40))
        
        sigil_r = int(3 * s)
        draw.ellipse([x - sigil_r, top_h - int(head_r * 0.9) - sigil_r, x + sigil_r, top_h - int(head_r * 0.9) + sigil_r], fill=c_high)
        
        staff_x = x - int(22 * s)
        staff_y1 = y - int(hh * 1.1)
        staff_y2 = y + int(hh * 0.8)
        draw.line([(staff_x, staff_y1), (staff_x, staff_y2)], fill=(180, 180, 200), width=max(1, int(2 * s)))
        
        orb_r = int(9 * s)
        draw.ellipse([staff_x - orb_r, staff_y1 - orb_r, staff_x + orb_r, staff_y1 + orb_r], fill=c_gold)
        halo_r = int(orb_r * 1.6)
        draw.ellipse([staff_x - halo_r, staff_y1 - halo_r, staff_x + halo_r, staff_y1 + halo_r], outline=c_acc)

    return img

def draw_sigil(img, cx, cy, r, pal, rotation=0):
    draw = ImageDraw.Draw(img)
    c_acc = hex2rgb(pal["accent"])
    c_high = hex2rgb(pal["highlight"])

    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c_acc, width=max(1, int(r * 0.05)))
    inner_r = int(r * 0.7)
    draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], outline=c_high, width=max(1, int(r * 0.03)))

    points = []
    for i in range(6):
        angle = rotation + i * (2 * math.pi / 6)
        px = cx + int(r * math.cos(angle))
        py = cy + int(r * math.sin(angle))
        points.append((px, py))
    
    for i in range(6):
        draw.line([points[i], points[(i + 2) % 6]], fill=c_acc, width=max(1, int(r * 0.04)))

    return img

def chrome_ball(img, cx, cy, r, pal):
    draw = ImageDraw.Draw(img)
    c_bg = hex2rgb(pal["bg"])
    c_acc = hex2rgb(pal["accent"])
    c_high = hex2rgb(pal["highlight"])

    for i in range(r, 0, -1):
        factor = i / r
        col = (
            int(c_bg[0] * factor + c_high[0] * (1 - factor) * 0.3),
            int(c_bg[1] * factor + c_high[1] * (1 - factor) * 0.3),
            int(c_bg[2] * factor + c_high[2] * (1 - factor) * 0.3)
        )
        draw.ellipse([cx - i, cy - i, cx + i, cy + i], fill=col)

    hr = int(r * 0.16)
    hx = cx - int(r * 0.3)
    hy = cy - int(r * 0.3)
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=c_high)
    
    ring_rx = int(r * 1.8)
    ring_ry = int(r * 0.4)
    draw.arc([cx - ring_rx, cy - ring_ry, cx + ring_rx, cy + ring_ry], 0, 180, fill=c_acc, width=max(1, int(r * 0.1)))
    draw.arc([cx - ring_rx, cy - ring_ry, cx + ring_rx, cy + ring_ry], 180, 360, fill=c_high, width=max(1, int(r * 0.05)))

    return img

def chrome_pyramid(img, x, y, size, pal):
    draw = ImageDraw.Draw(img)
    c_acc = hex2rgb(pal["accent"])
    c_high = hex2rgb(pal["highlight"])
    c_dim = (40, 40, 60)

    apex = (x, y - size)
    base_left = (x - size, y + size)
    base_right = (x + size, y + size)
    base_back = (x, y + int(size * 0.5))

    draw.polygon([apex, base_left, base_back], fill=c_dim)
    draw.polygon([apex, base_right, base_back], fill=c_high)
    draw.polygon([apex, base_left, base_right], fill=(150, 155, 175))
    draw.line([apex, base_back], fill=c_high, width=2)

    return img

def title_text(img, text, pal, y_offset=1000):
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (W - tw) // 2
    ty = y_offset

    c_high = hex2rgb(pal["highlight"])
    c_acc = hex2rgb(pal["accent"])

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(glow_layer)
    g_draw.text((tx, ty), text, fill=(c_acc[0], c_acc[1], c_acc[2], 160), font=font)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(8))
    
    base_rgba = img.convert("RGBA")
    combined = Image.alpha_composite(base_rgba, glow_layer)
    
    f_draw = ImageDraw.Draw(combined)
    f_draw.text((tx, ty + 2), text, fill=c_acc, font=font)
    f_draw.text((tx, ty), text, fill=c_high, font=font)

    return combined.convert("RGB")

def add_vignette(img, strength=0.30):
    arr = to_arr(img)
    Y, X = np.ogrid[:H, :W]
    center_x, center_y = W / 2, H / 2
    dist = np.sqrt((X - center_x)**2 + (Y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)
    vignette = 1.0 - strength * (dist / max_dist)
    vignette = np.clip(vignette, 0, 1)[:, :, np.newaxis]
    arr = arr * vignette
    return to_pil(arr)

def add_grain(img, seed=42, intensity=0.03):
    rng = np.random.default_rng(seed)
    arr = to_arr(img)
    grain = rng.normal(0.0, intensity, (H, W, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0, 1)
    return to_pil(arr)
