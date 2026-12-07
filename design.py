"""Цвета, шрифты и типографика PDF. Весь текст находится в content.py."""

import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


INK = HexColor("#152733")
MUTED = HexColor("#526674")
ACCENT = HexColor("#087F78")
SOFT_ACCENT = HexColor("#E5F3F0")
SURFACE = HexColor("#F3F6F8")
LINE = HexColor("#DCE5E9")
WHITE = HexColor("#FFFFFF")


def register_fonts() -> None:
    """Встраивает TrueType-шрифты с кириллицей в готовый PDF.

    По умолчанию используется Segoe UI из Windows. Для другой системы задай
    ROADMAP_FONT_REGULAR и ROADMAP_FONT_BOLD путями к двум TTF-файлам.
    """
    windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    regular = Path(os.environ.get("ROADMAP_FONT_REGULAR", windows_fonts / "segoeui.ttf"))
    bold = Path(os.environ.get("ROADMAP_FONT_BOLD", windows_fonts / "segoeuib.ttf"))
    for path in (regular, bold):
        if not path.is_file():
            raise FileNotFoundError(
                f"Не найден шрифт: {path}. Укажи TTF-файлы через "
                "ROADMAP_FONT_REGULAR и ROADMAP_FONT_BOLD."
            )
    pdfmetrics.registerFont(TTFont("Roadmap", str(regular)))
    pdfmetrics.registerFont(TTFont("RoadmapBold", str(bold)))
    pdfmetrics.registerFontFamily(
        "Roadmap", normal="Roadmap", bold="RoadmapBold",
        italic="Roadmap", boldItalic="RoadmapBold",
    )


def make_styles() -> dict[str, ParagraphStyle]:
    """Размеры - в PDF-пунктах. Все отступы между блоками задаёт сборщик."""
    base = dict(fontName="Roadmap", textColor=INK, spaceAfter=0, spaceBefore=0)
    body = ParagraphStyle("Body", fontSize=10.2, leading=13.5, **base)
    return {
        "body": body,
        "title": ParagraphStyle(
            "Title", parent=body, fontName="RoadmapBold", fontSize=29, leading=34,
        ),
        "page_title": ParagraphStyle(
            "PageTitle", parent=body, fontName="RoadmapBold", fontSize=23, leading=28,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle", parent=body, fontSize=11, leading=15, textColor=MUTED,
        ),
        "section": ParagraphStyle(
            "Section", parent=body, fontName="RoadmapBold", fontSize=11.3, leading=15,
        ),
        "card_title": ParagraphStyle(
            "CardTitle", parent=body, fontName="RoadmapBold", fontSize=11.6, leading=14.5,
        ),
        "card_body": ParagraphStyle(
            "CardBody", parent=body, fontSize=10.0, leading=13.0,
        ),
        "small": ParagraphStyle(
            "Small", parent=body, fontSize=9.1, leading=12.0, textColor=MUTED,
        ),
        "eyebrow": ParagraphStyle(
            "Eyebrow", parent=body, fontName="RoadmapBold", fontSize=8.6,
            leading=11, textColor=ACCENT,
        ),
        "week": ParagraphStyle(
            "Week", parent=body, fontName="RoadmapBold", fontSize=8.8,
            leading=12, textColor=ACCENT, alignment=2,
        ),
    }
