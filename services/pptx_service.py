"""Build .pptx presentations and template preview PNGs.

The five built-in templates ("Aurora", "Sunset", "Forest", "Midnight", "Ocean")
are intentionally elaborate — each uses multiple decorative shapes layered on a
distinct color palette so the output looks like a premium downloaded template.
Both the rendered slides and the inline preview thumbnails share the same color
math so the previews match what users get in the .pptx file.
"""
from __future__ import annotations

import asyncio
import io
import logging
import os
from typing import Tuple
from urllib.parse import quote

import httpx
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

from config import OUTPUTS_DIR, PREVIEWS_DIR

logger = logging.getLogger(__name__)

SLIDE_WIDTH_IN = 13.33
SLIDE_HEIGHT_IN = 7.5
PREVIEW_W = 800
PREVIEW_H = 450
PREVIEW_PPI = PREVIEW_W / SLIDE_WIDTH_IN  # ~60 px per inch


# --------------------------------------------------------------------------- #
# Color helpers                                                                #
# --------------------------------------------------------------------------- #

def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb(hex_color: str) -> RGBColor:
    r, g, b = _hex_to_rgb(hex_color)
    return RGBColor(r, g, b)


# --------------------------------------------------------------------------- #
# Font loading (cross-platform) for preview thumbnails                         #
# --------------------------------------------------------------------------- #

_FONT_BOLD_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:\\Windows\\Fonts\\arialbd.ttf",
]
_FONT_REGULAR_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
]


def _load_font(size: int, *, bold: bool):
    candidates = _FONT_BOLD_CANDIDATES if bold else _FONT_REGULAR_CANDIDATES
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


# --------------------------------------------------------------------------- #
# PPTX low-level helpers                                                       #
# --------------------------------------------------------------------------- #

def _add_rect(slide, left, top, width, height, fill_hex):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def _add_oval(slide, left, top, width, height, fill_hex):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def _add_rounded(slide, left, top, width, height, fill_hex):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill_hex)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def _add_textbox(slide, left, top, width, height, text, *, size, color_hex,
                 bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
                 font_name="Calibri"):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    tf.text = text
    for paragraph in tf.paragraphs:
        paragraph.alignment = align
        paragraph.space_after = Pt(4)
        paragraph.line_spacing = 1.1
        for run in paragraph.runs:
            run.font.name = font_name
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = _rgb(color_hex)
    return box


def _add_picture_safe(slide, image_bytes, left, top, width, height) -> bool:
    if not image_bytes:
        return False
    try:
        slide.shapes.add_picture(io.BytesIO(image_bytes), left, top,
                                 width=width, height=height)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not embed picture: %s", exc)
        return False


def _content_layout(top: float, bottom: float, with_image: bool):
    """Return (content_rect, image_rect_or_None) in inches.

    Both rects are tuples (left, top, width, height).
    """
    height = bottom - top
    if with_image:
        content = (0.55, top, 5.8, height)
        image = (6.85, top + 0.12, 5.75, height - 0.24)
        return content, image
    return (0.55, top, 12.0, height), None


def _page_number_box(slide, slide_data, total, color_hex):
    _add_textbox(
        slide, Inches(11.8), Inches(7), Inches(1.3), Inches(0.4),
        f"{slide_data['slide']} / {total}",
        size=12, color_hex=color_hex, align=PP_ALIGN.RIGHT, bold=True,
    )


def _is_title_only_slide(slide_data) -> bool:
    return not str(slide_data.get("content", "")).strip()


def _add_center_title(slide, title: str, color_hex: str):
    _add_textbox(
        slide,
        Inches(0.9),
        Inches(1.8),
        Inches(11.5),
        Inches(2.4),
        title,
        size=38,
        color_hex=color_hex,
        bold=True,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
    )


# --------------------------------------------------------------------------- #
# Pillow low-level helpers for previews                                        #
# --------------------------------------------------------------------------- #

