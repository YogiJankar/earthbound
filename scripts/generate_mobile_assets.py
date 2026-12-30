#!/usr/bin/env python3
"""Generate custom EARTHBOUND Android mipmap icons, splash screens, and PWA icons.

Reads:
  frontend/public/assets/earthbound-emblem.jpg
  frontend/public/assets/earthbound-hero.jpg

Writes:
  mobile/android/app/src/main/res/mipmap-*/ic_launcher*.png
  mobile/android/app/src/main/res/drawable*/splash.png
  frontend/public/icons/icon-192.png
  frontend/public/icons/icon-512.png
  frontend/public/icons/icon-512-maskable.png
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
EMBLEM_PATH = ROOT / "frontend" / "public" / "assets" / "earthbound-emblem.jpg"
HERO_PATH = ROOT / "frontend" / "public" / "assets" / "earthbound-hero.jpg"
ANDROID_RES = ROOT / "mobile" / "android" / "app" / "src" / "main" / "res"
PWA_ICONS_DIR = ROOT / "frontend" / "public" / "icons"

BG_HEX = "#030712"
BG_RGB = (3, 7, 18)
CYAN_RGB = (0, 229, 255)
ICE_RGB = (186, 230, 253)

ICON_DENSITIES = {
    "mdpi": (48, 108),
    "hdpi": (72, 162),
    "xhdpi": (96, 216),
    "xxhdpi": (144, 324),
    "xxxhdpi": (192, 432),
}

SPLASH_SIZES = {
    "drawable/splash.png": (480, 320),
    "drawable-port-mdpi/splash.png": (320, 480),
    "drawable-port-hdpi/splash.png": (480, 800),
    "drawable-port-xhdpi/splash.png": (720, 1280),
    "drawable-port-xxhdpi/splash.png": (960, 1600),
    "drawable-port-xxxhdpi/splash.png": (1280, 1920),
    "drawable-land-mdpi/splash.png": (480, 320),
    "drawable-land-hdpi/splash.png": (800, 480),
    "drawable-land-xhdpi/splash.png": (1280, 720),
    "drawable-land-xxhdpi/splash.png": (1600, 960),
    "drawable-land-xxxhdpi/splash.png": (1920, 1280),
}


def find_font(bold: bool = True) -> str | None:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def crop_emblem_core(emblem: Image.Image) -> Image.Image:
    """Return tightly centered square around the glowing emblem artwork."""
    w, h = emblem.size
    # Detect bright non-background pixels to center accurately.
    gray = emblem.convert("L")
    px = gray.load()
    min_x, min_y, max_x, max_y = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            if px[x, y] > 38:
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y
    if max_x <= min_x or max_y <= min_y:
        return emblem.copy()

    cx = (min_x + max_x) / 2.0
    cy = (min_y + max_y) / 2.0
    span = max(max_x - min_x, max_y - min_y) * 1.20
    half = span / 2.0
    left = max(0, int(round(cx - half)))
    top = max(0, int(round(cy - half)))
    right = min(w, int(round(cx + half)))
    bottom = min(h, int(round(cy + half)))
    cropped = emblem.crop((left, top, right, bottom))
    # Pad back to square if clamped.
    side = max(cropped.size)
    square = Image.new("RGB", (side, side), BG_RGB)
    square.paste(cropped, ((side - cropped.width) // 2, (side - cropped.height) // 2))
    return square


def feathered_emblem_rgba(square_emblem: Image.Image, size: int, inner_frac: float = 0.72, outer_frac: float = 0.98) -> Image.Image:
    """Resize emblem and apply smooth radial alpha feather so it blends cleanly onto #030712."""
    resized = square_emblem.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    # Build radial mask via grayscale float math.
    mask = Image.new("L", (size, size), 0)
    mpx = mask.load()
    c = (size - 1) / 2.0
    r_inner = (size / 2.0) * inner_frac
    r_outer = (size / 2.0) * outer_frac
    denom = max(1e-6, r_outer - r_inner)
    for y in range(size):
        dy = y - c
        for x in range(size):
            d = math.hypot(x - c, dy)
            if d <= r_inner:
                mpx[x, y] = 255
            elif d >= r_outer:
                mpx[x, y] = 0
            else:
                t = (d - r_inner) / denom
                # Smoothstep falloff
                alpha = 1.0 - (t * t * (3.0 - 2.0 * t))
                mpx[x, y] = int(round(alpha * 255))
    resized.putalpha(mask)
    return resized


