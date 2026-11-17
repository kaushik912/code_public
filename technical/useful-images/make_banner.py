#!/usr/bin/env python3
"""Generate a LinkedIn background banner (1584x396) with a custom quote.

Usage:
    make_banner.py                         # prompts for quote + kicker
    make_banner.py "Your quote here"       # quote from CLI, prompts for kicker
    make_banner.py "Quote" -k "My Topic" -o out.png
    make_banner.py "Quote" --no-kicker

Quote markup (optional):
    *italic*   -> muted italic
    **bold**   -> bold white
    ==accent== -> bold gold
    \\n         -> forced line break
Long quotes are word-wrapped; font shrinks automatically to fit (max 3 lines).
"""
import argparse
import math
import os
import random
import re

from PIL import Image, ImageDraw, ImageFont

# --- LinkedIn banner size, rendered at 2x then downscaled for crispness ---
W, H = 1584, 396
S = 2
w, h = W * S, H * S

DEFAULT_QUOTE = (
    "You can *outsource your thinking*,\\n"
    "but you **can’t** outsource your ==understanding==."
)
DEFAULT_KICKER = "The AI Era"

# ---------- Fonts (first existing path wins) ----------
SERIF = [
    "/mnt/c/Windows/Fonts/georgia.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "C:/Windows/Fonts/georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]