def _in_to_px(inches: float) -> int:
    return int(round(inches * PREVIEW_PPI))


def _rect_px(rect_in):
    """Convert inches rect (l, t, w, h) → pixel box (x1, y1, x2, y2)."""
    l, t, w, h = rect_in
    return (_in_to_px(l), _in_to_px(t), _in_to_px(l + w), _in_to_px(t + h))


def _pv_rect(draw, rect_in, fill):
    draw.rectangle(_rect_px(rect_in), fill=fill)


def _pv_oval(draw, rect_in, fill):
    draw.ellipse(_rect_px(rect_in), fill=fill)


def _pv_rounded(draw, rect_in, fill, radius=20):
    draw.rounded_rectangle(_rect_px(rect_in), radius=radius, fill=fill)


def _new_preview(bg_hex: str) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (PREVIEW_W, PREVIEW_H), bg_hex)
    return img, ImageDraw.Draw(img, "RGBA")  # RGBA draw for alpha overlays


def _save_preview(img: Image.Image, name: str) -> None:
    img.save(os.path.join(PREVIEWS_DIR, name))


# --------------------------------------------------------------------------- #
# Template 1 — Aurora (dark navy + neon glow ovals)                            #
# --------------------------------------------------------------------------- #

AURORA = {
    "bg": "#0F172A",
    "glow_purple": "#6D28D9",
    "glow_pink": "#DB2777",
    "glow_cyan": "#0EA5E9",
    "accent_line": "#A78BFA",
    "title": "#FFFFFF",
    "content": "#CBD5E1",
    "page": "#F59E0B",
}


def _aurora_decor(slide):
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN), AURORA["bg"])
    _add_oval(slide, Inches(9.0), Inches(-1.2), Inches(5.5), Inches(5.5), AURORA["glow_purple"])
    _add_oval(slide, Inches(10.5), Inches(3.5), Inches(3.5), Inches(3.5), AURORA["glow_pink"])
    _add_oval(slide, Inches(-1.5), Inches(5.0), Inches(4.0), Inches(4.0), AURORA["glow_cyan"])
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(0.08), AURORA["accent_line"])


