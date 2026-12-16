# -*- coding: utf-8 -*-
"""
word_kit.py — Global reusable toolkit for the `word-beautifier` skill.
Battle-tested on Windows with WPS Office / Microsoft Word + python-docx + Pillow + PyMuPDF.

CLI usage:
  python word_kit.py extract <src.docx> <out_dir>
  python word_kit.py cutout <src_logo.png> <out_logo.png> [--mode auto|oval|light]
  python word_kit.py style-photos <media_meta.json> <out_dir>
  python word_kit.py audit <target.docx> <out_pdf> <preview_dir> [--anchors anchors.json]
"""
import os, re, sys, json, zipfile, argparse
import xml.etree.ElementTree as ET
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

import docx
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

A4_W, A4_H = 1654, 2339  # A4 @ 200 DPI
MM_TO_DXA = 56.6929134
MM_TO_EMU = 36000

FONT_CN = "微软雅黑"
FONT_KAI = "楷体"
FONT_EN = "Georgia"
FONT_NUM = "Bahnschrift"

DEFAULT_PALETTE = {
    "primary": "0B4EA2",
    "deep": "083675",
    "secondary": "0E9AA7",
    "accent": "159B56",
    "gold": "D49A3A",
    "ice": "EFF8FC",
    "mint": "EDF9F3",
    "mint_line": "8AD3B0",
    "cyan_soft": "EBF7F8",
    "cyan_line": "9AD2D8",
    "line": "C5DFEA",
    "ink": "1B2D3E",
    "slate": "4F667A",
    "white": "FFFFFF",
}

def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def hex_to_rgbcolor(h):
    r, g, b = hex_to_rgb(h)
    return RGBColor(r, g, b)

def mm_to_dxa(mm_val):
    return int(round(mm_val * MM_TO_DXA))

