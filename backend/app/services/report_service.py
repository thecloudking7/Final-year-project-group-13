"""CSV and PDF Report Export Service with embedded chart image generation.

Uses ReportLab + Matplotlib when installed; automatically falls back to a
pure-Python standards-compliant %PDF-1.4 writer with a zlib-compressed PNG/RGB
bitmap chart so PDF export with embedded chart images works even offline.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import struct
import zlib
from typing import List

from backend.app.schemas.phase6 import (
    PHASE6_DISCLAIMER,
    ReportExportRequest,
    ReportSeriesPoint,
)


def _encode_png_rgb(width: int, height: int, rgb_bytes: bytes) -> bytes:
    """Encode raw RGB byte buffer (row-major) as a valid PNG image using stdlib zlib."""
    raw_rows = bytearray()
    stride = width * 3
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        raw_rows.extend(rgb_bytes[y * stride : (y + 1) * stride])

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def _render_chart_rgb_and_png(
    points: List[ReportSeriesPoint],
    width: int = 520,
    height: int = 180,
) -> tuple[bytes, bytes]:
    """Render a clean bar chart into raw RGB pixels and PNG bytes (matplotlib or pure Python)."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(width / 100.0, height / 100.0), dpi=100)
        fig.patch.set_facecolor("#090f18")
        ax.set_facecolor("#05080c")
        labels = [p.label[:12] for p in points[:10]] or ["Baseline"]
        vals = [p.value for p in points[:10]] or [0.0]
        colors = ["#ff2d55" if v < 0 else "#22ff88" for v in vals]
        ax.bar(labels, vals, color=colors)
        ax.tick_params(colors="#cbd5e1", labelsize=7)
        for spine in ax.spines.values():
            spine.set_color("#334155")
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
        plt.close(fig)
        png_bytes = buf.getvalue()
        return b"", png_bytes
    except Exception:
        pass

    # Pure-Python dark-theme RGB bar chart bitmap
    buf = bytearray([9, 15, 24] * (width * height))

    def _fill_rect(x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        r, g, b = color
        for py in range(max(0, y0), min(height, y1)):
            row_off = py * width * 3
            for px in range(max(0, x0), min(width, x1)):
                idx = row_off + px * 3
                buf[idx] = r
                buf[idx + 1] = g
                buf[idx + 2] = b

    # Horizontal grid lines
    for gy in range(25, height - 20, 32):
        _fill_rect(20, gy, width - 20, gy + 1, (45, 58, 92))

    # Baseline
    base_y = height - 24
    _fill_rect(20, base_y, width - 20, base_y + 2, (148, 163, 184))

    series = points[:12] if points else [ReportSeriesPoint(label="Score", value=75.0)]
    max_abs = max((abs(p.value) for p in series), default=1.0) or 1.0
    slot_w = max(16, (width - 60) // len(series))
    bar_w = max(8, int(slot_w * 0.6))
    usable_h = height - 50

    for i, pt in enumerate(series):
        bar_h = max(4, int((abs(pt.value) / max_abs) * usable_h))
        bx = 32 + i * slot_w
        color = (255, 45, 85) if pt.value < 0 else (34, 255, 136)
        _fill_rect(bx, base_y - bar_h, bx + bar_w, base_y, color)

    raw_rgb = bytes(buf)
    return raw_rgb, _encode_png_rgb(width, height, raw_rgb)


def _pdf_escape(text: str) -> str:
    """Escape parentheses and backslashes for PDF text operators."""
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pure_python_pdf(
    payload: ReportExportRequest,
    timestamp_str: str,
    chart_rgb: bytes,
    chart_w: int,
    chart_h: int,
) -> bytes:
    """Generate a valid %PDF-1.4 document with text, embedded chart image, and disclaimer."""
    lines = [
        ("F2", 16, f"FinSight AI - {payload.title}"),
        ("F1", 9, f"Module: {payload.module_name}  |  Generated (UTC): {timestamp_str}"),
        ("F1", 9, f"Disclaimer: {PHASE6_DISCLAIMER}"),
        ("F2", 11, "Summary Metrics:"),
    ]
    for k, v in list(payload.summary_metrics.items())[:10]:
        lines.append(("F1", 9, f"  * {k}: {v}"))

    if payload.notes:
        lines.append(("F2", 11, "Key Signals & Insights:"))
        for note in payload.notes[:6]:
            lines.append(("F1", 9, f"  - {str(note)[:92]}"))

    stream_ops: List[str] = ["BT"]
    y_cursor = 755
    for font, size, txt in lines:
        stream_ops.append(f"/{font} {size} Tf")
        stream_ops.append(f"1 0 0 1 48 {y_cursor} Tm ({_pdf_escape(txt)}) Tj")
        y_cursor -= size + 7
    stream_ops.append("ET")

    # Draw embedded RGB chart image below text
    img_y = max(95, y_cursor - 195)
    stream_ops.append(f"q 460 0 0 160 48 {img_y} cm /Im1 Do Q")
    stream_ops.append(f"BT /F1 8 Tf 1 0 0 1 48 44 Tm ({_pdf_escape(PHASE6_DISCLAIMER)}) Tj ET")

    content_bytes = "\n".join(stream_ops).encode("latin-1")
    compressed_img = zlib.compress(chart_rgb, level=6)

    objects: List[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> /XObject << /Im1 7 0 R >> >> "
            b"/Contents 6 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        f"<< /Length {len(content_bytes)} >>\nstream\n".encode("ascii")
        + content_bytes
        + b"\nendstream",
        (
            f"<< /Type /XObject /Subtype /Image /Width {chart_w} /Height {chart_h} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
            f"/Length {len(compressed_img)} >>\nstream\n"
        ).encode("ascii")
        + compressed_img
        + b"\nendstream",
    ]

    pdf_out = bytearray(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(len(pdf_out))
        pdf_out.extend(f"{idx} 0 obj\n".encode("ascii"))
        pdf_out.extend(obj)
        pdf_out.extend(b"\nendobj\n")

    xref_pos = len(pdf_out)
    pdf_out.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf_out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf_out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf_out)


def generate_csv_report(payload: ReportExportRequest) -> bytes:
    """Serialize module metrics, chart points, timestamp, and disclaimer into CSV."""
    ts = datetime.now(timezone.utc).isoformat()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["FinSight AI Report", payload.title])
    writer.writerow(["Module", payload.module_name])
    writer.writerow(["Generated UTC", ts])
    writer.writerow(["Disclaimer", PHASE6_DISCLAIMER])
    writer.writerow([])

    writer.writerow(["Summary Metric", "Value"])
    for key, val in payload.summary_metrics.items():
        writer.writerow([key, val])

    if payload.chart_points:
        writer.writerow([])
        writer.writerow(["Series Label", "Value"])
        for pt in payload.chart_points:
            writer.writerow([pt.label, pt.value])

    if payload.notes:
        writer.writerow([])
        writer.writerow(["Key Insights / Notes"])
        for note in payload.notes:
            writer.writerow([note])

    return buf.getvalue().encode("utf-8")


def generate_pdf_report(payload: ReportExportRequest) -> bytes:
    """Generate a PDF report containing results, an embedded chart image, timestamp, and disclaimer."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    chart_w, chart_h = 520, 180
    chart_rgb, chart_png = _render_chart_rgb_and_png(
        payload.chart_points, width=chart_w, height=chart_h
    )

    try:
        from reportlab.lib.pagesizes import letter  # type: ignore
        from reportlab.lib.utils import ImageReader  # type: ignore
        from reportlab.pdfgen import canvas  # type: ignore

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(48, 750, f"FinSight AI - {payload.title}")
        c.setFont("Helvetica", 9)
        c.drawString(48, 732, f"Module: {payload.module_name}  |  Generated: {ts}")
        c.drawString(48, 718, PHASE6_DISCLAIMER)

        y = 690
        c.setFont("Helvetica-Bold", 11)
        c.drawString(48, y, "Summary Metrics")
        y -= 16
        c.setFont("Helvetica", 9)
        for k, v in list(payload.summary_metrics.items())[:10]:
            c.drawString(58, y, f"- {k}: {v}")
            y -= 14

        if payload.notes:
            y -= 8
            c.setFont("Helvetica-Bold", 11)
            c.drawString(48, y, "Key Signals & Notes")
            y -= 16
            c.setFont("Helvetica", 9)
            for note in payload.notes[:6]:
                c.drawString(58, y, f"* {str(note)[:90]}")
                y -= 13

        img_reader = ImageReader(io.BytesIO(chart_png))
        c.drawImage(img_reader, 48, max(95, y - 185), width=460, height=160)
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(48, 42, PHASE6_DISCLAIMER)
        c.showPage()
        c.save()
        return buf.getvalue()
    except Exception:
        if not chart_rgb:
            # Ensure RGB bytes exist if matplotlib generated PNG but reportlab failed
            chart_rgb = bytes([9, 15, 24] * (chart_w * chart_h))
        return _build_pure_python_pdf(payload, ts, chart_rgb, chart_w, chart_h)