def _build_aurora(slide, slide_data, total, with_images):
    _aurora_decor(slide)
    if _is_title_only_slide(slide_data):
        _add_center_title(slide, slide_data["title"], AURORA["title"])
        _page_number_box(slide, slide_data, total, AURORA["page"])
        return
    _add_textbox(slide, Inches(0.5), Inches(0.6), Inches(9.5), Inches(1.4),
                 slide_data["title"], size=40, color_hex=AURORA["title"], bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
    _add_rect(slide, Inches(0.55), Inches(2.0), Inches(0.6), Inches(0.06), AURORA["accent_line"])

    has_image = with_images and bool(slide_data.get("image_bytes"))
    content_rect, image_rect = _content_layout(2.3, 6.9, has_image)
    cl, ct, cw, ch = content_rect
    _add_textbox(slide, Inches(cl), Inches(ct), Inches(cw), Inches(ch),
                 slide_data["content"], size=20, color_hex=AURORA["content"])
    if has_image and image_rect:
        il, it, iw, ih = image_rect
        _add_picture_safe(slide, slide_data["image_bytes"],
                          Inches(il), Inches(it), Inches(iw), Inches(ih))

    _page_number_box(slide, slide_data, total, AURORA["page"])


def _preview_aurora():
    img, draw = _new_preview(AURORA["bg"])
    # Glows with alpha for softer aurora feel in the preview.
    draw.ellipse(_rect_px((9.0, -1.2, 5.5, 5.5)), fill=(*_hex_to_rgb(AURORA["glow_purple"]), 230))
    draw.ellipse(_rect_px((10.5, 3.5, 3.5, 3.5)), fill=(*_hex_to_rgb(AURORA["glow_pink"]), 200))
    draw.ellipse(_rect_px((-1.5, 5.0, 4.0, 4.0)), fill=(*_hex_to_rgb(AURORA["glow_cyan"]), 220))
    _pv_rect(draw, (0, 0, SLIDE_WIDTH_IN, 0.08), AURORA["accent_line"])

    title_font = _load_font(38, bold=True)
    body_font = _load_font(18, bold=False)
    num_font = _load_font(14, bold=True)
    draw.text((30, 50), "Aurora Sarlavha", font=title_font, fill=AURORA["title"])
    _pv_rect(draw, (0.55, 2.0, 0.6, 0.06), AURORA["accent_line"])
    draw.text((30, 160), "Kontent matni shu yerda bo'ladi...", font=body_font, fill=AURORA["content"])
    for y, w in [(195, 540), (220, 460), (245, 500)]:
        draw.rectangle([30, y, 30 + w, y + 8], fill=(203, 213, 225, 90))
    draw.text((PREVIEW_W - 30, PREVIEW_H - 30), "1 / 10",
              font=num_font, fill=AURORA["page"], anchor="rm")
    _save_preview(img, "template_1.png")


# --------------------------------------------------------------------------- #
# Template 2 — Sunset (cream + coral semicircle + warm dots)                   #
# --------------------------------------------------------------------------- #

SUNSET = {
    "bg": "#FFF8F0",
    "coral_big": "#FF6B6B",
    "orange_med": "#FFA94D",
    "yellow_dot": "#FFD166",
    "divider": "#FFC9C9",
    "title": "#22223B",
    "content": "#4A4E69",
    "page": "#FF6B6B",
}


def _sunset_decor(slide):
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN), SUNSET["bg"])
    # Large coral semicircle in top-right (oval that extends off-canvas)
    _add_oval(slide, Inches(9.5), Inches(-2.5), Inches(6.5), Inches(6.5), SUNSET["coral_big"])
    _add_oval(slide, Inches(11.5), Inches(4.5), Inches(1.5), Inches(1.5), SUNSET["orange_med"])
    _add_oval(slide, Inches(0.4), Inches(6.5), Inches(0.45), Inches(0.45), SUNSET["yellow_dot"])
    _add_oval(slide, Inches(1.1), Inches(6.7), Inches(0.25), Inches(0.25), SUNSET["coral_big"])
    _add_rect(slide, Inches(0.4), Inches(2.1), Inches(2.0), Inches(0.06), SUNSET["divider"])


def _build_sunset(slide, slide_data, total, with_images):
    _sunset_decor(slide)
    if _is_title_only_slide(slide_data):
        _add_center_title(slide, slide_data["title"], SUNSET["title"])
        _page_number_box(slide, slide_data, total, SUNSET["page"])
        return
    _add_textbox(slide, Inches(0.4), Inches(0.6), Inches(9.0), Inches(1.4),
                 slide_data["title"], size=40, color_hex=SUNSET["title"], bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)

    has_image = with_images and bool(slide_data.get("image_bytes"))
    content_rect, image_rect = _content_layout(2.4, 6.9, has_image)
    cl, ct, cw, ch = content_rect
    _add_textbox(slide, Inches(cl), Inches(ct), Inches(cw), Inches(ch),
                 slide_data["content"], size=20, color_hex=SUNSET["content"])
    if has_image and image_rect:
        il, it, iw, ih = image_rect
        _add_picture_safe(slide, slide_data["image_bytes"],
                          Inches(il), Inches(it), Inches(iw), Inches(ih))

    _page_number_box(slide, slide_data, total, SUNSET["page"])