SERIF_BOLD = [
    "/mnt/c/Windows/Fonts/georgiab.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "C:/Windows/Fonts/georgiab.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
SERIF_ITALIC = [
    "/mnt/c/Windows/Fonts/georgiai.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
    "C:/Windows/Fonts/georgiai.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]
SANS = [
    "/mnt/c/Windows/Fonts/segoeui.ttf",
    "/System/Library/Fonts/Avenir Next.ttc",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    raise SystemExit(f"No font found, tried: {candidates}")


# ---------- Colors ----------
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


TOP_L = (11, 22, 44)      # deep navy
BOT_R = (23, 41, 74)      # indigo
GLOW = (56, 120, 150)     # teal glow
WHITE = (237, 242, 248)
MUTED = (150, 167, 190)
ACCENT = (240, 191, 106)  # warm gold

LX = 150 * S              # left margin
MAX_TEXT_W = 860 * S      # keep text clear of the node motif on the right
MAX_LINES = 3
SIZES = (44, 40, 36, 32, 28, 24)


# ---------- Quote parsing / layout ----------
MARKUP = re.compile(r"(\*\*.+?\*\*|\*.+?\*|==.+?==)")


def parse_markup(text):
    """-> list of (text, style); style in plain|bold|italic|accent."""
    runs = []
    for part in MARKUP.split(text):
        if not part:
            continue
        if part.startswith("**"):
            runs.append((part[2:-2], "bold"))
        elif part.startswith("=="):
            runs.append((part[2:-2], "accent"))
        elif part.startswith("*"):
            runs.append((part[1:-1], "italic"))
        else:
            runs.append((part, "plain"))
    return runs


def to_words(runs):
    """Split runs into words; a word is a list of (text, style) pieces so
    punctuation glued to a styled run never gets wrapped apart from it."""
    words, cur = [], []
    for text, style in runs:
        for tok in re.split(r"(\s+)", text):
            if not tok:
                continue
            if tok.isspace():
                if cur:
                    words.append(cur)
                    cur = []
            else:
                cur.append((tok, style))
    if cur:
        words.append(cur)
    return words


def wrap(paragraphs, fonts, measure):
    lines = []
    space = measure(" ", fonts["plain"])
    for para in paragraphs:
        line, line_w = [], 0
        for word in to_words(parse_markup(para)):
            ww = sum(measure(t, fonts[s]) for t, s in word)
            add = ww if not line else space + ww
            if line and line_w + add > MAX_TEXT_W:
                lines.append(line)
                line, line_w = [word], ww
            else:
                line.append(word)
                line_w += add
        lines.append(line)
    return lines


def build_fonts(size):
    return {
        "plain": load_font(SERIF, size),
        "bold": load_font(SERIF_BOLD, size),
        "italic": load_font(SERIF_ITALIC, size),
        "accent": load_font(SERIF_BOLD, size),
    }


STYLE_COLOR = {"plain": WHITE, "bold": WHITE, "italic": MUTED, "accent": ACCENT}


def make_banner(quote, kicker, out):
    # ---------- Background: diagonal gradient ----------
    maxd = w + h
    strip = Image.new("RGB", (maxd, 1))
    strip.putdata([lerp(TOP_L, BOT_R, i / maxd) for i in range(maxd)])
    img = Image.new("RGB", (w, h))
    for y in range(h):
        img.paste(strip.crop((y, 0, y + w, 1)), (0, y))

    # ---------- Radial teal glow on the right ----------
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * 0.80), int(h * 0.30)
    R = int(h * 1.1)
    for r in range(R, 0, -6):
        a = int(48 * (1 - r / R) ** 2)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GLOW + (a,))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # ---------- Subtle "network / nodes" motif ----------
    random.seed(7)
    nodes = [
        (random.randint(int(w * 0.62), int(w * 0.97)),
         random.randint(int(h * 0.10), int(h * 0.90)))
        for _ in range(22)
    ]
    for i, (ax, ay) in enumerate(nodes):
        for bx, by in nodes[i + 1:]:
            d = math.hypot(ax - bx, ay - by)
            if d < h * 0.34:
                a = int(26 * (1 - d / (h * 0.34)))
                draw.line([ax, ay, bx, by], fill=(120, 170, 200, a), width=S)
    for nx, ny in nodes:
        rr = 3 * S
        draw.ellipse([nx - rr, ny - rr, nx + rr, ny + rr], fill=(150, 195, 220, 70))

    # ---------- Quote: pick the largest size that fits MAX_LINES ----------
    measure = lambda s, f: draw.textlength(s, font=f)
    paragraphs = quote.split("\\n")
    for size in SIZES:
        fonts = build_fonts(size)
        lines = wrap(paragraphs, fonts, measure)
        if len(lines) <= MAX_LINES:
            break
    else:
        print(f"warning: quote needs {len(lines)} lines at smallest size; may overflow")

    line_h = int(size * 1.45) * S
    has_kicker = bool(kicker)
    if has_kicker:
        top = 150 * S
    else:
        top = (h - line_h * len(lines)) // 2

    # ---------- Kicker ----------
    if has_kicker:
        spaced = "   ".join(" ".join(word) for word in kicker.upper().split())
        draw.text((LX, 92 * S), spaced, font=load_font(SANS, 15), fill=MUTED)
        draw.line([LX, 122 * S, LX + 46 * S, 122 * S], fill=ACCENT, width=3 * S)

    # ---------- Draw quote ----------
    space = measure(" ", fonts["plain"])
    y = top
    for line in lines:
        x = LX
        for word in line:
            for text, style in word:
                draw.text((x, y), text, font=fonts[style], fill=STYLE_COLOR[style])
                x += measure(text, fonts[style])
            x += space
        y += line_h

    # opening quotation mark accent
    f_quote = load_font(SERIF_BOLD, 120)
    qy = 96 * S if has_kicker else top - 54 * S
    draw.text((LX - 34 * S, qy), "“", font=f_quote, fill=ACCENT + (40,))

    # ---------- Downscale + save ----------
    final = img.resize((W, H), Image.LANCZOS)
    final.save(out, "PNG")
    print("saved", out, final.size)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quote", nargs="?", help="quote text (prompted if omitted)")
    ap.add_argument("-k", "--kicker", help="small caption above the quote")
    ap.add_argument("--no-kicker", action="store_true", help="omit the kicker")
    ap.add_argument("-o", "--output", default=os.path.join(here, "linkedin_banner.png"))
    args = ap.parse_args()

    quote = args.quote
    if quote is None:
        print("Markup: *italic*  **bold**  ==accent==  \\n = line break")
        quote = input(f"Quote [Enter = example]: ").strip() or DEFAULT_QUOTE

    if args.no_kicker:
        kicker = ""
    elif args.kicker is not None:
        kicker = args.kicker
    else:
        kicker = input(f"Kicker [{DEFAULT_KICKER}, '-' = none]: ").strip() or DEFAULT_KICKER
        if kicker == "-":
            kicker = ""

    make_banner(quote, kicker, args.output)


if __name__ == "__main__":
    main()