def find_font(candidates, size):
    font_dirs = [r'C:\Windows\Fonts', os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts')]
    for name in candidates:
        for d in font_dirs:
            p = os.path.join(d, name)
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
    return ImageFont.load_default()

# ==============================================================================
# 1. Source DOCX Extractor & Media Optimizer
# ==============================================================================
def extract_docx_package(src_docx, out_dir, max_side=1800, quality=88):
    """Extracts text structure, EXIF-corrected optimized photos, media_meta.json, and 6x3 contact sheets."""
    raw_dir = os.path.join(out_dir, 'raw_media')
    opt_dir = os.path.join(out_dir, 'opt_media')
    sheet_dir = os.path.join(out_dir, 'contact_sheets')
    for d in (raw_dir, opt_dir, sheet_dir):
        os.makedirs(d, exist_ok=True)

    meta = {}
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

    with zipfile.ZipFile(src_docx) as z:
        for n in z.namelist():
            if n.startswith('word/media/'):
                fn = os.path.basename(n)
                raw_p = os.path.join(raw_dir, fn)
                with open(raw_p, 'wb') as f:
                    f.write(z.read(n))
                with Image.open(raw_p) as im:
                    im2 = ImageOps.exif_transpose(im)
                    w, h = im2.size
                    if im2.mode in ('RGBA', 'LA', 'P'):
                        bg = Image.new('RGB', im2.size, (255, 255, 255))
                        rgba = im2.convert('RGBA')
                        bg.paste(rgba, mask=rgba.split()[-1])
                        im_save = bg
                    else:
                        im_save = im2.convert('RGB')
                    if max(im_save.size) > max_side:
                        im_save.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
                    opt_p = os.path.join(opt_dir, os.path.splitext(fn)[0] + '.jpg')
                    im_save.save(opt_p, 'JPEG', quality=quality, optimize=True, progressive=True)
                    meta[fn] = {
                        'w': w, 'h': h, 'ratio': round(w / h, 3),
                        'opt_path': opt_p,
                        'opt_kb': round(os.path.getsize(opt_p) / 1024, 1),
                    }

        rid_map = {}
        if 'word/_rels/document.xml.rels' in z.namelist():
            for rel in ET.fromstring(z.read('word/_rels/document.xml.rels')):
                rid_map[rel.attrib.get('Id')] = rel.attrib.get('Target')

        root = ET.fromstring(z.read('word/document.xml'))
        body = root.find(W + 'body')
        lines = []
        for idx, child in enumerate(body):
            tag = child.tag.replace(W, '')
            if tag == 'p':
                txt = ''.join(t.text for t in child.iter(W + 't') if t.text)
                imgs = [os.path.basename(rid_map.get(b.attrib.get(R + 'embed'), '?')) for b in child.iter(A + 'blip')]
                if txt or imgs:
                    lines.append(f'[{idx:03d} P] {txt}' + (f' <<IMGS:{imgs}>>' if imgs else ''))
            elif tag == 'tbl':
                rows = child.findall(W + 'tr')
                lines.append(f'[{idx:03d} TBL rows={len(rows)}]')
                for ri, tr in enumerate(rows):
                    cells = [''.join(t.text for t in tc.iter(W + 't') if t.text).strip() for tc in tr.findall(W + 'tc')]
                    lines.append(f'  R{ri}: ' + ' | '.join(cells))

    meta_path = os.path.join(out_dir, 'media_meta.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    outline_path = os.path.join(out_dir, 'source_outline.txt')
    with open(outline_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    # Build 6x3 contact sheets
    def _num_key(k):
        m = re.search(r'(\d+)', k)
        return int(m.group(1)) if m else 999
    keys = sorted(meta.keys(), key=_num_key)
    for s_idx in range(0, len(keys), 18):
        chunk = keys[s_idx:s_idx + 18]
        cw, ch = 280, 220
        sheet = Image.new('RGB', (6 * cw, 3 * ch), (244, 248, 252))
        d = ImageDraw.Draw(sheet)
        for i, k in enumerate(chunk):
            r, c = divmod(i, 6)
            x0, y0 = c * cw, r * ch
            im = Image.open(meta[k]['opt_path'])
            im.thumbnail((cw - 16, ch - 36), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0 + (cw - im.width) // 2, y0 + 26 + (ch - 36 - im.height) // 2))
            d.rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + 24], fill=(11, 78, 162))
            d.text((x0 + 10, y0 + 7), f"{k} ({meta[k]['ratio']:.2f})", fill=(255, 255, 255))
        sheet.save(os.path.join(sheet_dir, f'sheet_{s_idx // 18 + 1}.jpg'), 'JPEG', quality=85)

    print(f"Extracted {len(keys)} images, {len(lines)} text blocks -> {out_dir}")
    return meta_path, outline_path

# ==============================================================================
# 2. Emblem Cutout & Rounded-Shadow Photo Styling
# ==============================================================================
def cutout_emblem(src_path, out_path, mode="auto", tol=34, ring_rgb=(11, 78, 162)):
    """
    Removes solid exterior background (red/white/gray/colored) from university/college/org logos
    via corner BFS flood-fill while preserving interior whites intact.
    """
    im = Image.open(src_path).convert('RGBA')
    arr = np.array(im)
    h, w, _ = arr.shape
    corner = arr[2, 2, :3].astype(int)
    dist = np.sqrt(np.sum((arr[:, :, :3].astype(int) - corner) ** 2, axis=2))
    is_bg = dist < tol

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if is_bg[sy, sx]:
            visited[sy, sx] = True
            q.append((sx, sy))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((nx, ny))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    ys, xs = np.where(alpha > 0)
    if len(ys) == 0:
        im.save(out_path, 'PNG')
        return out_path
    y0, y1 = max(0, ys.min() - 1), min(h, ys.max() + 2)
    x0, x1 = max(0, xs.min() - 1), min(w, xs.max() + 2)
    out = arr.copy()
    out[:, :, 3] = alpha
    crop = Image.fromarray(out[y0:y1, x0:x1], 'RGBA')

    # Upscale small emblems smoothly
    if max(crop.size) < 420:
        crop = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.LANCZOS)

    if mode == "oval":
        cw, ch = crop.size
        mask = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mask).ellipse([2, 2, cw - 3, ch - 3], fill=255)
        ca = np.array(crop)
        ca[:, :, 3] = np.minimum(ca[:, :, 3], np.array(mask))
        crop = Image.fromarray(ca, 'RGBA')
        ring = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse([2, 2, cw - 3, ch - 3], outline=ring_rgb + (210,), width=4)
        crop = Image.alpha_composite(crop, ring)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    crop.save(out_path, 'PNG')
    print(f"Saved cutout emblem -> {out_path} {crop.size}")
    return out_path