def _preview_sunset():
    img, draw = _new_preview(SUNSET["bg"])
    _pv_oval(draw, (9.5, -2.5, 6.5, 6.5), SUNSET["coral_big"])
    _pv_oval(draw, (11.5, 4.5, 1.5, 1.5), SUNSET["orange_med"])
    _pv_oval(draw, (0.4, 6.5, 0.45, 0.45), SUNSET["yellow_dot"])
    _pv_oval(draw, (1.1, 6.7, 0.25, 0.25), SUNSET["coral_big"])
    _pv_rect(draw, (0.4, 2.1, 2.0, 0.06), SUNSET["divider"])

    title_font = _load_font(38, bold=True)
    body_font = _load_font(18, bold=False)
    num_font = _load_font(14, bold=True)
    draw.text((30, 50), "Sunset Sarlavha", font=title_font, fill=SUNSET["title"])
    draw.text((30, 165), "Kontent matni shu yerda bo'ladi...", font=body_font, fill=SUNSET["content"])
    for y, w in [(200, 540), (225, 460), (250, 500)]:
        draw.rectangle([30, y, 30 + w, y + 8], fill="#D6D6E0")
    draw.text((PREVIEW_W - 30, PREVIEW_H - 30), "1 / 10",
              font=num_font, fill=SUNSET["page"], anchor="rm")
    _save_preview(img, "template_2.png")


# --------------------------------------------------------------------------- #
# Template 3 — Forest (beige + layered green organics)                         #
# --------------------------------------------------------------------------- #

FOREST = {
    "bg": "#F5F0E1",
    "dark_green": "#2F3E46",
    "med_green": "#52796F",
    "light_green": "#84A98C",
    "leaf": "#354F52",
    "title": "#2F3E46",
    "content": "#354F52",
    "page": "#52796F",
}


def _forest_decor(slide):
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN), FOREST["bg"])
    # Big rounded shape top-left
    _add_rounded(slide, Inches(-1.5), Inches(-1.0), Inches(7.0), Inches(3.4), FOREST["dark_green"])
    # Overlapping lighter green oval — gives organic, multi-layer feel
    _add_oval(slide, Inches(4.2), Inches(-0.8), Inches(3.0), Inches(3.0), FOREST["med_green"])
    _add_oval(slide, Inches(5.4), Inches(0.3), Inches(1.6), Inches(1.6), FOREST["light_green"])
    # Vertical accent line right edge
    _add_rect(slide, Inches(13.05), Inches(0.5), Inches(0.06), Inches(6.5), FOREST["dark_green"])
    # Bottom-right small leaf dots
    _add_oval(slide, Inches(11.5), Inches(6.7), Inches(0.35), Inches(0.35), FOREST["med_green"])
    _add_oval(slide, Inches(12.1), Inches(6.85), Inches(0.2), Inches(0.2), FOREST["light_green"])


def _build_forest(slide, slide_data, total, with_images):
    _forest_decor(slide)
    if _is_title_only_slide(slide_data):
        _add_center_title(slide, slide_data["title"], FOREST["title"])
        _page_number_box(slide, slide_data, total, FOREST["page"])
        return
    _add_textbox(slide, Inches(0.5), Inches(2.7), Inches(12), Inches(1.1),
                 slide_data["title"], size=40, color_hex=FOREST["title"], bold=True)

    has_image = with_images and bool(slide_data.get("image_bytes"))
    content_rect, image_rect = _content_layout(3.9, 6.9, has_image)
    cl, ct, cw, ch = content_rect
    _add_textbox(slide, Inches(cl), Inches(ct), Inches(cw), Inches(ch),
                 slide_data["content"], size=20, color_hex=FOREST["content"])
    if has_image and image_rect:
        il, it, iw, ih = image_rect
        _add_picture_safe(slide, slide_data["image_bytes"],
                          Inches(il), Inches(it), Inches(iw), Inches(ih))

    _page_number_box(slide, slide_data, total, FOREST["page"])