def make_square_icon(core: Image.Image, size: int) -> Image.Image:
    """Full-bleed rounded-friendly launcher icon on #030712 background."""
    canvas = Image.new("RGBA", (size, size), (*BG_RGB, 255))
    art_size = max(1, int(round(size * 0.94)))
    art = feathered_emblem_rgba(core, art_size, inner_frac=0.76, outer_frac=1.0)
    offset = (size - art_size) // 2
    canvas.alpha_composite(art, (offset, offset))
    return canvas


def make_round_icon(core: Image.Image, size: int) -> Image.Image:
    """Circular legacy launcher icon with clean anti-aliased edge."""
    hi = size * 4
    square = make_square_icon(core, hi)
    # Subtle outer cyan rim for crispness on dark/light Android launchers
    rim = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    draw = ImageDraw.Draw(rim)
    draw.ellipse((2, 2, hi - 3, hi - 3), outline=(*CYAN_RGB, 95), width=max(2, hi // 72))
    square.alpha_composite(rim)

    circle_mask = Image.new("L", (hi, hi), 0)
    mdraw = ImageDraw.Draw(circle_mask)
    mdraw.ellipse((0, 0, hi - 1, hi - 1), fill=255)
    out = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    out.paste(square, (0, 0), circle_mask)
    return out.resize((size, size), Image.Resampling.LANCZOS)


def make_adaptive_foreground(core: Image.Image, size: int) -> Image.Image:
    """108dp adaptive icon foreground; keep emblem comfortably inside the 66dp safe zone."""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # 66/108 = 0.611; using 0.66 gives bold presence while keeping rings unclipped inside circle/squircle masks.
    art_size = max(1, int(round(size * 0.70)))
    art = feathered_emblem_rgba(core, art_size, inner_frac=0.86, outer_frac=1.0)
    offset = (size - art_size) // 2
    canvas.alpha_composite(art, (offset, offset))
    return canvas


def cover_crop(img: Image.Image, target_w: int, target_h: int, focus_x: float = 0.62, focus_y: float = 0.5) -> Image.Image:
    src_w, src_h = img.size
    target_ratio = target_w / target_h
    src_ratio = src_w / src_h
    if src_ratio > target_ratio:
        crop_w = int(round(src_h * target_ratio))
        crop_h = src_h
        max_x = max(0, src_w - crop_w)
        left = int(round(max_x * focus_x))
        top = 0
    else:
        crop_w = src_w
        crop_h = int(round(src_w / target_ratio))
        max_y = max(0, src_h - crop_h)
        left = 0
        top = int(round(max_y * focus_y))
    return img.crop((left, top, left + crop_w, top + crop_h)).resize((target_w, target_h), Image.Resampling.LANCZOS)


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    center_x: int,
    top_y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: float,
) -> None:
    widths = [draw.textbbox((0, 0), ch, font=font)[2] - draw.textbbox((0, 0), ch, font=font)[0] for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = center_x - total_w / 2.0
    for ch, cw in zip(text, widths):
        draw.text((x, top_y), ch, font=font, fill=fill)
        x += cw + tracking


def make_splash(hero: Image.Image, core: Image.Image, w: int, h: int, bold_font_path: str | None, reg_font_path: str | None) -> Image.Image:
    is_portrait = h >= w
    bg = cover_crop(hero, w, h, focus_x=0.66 if is_portrait else 0.52, focus_y=0.48)
    # Darken & soften slightly so centered emblem + wordmark pop cleanly.
    bg = ImageEnhance.Brightness(bg).enhance(0.42)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=max(1.0, min(w, h) / 480.0)))
    canvas = bg.convert("RGBA")

    # Deep navy vignette overlay
    vignette = Image.new("RGBA", (w, h), (*BG_RGB, 130))
    canvas.alpha_composite(vignette)

    # Radial ambient cyan glow behind emblem
    glow_size = int(min(w, h) * (0.68 if is_portrait else 0.72))
    glow = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse(
        (glow_size * 0.14, glow_size * 0.14, glow_size * 0.86, glow_size * 0.86),
        fill=(*CYAN_RGB, 42),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(12.0, glow_size * 0.14)))

    emblem_size = int(min(w, h) * (0.48 if is_portrait else 0.44))
    emblem_art = feathered_emblem_rgba(core, emblem_size, inner_frac=0.72, outer_frac=0.98)

    center_x = w // 2
    center_y = int(h * (0.45 if is_portrait else 0.42))
    canvas.alpha_composite(glow, (center_x - glow_size // 2, center_y - glow_size // 2))
    canvas.alpha_composite(emblem_art, (center_x - emblem_size // 2, center_y - emblem_size // 2))

    # Crisp wordmark + tagline
    if bold_font_path and reg_font_path:
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        title_px = max(16, int(round(min(w, h) * (0.072 if is_portrait else 0.088))))
        sub_px = max(9, int(round(min(w, h) * (0.025 if is_portrait else 0.032))))
        title_font = ImageFont.truetype(bold_font_path, title_px)
        sub_font = ImageFont.truetype(reg_font_path, sub_px)

        title_y = center_y + emblem_size // 2 + max(10, int(h * 0.022))
        draw_tracked_text(draw, center_x, title_y, "EARTHBOUND", title_font, (240, 249, 255, 255), tracking=title_px * 0.22)

        sub_y = title_y + title_px + max(6, int(h * 0.012))
        draw_tracked_text(
            draw,
            center_x,
            sub_y,
            "THE WORLD IS YOUR PLAYGROUND",
            sub_font,
            (*ICE_RGB, 210),
            tracking=sub_px * 0.16,
        )
        canvas.alpha_composite(overlay)

    # Flatten to opaque RGB for Android splash drawables (smaller & matches windowSplashScreenBackground)
    flat = Image.new("RGB", (w, h), BG_RGB)
    flat.paste(canvas, mask=canvas.split()[3])
    return flat


def main() -> None:
    emblem = Image.open(EMBLEM_PATH).convert("RGB")
    hero = Image.open(HERO_PATH).convert("RGB")
    core = crop_emblem_core(emblem)

    bold_font = find_font(bold=True)
    reg_font = find_font(bold=False)
    print(f"Using fonts: bold={bold_font}, regular={reg_font}")

    # 1. Android mipmap launcher icons
    for density, (launcher_px, fg_px) in ICON_DENSITIES.items():
        d_dir = ANDROID_RES / f"mipmap-{density}"
        d_dir.mkdir(parents=True, exist_ok=True)
        make_square_icon(core, launcher_px).save(d_dir / "ic_launcher.png", optimize=True)
        make_round_icon(core, launcher_px).save(d_dir / "ic_launcher_round.png", optimize=True)
        make_adaptive_foreground(core, fg_px).save(d_dir / "ic_launcher_foreground.png", optimize=True)
        print(f"Generated mipmap-{density}: {launcher_px}px / fg {fg_px}px")

    # 2. Android splash screens
    for rel_path, (w, h) in SPLASH_SIZES.items():
        out_path = ANDROID_RES / rel_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        make_splash(hero, core, w, h, bold_font, reg_font).save(out_path, optimize=True)
        print(f"Generated {rel_path}: {w}x{h}")

    # 3. PWA PNG icons (192, 512, 512 maskable)
    PWA_ICONS_DIR.mkdir(parents=True, exist_ok=True)
    make_square_icon(core, 192).save(PWA_ICONS_DIR / "icon-192.png", optimize=True)
    make_square_icon(core, 512).save(PWA_ICONS_DIR / "icon-512.png", optimize=True)
    # Maskable icon keeps emblem inside inner 80% safe circle
    maskable = Image.new("RGBA", (512, 512), (*BG_RGB, 255))
    art = feathered_emblem_rgba(core, 376, inner_frac=0.78, outer_frac=1.0)
    maskable.alpha_composite(art, ((512 - 376) // 2, (512 - 376) // 2))
    maskable.save(PWA_ICONS_DIR / "icon-512-maskable.png", optimize=True)
    print("Generated PWA PNG icons in frontend/public/icons/")


if __name__ == "__main__":
    main()