def style_photo_rounded(src_path, out_path, bg_rgb=(247, 252, 254), shadow_rgb=(11, 78, 162), rim_rgb=(176, 218, 228)):
    """Adds subtle magazine rounded corners, crisp white rim, and soft drop shadow to any photo."""
    im = Image.open(src_path).convert('RGBA')
    w, h = im.size
    rad = max(14, min(32, int(min(w, h) * 0.028)))
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=rad, fill=255)
    im.putalpha(mask)

    pad = max(14, int(min(w, h) * 0.018))
    cw, ch = w + pad * 2, h + pad * 2
    canvas = Image.new('RGBA', (cw, ch), bg_rgb + (255,))

    sh = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    off = max(4, pad // 3)
    ImageDraw.Draw(sh).rounded_rectangle(
        [pad + off // 2, pad + off, pad + w + off // 2, pad + h + off],
        radius=rad + 2, fill=shadow_rgb + (34,)
    )
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(6, pad // 2)))
    canvas = Image.alpha_composite(canvas, sh)

    rim = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    bw = max(4, int(min(w, h) * 0.005))
    ImageDraw.Draw(rim).rounded_rectangle(
        [pad - bw, pad - bw, pad + w + bw, pad + h + bw],
        radius=rad + bw, fill=(255, 255, 255, 255), outline=rim_rgb + (220,), width=max(2, bw // 2)
    )
    canvas = Image.alpha_composite(canvas, rim)
    canvas.paste(im, (pad, pad), im)
    canvas.convert('RGB').save(out_path, 'JPEG', quality=88, optimize=True, progressive=True)
    return cw, ch

def style_photos_batch(meta_json_path, out_dir, bg_rgb=(247, 252, 254)):
    os.makedirs(out_dir, exist_ok=True)
    with open(meta_json_path, 'r', encoding='utf-8') as f:
        meta = json.load(f)
    styled = {}
    for fn, info in meta.items():
        out_p = os.path.join(out_dir, os.path.splitext(fn)[0] + '_styled.jpg')
        cw, ch = style_photo_rounded(info['opt_path'], out_p, bg_rgb=bg_rgb)
        styled[fn] = {'path': out_p, 'w': cw, 'h': ch, 'ratio': round(cw / ch, 3)}
    out_meta = os.path.join(out_dir, 'styled_media_meta.json')
    with open(out_meta, 'w', encoding='utf-8') as f:
        json.dump(styled, f, ensure_ascii=False, indent=2)
    print(f"Styled {len(styled)} photos -> {out_meta}")
    return out_meta

# ==============================================================================
# 3. Master Background Compositors & Typography Helpers (Zero Tofu Boxes!)
# ==============================================================================
def draw_centered_text(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    tb = draw.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text((x0 + (x1 - x0 - tw) / 2 - tb[0], y0 + (y1 - y0 - th) / 2 - tb[1]), text, font=font, fill=fill)

def draw_gradient_text(canvas_rgba, pos, text, font, c_left, c_right, stroke_color=(255, 255, 255, 235), stroke_w=4, shadow=True):
    """Renders horizontal-gradient display text cleanly. Avoid spaces in Source Han Serif Heavy by calling per token."""
    W, H = canvas_rgba.size
    tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    tb = ImageDraw.Draw(tmp).textbbox(pos, text, font=font)
    pad = 24
    bx0, by0 = max(0, tb[0] - pad), max(0, tb[1] - pad)
    bx1, by1 = min(W, tb[2] + pad), min(H, tb[3] + pad)
    bw, bh = bx1 - bx0, by1 - by0
    if bw <= 0 or bh <= 0:
        return canvas_rgba
    if shadow:
        sh = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pos[0] - bx0 + 3, pos[1] - by0 + 6), text, font=font, fill=(10, 58, 120, 52))
        canvas_rgba.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)), (bx0, by0))
    if stroke_w > 0:
        st = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(st).text((pos[0] - bx0, pos[1] - by0), text, font=font, fill=stroke_color, stroke_width=stroke_w, stroke_fill=stroke_color)
        canvas_rgba.alpha_composite(st, (bx0, by0))
    mask = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(mask).text((pos[0] - bx0, pos[1] - by0), text, font=font, fill=255)
    grad = np.zeros((bh, bw, 4), dtype=np.uint8)
    tx = np.linspace(0, 1, bw)[None, :]
    for ch in range(3):
        grad[:, :, ch] = np.clip(c_left[ch] * (1 - tx) + c_right[ch] * tx, 0, 255).astype(np.uint8)
    grad[:, :, 3] = np.array(mask)
    canvas_rgba.alpha_composite(Image.fromarray(grad, 'RGBA'), (bx0, by0))
    return canvas_rgba