def _preview_forest():
    img, draw = _new_preview(FOREST["bg"])
    _pv_rounded(draw, (-1.5, -1.0, 7.0, 3.4), FOREST["dark_green"], radius=30)
    _pv_oval(draw, (4.2, -0.8, 3.0, 3.0), FOREST["med_green"])
    _pv_oval(draw, (5.4, 0.3, 1.6, 1.6), FOREST["light_green"])
    _pv_rect(draw, (13.05, 0.5, 0.06, 6.5), FOREST["dark_green"])
    _pv_oval(draw, (11.5, 6.7, 0.35, 0.35), FOREST["med_green"])
    _pv_oval(draw, (12.1, 6.85, 0.2, 0.2), FOREST["light_green"])

    title_font = _load_font(36, bold=True)
    body_font = _load_font(18, bold=False)
    num_font = _load_font(14, bold=True)
    draw.text((30, 195), "Forest Sarlavha", font=title_font, fill=FOREST["title"])
    draw.text((30, 270), "Kontent matni shu yerda bo'ladi...", font=body_font, fill=FOREST["content"])
    for y, w in [(305, 540), (330, 460), (355, 500)]:
        draw.rectangle([30, y, 30 + w, y + 8], fill="#9CA39E")
    draw.text((PREVIEW_W - 30, PREVIEW_H - 30), "1 / 10",
              font=num_font, fill=FOREST["page"], anchor="rm")
    _save_preview(img, "template_3.png")


# --------------------------------------------------------------------------- #
# Template 4 — Midnight Gold (luxury black + gold ornaments)                   #
# --------------------------------------------------------------------------- #

MIDNIGHT = {
    "bg": "#0A0A0A",
    "gold": "#D4AF37",
    "gold_soft": "#B8941E",
    "title": "#D4AF37",
    "content": "#F5F5DC",
    "page": "#D4AF37",
}


def _midnight_decor(slide):
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN), MIDNIGHT["bg"])
    # Top gold thin line
    _add_rect(slide, Inches(0.5), Inches(0.4), Inches(2.5), Inches(0.03), MIDNIGHT["gold"])
    # Gold rounded dot near title bar
    _add_oval(slide, Inches(0.5), Inches(0.6), Inches(0.18), Inches(0.18), MIDNIGHT["gold"])
    # Gold divider under title
    _add_rect(slide, Inches(0.5), Inches(2.0), Inches(1.2), Inches(0.05), MIDNIGHT["gold"])
    # Vertical gold line right edge
    _add_rect(slide, Inches(13.0), Inches(0.4), Inches(0.03), Inches(6.7), MIDNIGHT["gold_soft"])
    # Top-right gold rotated diamond (approximated with a rotated square via rounded rect)
    _add_rounded(slide, Inches(12.2), Inches(0.4), Inches(0.5), Inches(0.5), MIDNIGHT["gold"])
    # Bottom-left small dot trio
    for i, off in enumerate([0, 0.35, 0.7]):
        _add_oval(slide, Inches(0.5 + off), Inches(7.05), Inches(0.12), Inches(0.12), MIDNIGHT["gold"])


def _build_midnight(slide, slide_data, total, with_images):
    _midnight_decor(slide)
    if _is_title_only_slide(slide_data):
        _add_center_title(slide, slide_data["title"], MIDNIGHT["title"])
        _page_number_box(slide, slide_data, total, MIDNIGHT["page"])
        return
    _add_textbox(slide, Inches(0.5), Inches(0.85), Inches(11), Inches(1.1),
                 slide_data["title"], size=40, color_hex=MIDNIGHT["title"], bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)

    has_image = with_images and bool(slide_data.get("image_bytes"))
    content_rect, image_rect = _content_layout(2.3, 6.9, has_image)
    cl, ct, cw, ch = content_rect
    _add_textbox(slide, Inches(cl), Inches(ct), Inches(cw), Inches(ch),
                 slide_data["content"], size=20, color_hex=MIDNIGHT["content"])
    if has_image and image_rect:
        il, it, iw, ih = image_rect
        _add_picture_safe(slide, slide_data["image_bytes"],
                          Inches(il), Inches(it), Inches(iw), Inches(ih))

    _page_number_box(slide, slide_data, total, MIDNIGHT["page"])


