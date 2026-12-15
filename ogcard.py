#!/usr/bin/env python3
"""Teletext share cards. Text and blocks only. Stdlib PNG, no photos."""
import struct
import zlib

from copytext import safe_headline

W, H = 1200, 630
INK = (7, 11, 18)
PAPER = (244, 247, 251)
YELLOW = (255, 225, 74)
CYAN = (92, 255, 240)
RED = (255, 42, 42)
GREEN = (57, 255, 106)

# 5x7 glyphs, rows of 0/1. Missing glyphs are skipped.
_RAW = {
    'A': '01110100011000111111100011000110001',
    'B': '11110100011111010001100011111010001',
    'C': '01110100011000010000100011000101110',
    'D': '11110100011000110001100011111010000',
    'E': '11111100001111010000100001111110000',
    'F': '11111100001111010000100001000010000',
    'G': '01110100011000010111100011000101110',
    'H': '10001100011111110001100011000110001',
    'I': '11111001000010000100001000010011111',
    'J': '00111000100001000010010001100001100',
    'K': '10001100101010011000101001001010001',
    'L': '10000100001000010000100001111110000',
    'M': '10001110111010110001100011000110001',
    'N': '10001110011010110011100011000110001',
    'O': '01110100011000110001100011000101110',
    'P': '11110100011000111110100001000010000',
    'Q': '01110100011000110001101010110001101',
    'R': '11110100011000111110101001001010001',
    'S': '01111100000111000001100001000011110',
    'T': '11111001000010000100001000010000100',
    'U': '10001100011000110001100011000101110',
    'V': '10001100011000110001010100101000100',
    'W': '10001100011000110001101011010101010',
    'X': '10001010100010000100010101000110001',
    'Y': '10001010100010000100001000010000100',
    'Z': '11111000010001000100010001000011111',
    '0': '01110100011001110101110011000101110',
    '1': '00100011000010000100001000010001110',
    '2': '01110100010000100110010001000011111',
    '3': '11110000100011000001100011000101110',
    '4': '00010001100101010001111110001000010',
    '5': '11111100001111000001100011000101110',
    '6': '01110100001111010001100011000101110',
    '7': '11111000010001000100010000100001000',
    '8': '01110100010111010001100011000101110',
    '9': '01110100011000101110000101000101110',
    ' ': '00000000000000000000000000000000000',
    '.': '00000000000000000000000000110001100',
    ',': '00000000000000000000000110001000000',
    '-': '00000000000011111000000000000000000',
    '/': '00001000100010001000010001000010000',
    ':': '00000011000000000000011000000000000',
    "'": '00110001000000000000000000000000000',
    '&': '01100100100110010100101001001001101',
}
FONT = {ch: [row[i:i + 5] for i in range(0, 35, 5)] for ch, row in _RAW.items()}


def _png(rows):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    raw = b''.join(b'\x00' + bytes(row) for row in rows)
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')


def _fill(rows, x, y, w, h, rgb):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    pix = bytes(rgb)
    for yy in range(y0, y1):
        row = rows[yy]
        row[x0 * 3:x1 * 3] = pix * (x1 - x0)


def _text(rows, text, x, y, scale, rgb, max_w):
    cursor = x
    for ch in text.upper():
        glyph = FONT.get(ch)
        if glyph is None:
            ch = ' '
            glyph = FONT[' ']
        advance = 6 * scale
        if cursor + advance > x + max_w:
            break
        if ch != ' ':
            for gy, bits in enumerate(glyph):
                for gx, bit in enumerate(bits):
                    if bit == '1':
                        _fill(rows, cursor + gx * scale, y + gy * scale, scale, scale, rgb)
        cursor += advance
    return cursor


def _wrap(text, scale, max_w):
    words = (text or '').split()
    lines, cur = [], ''
    limit = max(8, max_w // (6 * scale))
    for word in words:
        trial = (cur + ' ' + word).strip()
        if len(trial) > limit and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines[:6]


def render(row, category_label):
    """PNG bytes for one incident. Headline is the safe line, never a photo."""
    rows = [bytearray(bytes(INK) * W) for _ in range(H)]
    colours = (RED, GREEN, YELLOW, CYAN)
    for i, colour in enumerate(colours):
        _fill(rows, i * (W // 4), 0, W // 4, 18, colour)
    _fill(rows, 48, 48, 16, 520, CYAN)
    _text(rows, 'SAFER THAN EVER', 88, 56, 4, YELLOW, 1000)
    kicker = ' '.join(bit for bit in (row.get('date') or '', row.get('region') or '', row.get('stage_tag') or row.get('stage') or '') if bit)
    _text(rows, kicker[:72], 88, 108, 3, CYAN, 1040)
    lines = _wrap(safe_headline(row), 5, 1000)
    y = 170
    for line in lines:
        _text(rows, line, 88, y, 5, PAPER, 1040)
        y += 48
    _text(rows, (category_label or '')[:40], 88, 500, 3, YELLOW, 700)
    _text(rows, 'PUBLIC SOURCE  NOT A CRIME STATISTIC', 88, 560, 2, PAPER, 1000)
    # Abstract blocks. Decorative, not a map of the incident.
    _fill(rows, 980, 420, 140, 18, RED)
    _fill(rows, 980, 448, 90, 18, GREEN)
    _fill(rows, 980, 476, 160, 18, CYAN)
    return _png(rows)