def make_circular_inset(photo_path, diameter, border_w=9, ring_rgb=(14, 154, 167)):
    im = Image.open(photo_path).convert('RGB')
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w - side) // 2, max(0, int((h - side) * 0.35)), (w - side) // 2 + side, max(0, int((h - side) * 0.35)) + side))
    im = im.resize((diameter, diameter), Image.Resampling.LANCZOS)
    out_s = diameter + border_w * 2 + 24
    canvas = Image.new('RGBA', (out_s, out_s), (0, 0, 0, 0))
    sh = Image.new('RGBA', (out_s, out_s), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([12, 16, out_s - 12, out_s - 8], fill=(11, 78, 162, 55))
    canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(9)))
    ring = Image.new('RGBA', (out_s, out_s), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([12, 12, out_s - 12, out_s - 12], fill=(255, 255, 255, 248), outline=ring_rgb + (210,), width=4)
    canvas = Image.alpha_composite(canvas, ring)
    mask = Image.new('L', (diameter, diameter), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, diameter - 1, diameter - 1], fill=255)
    im_rgba = im.convert('RGBA')
    im_rgba.putalpha(mask)
    canvas.paste(im_rgba, (12 + border_w, 12 + border_w), im_rgba)
    return canvas

def compose_page_stationery(ai_page_bg, out_path, emblem1_path=None, emblem2_path=None, watermark_path=None, accent_rgb=(14, 154, 167)):
    """Composes exact A4 inner-page stationery with frosted header bar, optional dual emblems, 4.5% watermark, and bottom page-number white pill."""
    bg = Image.open(ai_page_bg).convert('RGB').resize((A4_W, A4_H), Image.Resampling.LANCZOS).convert('RGBA')
    if watermark_path and os.path.exists(watermark_path):
        wm = Image.open(watermark_path).convert('RGBA').resize((620, 620), Image.Resampling.LANCZOS)
        wa = np.array(wm)
        wa[:, :, 3] = (wa[:, :, 3].astype(np.float32) * 0.048).astype(np.uint8)
        bg.alpha_composite(Image.fromarray(wa, 'RGBA'), ((A4_W - 620) // 2, (A4_H - 620) // 2))

    ov = Image.new('RGBA', (A4_W, A4_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([118, 96, A4_W - 118, 152], radius=26, fill=(255, 255, 255, 212), outline=accent_rgb + (130,), width=2)
    d.rounded_rectangle([A4_W // 2 - 190, 2212, A4_W // 2 + 190, 2274], radius=31, fill=(255, 255, 255, 236), outline=accent_rgb + (175,), width=2)
    bg = Image.alpha_composite(bg, ov)

    x_cur = 132
    for ep in (emblem1_path, emblem2_path):
        if ep and os.path.exists(ep):
            em = Image.open(ep).convert('RGBA')
            eh = 46
            ew = int(em.width * eh / em.height)
            em = em.resize((ew, eh), Image.Resampling.LANCZOS)
            bg.alpha_composite(em, (x_cur, 101))
            x_cur += ew + 10

    bg.convert('RGB').save(out_path, 'JPEG', quality=90, optimize=True)
    return out_path

# ==============================================================================
# 4. OpenXML Full-Bleed & Editorial Primitives
# ==============================================================================
def attach_full_bleed_page_bg(header_obj, img_path, page_w_mm=210.0, page_h_mm=297.0):
    """Anchors a full-bleed A4 image strictly behind document content (behindDoc=1, wrapNone, page-relative 0,0)."""
    p = header_obj.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = Pt(1)
    run = p.add_run()
    run.add_picture(img_path, width=Mm(page_w_mm), height=Mm(page_h_mm))
    drawing = run._r.find(qn('w:drawing'))
    inline = drawing.find(qn('wp:inline'))
    cx, cy = str(int(round(page_w_mm * MM_TO_EMU))), str(int(round(page_h_mm * MM_TO_EMU)))
    anchor = parse_xml(
        f'<wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        f'distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="0" '
        f'behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:wrapNone/></wp:anchor>'
    )
    for tag in ('wp:docPr', 'wp:cNvGraphicFramePr', 'a:graphic'):
        el = inline.find(qn(tag))
        if el is not None:
            anchor.append(el)
    drawing.remove(inline)
    drawing.append(anchor)

def set_run_font(run, cn=FONT_CN, en=FONT_CN, size_pt=9.6, bold=False, italic=False, color=RGBColor(0x1B, 0x2D, 0x3E), spacing_twips=None):
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = en
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:ascii'), en)
    rFonts.set(qn('w:hAnsi'), en)
    rFonts.set(qn('w:eastAsia'), cn)
    rFonts.set(qn('w:cs'), en)
    if spacing_twips is not None:
        sp = rPr.find(qn('w:spacing'))
        if sp is None:
            sp = OxmlElement('w:spacing')
            rPr.append(sp)
        sp.set(qn('w:val'), str(spacing_twips))

def add_styled_run(p, text, **kw):
    r = p.add_run(text)
    set_run_font(r, **kw)
    return r

def set_p_spacing(p, before=0, after=0, line=None, line_rule='auto', first_indent_pt=None, keep_next=False, align=None):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line is not None:
        pf.line_spacing = Pt(line) if line_rule == 'exact' else line
    if first_indent_pt is not None:
        pf.first_line_indent = Pt(first_indent_pt)
    pf.keep_with_next = keep_next
    if align is not None:
        p.alignment = align

def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:shd')):
        tcPr.remove(old)
    if fill_hex is not None:
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=75, bottom=75, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:tcMar')):
        tcPr.remove(old)
    tcMar = OxmlElement('w:tcMar')
    for side, val in (('top', top), ('bottom', bottom), ('left', left), ('right', right)):
        n = OxmlElement(f'w:{side}')
        n.set(qn('w:w'), str(val))
        n.set(qn('w:type'), 'dxa')
        tcMar.append(n)
    tcPr.append(tcMar)

def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn('w:tcBorders')):
        tcPr.remove(old)
    tb = OxmlElement('w:tcBorders')
    for side, spec in (('top', top), ('bottom', bottom), ('left', left), ('right', right)):
        el = OxmlElement(f'w:{side}')
        if spec is None or spec == 'none':
            el.set(qn('w:val'), 'nil')
        else:
            val, sz, color = spec
            el.set(qn('w:val'), val)
            el.set(qn('w:sz'), str(sz))
            el.set(qn('w:space'), '0')
            el.set(qn('w:color'), color)
        tb.append(el)
    tcPr.append(tb)

def make_fixed_table(container, rows, cols, col_widths_mm, align=WD_TABLE_ALIGNMENT.CENTER):
    """Cross-container fixed-width borderless table (compatible with Document, _Header, _Footer, and _Cell)."""
    try:
        tbl = container.add_table(rows=rows, cols=cols)
    except TypeError:
        tbl = container.add_table(rows=rows, cols=cols, width=Mm(sum(col_widths_mm)))
    tbl.alignment = align
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    for tag in ('w:tblBorders', 'w:tblW', 'w:tblLayout', 'w:tblCellMar'):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/></w:tblBorders>'
    ))
    tblW = OxmlElement('w:tblW')
    tblW.set(qn('w:w'), str(sum(mm_to_dxa(w) for w in col_widths_mm)))
    tblW.set(qn('w:type'), 'dxa')
    tblPr.append(tblW)
    tl = OxmlElement('w:tblLayout')
    tl.set(qn('w:type'), 'fixed')
    tblPr.append(tl)
    tblPr.append(parse_xml(
        f'<w:tblCellMar {nsdecls("w")}><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
        '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
    ))
    tblGrid = tbl._tbl.tblGrid
    for old in list(tblGrid):
        tblGrid.remove(old)
    for w_mm in col_widths_mm:
        gc = OxmlElement('w:gridCol')
        gc.set(qn('w:w'), str(mm_to_dxa(w_mm)))
        tblGrid.append(gc)
    for tr in tbl.rows:
        trPr = tr._tr.get_or_add_trPr()
        if trPr.find(qn('w:cantSplit')) is None:
            trPr.append(OxmlElement('w:cantSplit'))
        for ci, cell in enumerate(tr.cells):
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn('w:tcW')):
                tcPr.remove(old)
            tcW = OxmlElement('w:tcW')
            tcW.set(qn('w:w'), str(mm_to_dxa(col_widths_mm[ci])))
            tcW.set(qn('w:type'), 'dxa')
            tcPr.append(tcW)
    return tbl

def add_field(p, field_name, size_pt=8.5, bold=True, color=RGBColor(0x0B, 0x4E, 0xA2)):
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), f' {field_name} ')
    r = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rf = OxmlElement('w:rFonts')
    rf.set(qn('w:ascii'), FONT_NUM)
    rf.set(qn('w:hAnsi'), FONT_NUM)
    rf.set(qn('w:eastAsia'), FONT_CN)
    rPr.append(rf)
    if bold:
        rPr.append(OxmlElement('w:b'))
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), str(int(size_pt * 2)))
    rPr.append(sz)
    col = OxmlElement('w:color')
    col.set(qn('w:val'), str(color))
    rPr.append(col)
    r.append(rPr)
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    p._p.append(fld)