def _preview_midnight():
    img, draw = _new_preview(MIDNIGHT["bg"])
    _pv_rect(draw, (0.5, 0.4, 2.5, 0.03), MIDNIGHT["gold"])
    _pv_oval(draw, (0.5, 0.6, 0.18, 0.18), MIDNIGHT["gold"])
    _pv_rect(draw, (0.5, 2.0, 1.2, 0.05), MIDNIGHT["gold"])
    _pv_rect(draw, (13.0, 0.4, 0.03, 6.7), MIDNIGHT["gold_soft"])
    _pv_rounded(draw, (12.2, 0.4, 0.5, 0.5), MIDNIGHT["gold"], radius=8)
    for off in [0, 0.35, 0.7]:
        _pv_oval(draw, (0.5 + off, 7.05, 0.12, 0.12), MIDNIGHT["gold"])

    title_font = _load_font(38, bold=True)
    body_font = _load_font(18, bold=False)
    num_font = _load_font(14, bold=True)
    draw.text((30, 65), "Midnight Sarlavha", font=title_font, fill=MIDNIGHT["title"])
    draw.text((30, 160), "Kontent matni shu yerda bo'ladi...", font=body_font, fill=MIDNIGHT["content"])
    for y, w in [(195, 540), (220, 460), (245, 500)]:
        draw.rectangle([30, y, 30 + w, y + 8], fill="#5A5A4A")
    draw.text((PREVIEW_W - 30, PREVIEW_H - 30), "1 / 10",
              font=num_font, fill=MIDNIGHT["page"], anchor="rm")
    _save_preview(img, "template_4.png")


# --------------------------------------------------------------------------- #
# Template 5 — Ocean (light sky + stacked teal wave shapes)                    #
# --------------------------------------------------------------------------- #

OCEAN = {
    "bg": "#F0F9FF",
    "wave_dark": "#0E7490",
    "wave_med": "#0891B2",
    "wave_light": "#22D3EE",
    "accent_dark": "#0C4A6E",
    "dot_blue": "#38BDF8",
    "title": "#0C4A6E",
    "content": "#334155",
    "page": "#0E7490",
}


def _ocean_decor(slide):
    _add_rect(slide, Inches(0), Inches(0), Inches(SLIDE_WIDTH_IN), Inches(SLIDE_HEIGHT_IN), OCEAN["bg"])
    # Three stacked wave-like ovals at the bottom; each oval is wider than the slide
    # so only its top arc shows, creating a wave layered effect.
    _add_oval(slide, Inches(-3.0), Inches(5.6), Inches(20.0), Inches(5.0), OCEAN["wave_light"])
    _add_oval(slide, Inches(-4.0), Inches(6.1), Inches(22.0), Inches(5.0), OCEAN["wave_med"])
    _add_oval(slide, Inches(-5.0), Inches(6.7), Inches(24.0), Inches(5.0), OCEAN["wave_dark"])
    # Geometric square in top-right
    _add_rect(slide, Inches(12.0), Inches(0.5), Inches(0.7), Inches(0.7), OCEAN["accent_dark"])
    # Small floating dots
    _add_oval(slide, Inches(11.2), Inches(1.6), Inches(0.22), Inches(0.22), OCEAN["dot_blue"])
    _add_oval(slide, Inches(12.6), Inches(1.9), Inches(0.14), Inches(0.14), OCEAN["wave_med"])


def _build_ocean(slide, slide_data, total, with_images):
    _ocean_decor(slide)
    if _is_title_only_slide(slide_data):
        _add_center_title(slide, slide_data["title"], OCEAN["title"])
        _page_number_box(slide, slide_data, total, "#FFFFFF")
        return
    _add_textbox(slide, Inches(0.5), Inches(0.6), Inches(11.0), Inches(1.4),
                 slide_data["title"], size=40, color_hex=OCEAN["title"], bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
    _add_rect(slide, Inches(0.55), Inches(2.0), Inches(0.6), Inches(0.06), OCEAN["wave_med"])

    has_image = with_images and bool(slide_data.get("image_bytes"))
    content_rect, image_rect = _content_layout(2.3, 5.6, has_image)
    cl, ct, cw, ch = content_rect
    _add_textbox(slide, Inches(cl), Inches(ct), Inches(cw), Inches(ch),
                 slide_data["content"], size=20, color_hex=OCEAN["content"])
    if has_image and image_rect:
        il, it, iw, ih = image_rect
        _add_picture_safe(slide, slide_data["image_bytes"],
                          Inches(il), Inches(it), Inches(iw), Inches(ih))

    _add_textbox(slide, Inches(11.8), Inches(7.05), Inches(1.3), Inches(0.4),
                 f"{slide_data['slide']} / {total}",
                 size=12, color_hex="#FFFFFF", bold=True, align=PP_ALIGN.RIGHT)


def _preview_ocean():
    img, draw = _new_preview(OCEAN["bg"])
    _pv_oval(draw, (-3.0, 5.6, 20.0, 5.0), OCEAN["wave_light"])
    _pv_oval(draw, (-4.0, 6.1, 22.0, 5.0), OCEAN["wave_med"])
    _pv_oval(draw, (-5.0, 6.7, 24.0, 5.0), OCEAN["wave_dark"])
    _pv_rect(draw, (12.0, 0.5, 0.7, 0.7), OCEAN["accent_dark"])
    _pv_oval(draw, (11.2, 1.6, 0.22, 0.22), OCEAN["dot_blue"])
    _pv_oval(draw, (12.6, 1.9, 0.14, 0.14), OCEAN["wave_med"])

    title_font = _load_font(38, bold=True)
    body_font = _load_font(18, bold=False)
    num_font = _load_font(14, bold=True)
    draw.text((30, 50), "Ocean Sarlavha", font=title_font, fill=OCEAN["title"])
    _pv_rect(draw, (0.55, 2.0, 0.6, 0.06), OCEAN["wave_med"])
    draw.text((30, 160), "Kontent matni shu yerda bo'ladi...", font=body_font, fill=OCEAN["content"])
    for y, w in [(195, 540), (220, 460), (245, 500)]:
        draw.rectangle([30, y, 30 + w, y + 8], fill="#9DB2C9")
    draw.text((PREVIEW_W - 30, PREVIEW_H - 30), "1 / 10",
              font=num_font, fill="#FFFFFF", anchor="rm")
    _save_preview(img, "template_5.png")


# --------------------------------------------------------------------------- #
# Public dispatch                                                              #
# --------------------------------------------------------------------------- #

_TEMPLATE_BUILDERS = {
    1: _build_aurora,
    2: _build_sunset,
    3: _build_forest,
    4: _build_midnight,
    5: _build_ocean,
}

_PREVIEW_RENDERERS = [
    _preview_aurora,
    _preview_sunset,
    _preview_forest,
    _preview_midnight,
    _preview_ocean,
]


async def generate_all_previews() -> None:
    await asyncio.to_thread(_generate_all_previews_sync)


def _generate_all_previews_sync() -> None:
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    for render in _PREVIEW_RENDERERS:
        render()


# --------------------------------------------------------------------------- #
# Image fetching (Pollinations AI — free, no key) with throttling + retry      #
# --------------------------------------------------------------------------- #

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
POLLINATIONS_MODEL = "turbo"
IMAGE_REQUEST_TIMEOUT_SECONDS = 90
IMAGE_FETCH_CONCURRENCY = 2
IMAGE_RETRY_ATTEMPTS = 4
IMAGE_RETRY_BACKOFF_SECONDS = 4.0
IMAGE_W = 768
IMAGE_H = 576


async def _fetch_image(prompt: str, seed: int) -> bytes | None:
    if not prompt:
        return None

    url = POLLINATIONS_URL.format(prompt=quote(prompt))
    params = {
        "width": IMAGE_W,
        "height": IMAGE_H,
        "nologo": "true",
        "seed": seed,
        "model": POLLINATIONS_MODEL,
    }

    backoff = IMAGE_RETRY_BACKOFF_SECONDS
    for attempt in range(1, IMAGE_RETRY_ATTEMPTS + 1):
        try:
            async with httpx.AsyncClient(timeout=IMAGE_REQUEST_TIMEOUT_SECONDS) as client:
                resp = await client.get(url, params=params)

                if resp.status_code == 429:
                    logger.info(
                        "Pollinations 429 for %r (attempt %d/%d); waiting %.1fs",
                        prompt, attempt, IMAGE_RETRY_ATTEMPTS, backoff,
                    )
                    await asyncio.sleep(backoff)
                    backoff *= 2
                    continue

                resp.raise_for_status()
                content = resp.content

                if not content or len(content) < 1024:
                    logger.warning("Image too small for %r (%d bytes)", prompt, len(content))
                    if attempt < IMAGE_RETRY_ATTEMPTS:
                        await asyncio.sleep(backoff)
                        backoff *= 2
                        continue
                    return None

                with Image.open(io.BytesIO(content)) as im:
                    im.load()
                    out = io.BytesIO()
                    im.convert("RGB").save(out, format="PNG")
                    return out.getvalue()

        except Exception as exc:  # noqa: BLE001 — best effort
            logger.warning(
                "Image fetch attempt %d/%d failed for %r: %s",
                attempt, IMAGE_RETRY_ATTEMPTS, prompt, exc,
            )
            if attempt < IMAGE_RETRY_ATTEMPTS:
                await asyncio.sleep(backoff)
                backoff *= 2

    logger.warning("Giving up on image for %r after %d attempts", prompt, IMAGE_RETRY_ATTEMPTS)
    return None


async def fetch_images_for_slides(slides: list) -> None:
    sem = asyncio.Semaphore(IMAGE_FETCH_CONCURRENCY)

    async def _one(slide: dict, seed: int):
        prompt = slide.get("image_prompt", "")
        if not prompt:
            slide["image_bytes"] = None
            return
        async with sem:
            slide["image_bytes"] = await _fetch_image(prompt, seed)

    tasks = [_one(slide, 1000 + idx) for idx, slide in enumerate(slides)]
    await asyncio.gather(*tasks)


# --------------------------------------------------------------------------- #
# Presentation assembly                                                        #
# --------------------------------------------------------------------------- #

async def create_presentation(slides: list, template_id: int, topic: str,
                              with_images: bool = False) -> str:
    return await asyncio.to_thread(
        _create_presentation_sync, slides, template_id, topic, with_images
    )


def _create_presentation_sync(slides: list, template_id: int, topic: str,
                              with_images: bool) -> str:
    os.makedirs(OUTPUTS_DIR, exist_ok=True)

    builder = _TEMPLATE_BUILDERS.get(template_id)
    if builder is None:
        raise ValueError(f"Unknown template id: {template_id}")

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH_IN)
    prs.slide_height = Inches(SLIDE_HEIGHT_IN)

    total = len(slides)
    blank_layout = prs.slide_layouts[6]

    for slide_data in slides:
        slide = prs.slides.add_slide(blank_layout)
        builder(slide, slide_data, total, with_images)

    safe_topic = topic[:20].replace(" ", "_").replace("/", "_") or "presentation"
    output_path = os.path.join(OUTPUTS_DIR, f"{safe_topic}_{total}slides.pptx")
    prs.save(output_path)
    return output_path