def add_styled_photo_row(container, img_paths_and_ratios, fig_num=None, fig_desc="", total_w_mm=178.0, max_h_mm=72.0, gap_mm=3.2, after=5.0, accent_rgb=RGBColor(0x0E, 0x9A, 0xA7)):
    """Renders 1..N photos in one mathematically equal-height horizontal row."""
    n = len(img_paths_and_ratios)
    ratios = [r for _, r in img_paths_and_ratios]
    row_h = min(max_h_mm, (total_w_mm - (n - 1) * gap_mm) / sum(ratios))
    ws = [row_h * r for r in ratios]
    col_ws = []
    for i in range(n):
        col_ws.append(ws[i])
        if i < n - 1:
            col_ws.append(gap_mm)
    tbl = make_fixed_table(container, 1, len(col_ws), col_ws)
    for i in range(n):
        c = tbl.rows[0].cells[i * 2]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(c, 0, 0, 0, 0)
        set_cell_borders(c)
        p = c.paragraphs[0]
        set_p_spacing(p, 0, 0, keep_next=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        p.add_run().add_picture(img_paths_and_ratios[i][0], width=Mm(ws[i]))
        if i < n - 1:
            gc = tbl.rows[0].cells[i * 2 + 1]
            set_cell_margins(gc, 0, 0, 0, 0)
            set_cell_borders(gc)
            set_p_spacing(gc.paragraphs[0], 0, 0, keep_next=True)
    if fig_num:
        pc = container.add_paragraph()
        set_p_spacing(pc, 2, after, line=1.22, align=WD_ALIGN_PARAGRAPH.CENTER)
        add_styled_run(pc, f"◆  {fig_num}  ", cn=FONT_CN, en=FONT_NUM, size_pt=8.3, bold=True, color=accent_rgb)
        add_styled_run(pc, fig_desc, cn=FONT_CN, en=FONT_CN, size_pt=8.3, color=RGBColor(0x4F, 0x66, 0x7A))

# ==============================================================================
# 5. WPS / Word COM Real PDF Export, Page Audit & 6-up Preview Sheet Generator
# ==============================================================================
def export_pdf_via_office(docx_path, pdf_path):
    import win32com.client
    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except Exception:
            pass
    app = None
    for progid in ('Kwps.Application', 'Word.Application'):
        try:
            app = win32com.client.DispatchEx(progid)
            break
        except Exception:
            continue
    if app is None:
        raise RuntimeError("Neither WPS nor MS Word COM automation is available on this machine.")
    try:
        app.Visible = False
        app.DisplayAlerts = 0
        doc = app.Documents.Open(os.path.abspath(docx_path), ReadOnly=True)
        try:
            doc.Fields.Update()
            for sec in doc.Sections:
                for idx in (1, 2, 3):
                    try:
                        sec.Footers(idx).Range.Fields.Update()
                    except Exception:
                        pass
        except Exception:
            pass
        if hasattr(doc, 'SaveAs2'):
            doc.SaveAs2(os.path.abspath(pdf_path), FileFormat=17)
        else:
            doc.ExportAsFixedFormat(os.path.abspath(pdf_path), 17)
        doc.Close(False)
    finally:
        try:
            app.Quit()
        except Exception:
            pass
    return pdf_path

def audit_and_render_previews(pdf_path, preview_dir, chapter_anchors=None, start_body_page_idx=2):
    """Inspects rendered PDF for sparse overflow pages, detects chapter page numbers, and writes 6-up preview sheets."""
    import fitz
    os.makedirs(preview_dir, exist_ok=True)
    for f in os.listdir(preview_dir):
        if f.endswith('.jpg'):
            os.remove(os.path.join(preview_dir, f))

    pdf = fitz.open(pdf_path)
    total = len(pdf)
    found = {}
    sparse = []
    page_imgs = []
    for i in range(total):
        page = pdf[i]
        txt = page.get_text("text").strip()
        imgs = page.get_images(full=True)
        clean_len = len(txt.replace('\n', '').replace(' ', ''))
        if chapter_anchors and i >= start_body_page_idx:
            for k, needle in chapter_anchors.items():
                if k not in found and needle in txt:
                    found[k] = i + 1
        is_sparse = (i >= start_body_page_idx and clean_len < 95 and len(imgs) <= 1)
        if is_sparse:
            sparse.append(i + 1)
        print(f"P{i+1:02d} | chars={clean_len:4d} | imgs={len(imgs):2d}" + ("  <-- SPARSE!" if is_sparse else ""))
        pix = page.get_pixmap(dpi=100)
        page_imgs.append((i + 1, Image.frombytes("RGB", [pix.width, pix.height], pix.samples)))
    pdf.close()

    cw, ch = 460, 650
    for s_idx in range(0, len(page_imgs), 6):
        chunk = page_imgs[s_idx:s_idx + 6]
        sheet = Image.new("RGB", (3 * (cw + 20) + 20, 2 * (ch + 44) + 20), (228, 238, 244))
        d = ImageDraw.Draw(sheet)
        for j, (pno, im) in enumerate(chunk):
            r, c = divmod(j, 3)
            x0, y0 = 20 + c * (cw + 20), 20 + r * (ch + 44)
            im_fit = im.copy()
            im_fit.thumbnail((cw, ch), Image.Resampling.LANCZOS)
            d.rectangle([x0 - 2, y0 + 26, x0 + im_fit.width + 2, y0 + 26 + im_fit.height + 2], fill=(130, 165, 185))
            sheet.paste(im_fit, (x0, y0 + 28))
            d.rectangle([x0, y0, x0 + cw, y0 + 24], fill=(11, 78, 162))
            d.text((x0 + 10, y0 + 5), f"PAGE {pno:02d} / {total:02d}", fill=(255, 255, 255))
        out_s = os.path.join(preview_dir, f'preview_sheet_{s_idx // 6 + 1}.jpg')
        sheet.save(out_s, 'JPEG', quality=86)
    print(f"AUDIT SUMMARY: total={total}, sparse={sparse}, found_chapters={found}")
    return {"total": total, "sparse": sparse, "chapters": found}

# ==============================================================================
# CLI Entrypoint
# ==============================================================================
def main():
    ap = argparse.ArgumentParser(description="word-beautifier universal toolkit")
    sub = ap.add_subparsers(dest='cmd', required=True)

    p1 = sub.add_parser('extract', help='Extract text outline, EXIF-fixed optimized photos, and contact sheets from a DOCX')
    p1.add_argument('src_docx')
    p1.add_argument('out_dir')

    p2 = sub.add_parser('cutout', help='Remove solid background from emblem/logo into transparent PNG')
    p2.add_argument('src_logo')
    p2.add_argument('out_logo')
    p2.add_argument('--mode', choices=['auto', 'oval', 'light'], default='auto')

    p3 = sub.add_parser('style-photos', help='Apply rounded corners + white rim + soft shadow to all extracted photos')
    p3.add_argument('meta_json')
    p3.add_argument('out_dir')

    p4 = sub.add_parser('audit', help='Export DOCX to PDF via WPS/Word COM, audit sparse pages, and render 6-up preview sheets')
    p4.add_argument('docx_path')
    p4.add_argument('pdf_path')
    p4.add_argument('preview_dir')
    p4.add_argument('--anchors', default=None, help='Optional JSON file mapping chapter key -> text anchor')

    p4.add_argument('--first-body',type=int,default=3,help='First body page, counting from 1')
    p4.add_argument('--proof',help='Write JSON proof of PDF audit and DOCX copy edit/reopen')
    args = ap.parse_args()
    if args.cmd == 'extract':
        extract_docx_package(args.src_docx, args.out_dir)
    elif args.cmd == 'cutout':
        cutout_emblem(args.src_logo, args.out_logo, mode=args.mode)
    elif args.cmd == 'style-photos':
        style_photos_batch(args.meta_json, args.out_dir)
    elif args.cmd == 'audit':
        anchors = None
        if args.anchors:
            with open(args.anchors, 'r', encoding='utf-8') as f:
                anchors = json.load(f)
        export_pdf_via_office(args.docx_path, args.pdf_path)
        audit = audit_and_render_previews(args.pdf_path, args.preview_dir, chapter_anchors=anchors,
                                          start_body_page_idx=args.first_body-1)
        if args.proof:
            from io import BytesIO
            from pathlib import Path
            src = docx.Document(args.docx_path)
            count = len(src.element.xpath('.//w:t'))
            if not count:
                raise ValueError("DOCX 主文档缺少原生文字")
            copy = BytesIO()
            src.add_paragraph("Word edit test")
            src.save(copy)
            copy.seek(0)
            if docx.Document(copy).paragraphs[-1].text != "Word edit test":
                raise ValueError("DOCX 副本编辑重开检查失败")
            audit.update(native_text_nodes=count, copy_edit_reopen=True,
                         charts=[n for n in zipfile.ZipFile(args.docx_path).namelist()
                                 if n.startswith(('word/charts/chart','word/embeddings/'))])
            Path(args.proof).write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')

if __name__ == '__main__':
    main()
