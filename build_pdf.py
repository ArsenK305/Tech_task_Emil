"""Сборка двухстраничного roadmap: python build_pdf.py.

Содержание редактируется в content.py, оформление - в design.py.
Координаты ReportLab: начало в левом нижнем углу, размеры в пунктах.
"""

import argparse
from html import escape
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, PageBreak, PageTemplate, Paragraph, Spacer,
)

import content as copy
from content import Stage
from design import ACCENT, INK, LINE, MUTED, SURFACE, WHITE
from design import make_styles, register_fonts


ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = ROOT / "output" / "pdf" / "ai_roadmap.pdf"
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 17 * mm
MARGIN_TOP = 14 * mm
MARGIN_BOTTOM = 18 * mm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
CONTENT_HEIGHT = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM


def clean(text: str) -> str:
    """XML"""
    return text.replace("\u2011", "-").replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")


def p(text: str, style: object) -> Paragraph:
    return Paragraph(escape(clean(text)), style)


def labeled(label: str, text: str, style: object) -> Paragraph:
    return Paragraph(f"<b>{escape(label)}</b> {escape(clean(text))}", style)


class SummaryStrip(Flowable):

    def __init__(self, items: tuple[tuple[str, str], ...]):
        super().__init__()
        self.items = items
        self.height = 44

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = availWidth
        return self.width, self.height

    def draw(self) -> None:
        c = self.canv
        c.saveState()
        c.setFillColor(INK)
        c.roundRect(0, 0, self.width, self.height, 5, stroke=0, fill=1)
        column = self.width / len(self.items)
        for index, (value, caption) in enumerate(self.items):
            x = index * column + 13
            c.setFillColor(WHITE)
            c.setFont("RoadmapBold", 15)
            c.drawString(x, 24, clean(value))
            c.setFont("Roadmap", 8.6)
            c.setFillColor(LINE)
            c.drawString(x, 10, clean(caption))
            if index:
                c.setStrokeColor(MUTED)
                c.setLineWidth(0.4)
                c.line(index * column, 10, index * column, self.height - 10)
        c.restoreState()


class Timeline(Flowable):

    def __init__(self, stages: tuple[Stage, ...]):
        super().__init__()
        self.stages = stages
        self.height = 37

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = availWidth
        return self.width, self.height

    def draw(self) -> None:
        c = self.canv
        c.saveState()
        gap = 5
        usable = self.width - gap * (len(self.stages) - 1)
        total = sum(stage.duration for stage in self.stages)
        x = 0.0
        for stage in self.stages:
            width = usable * stage.duration / total
            c.setFillColor(ACCENT)
            c.roundRect(x, 15, width, 20, 3, stroke=0, fill=1)
            c.setFillColor(WHITE)
            c.setFont("RoadmapBold", 9)
            c.drawCentredString(x + width / 2, 21, stage.number)
            c.setFillColor(MUTED)
            c.setFont("Roadmap", 8.2)
            c.drawCentredString(x + width / 2, 3, f"нед. {stage.weeks}")
            x += width + gap
        c.restoreState()


class StageCard(Flowable):

    def __init__(self, stage: Stage, styles: dict):
        super().__init__()
        self.stage = stage
        self.styles = styles
        self.padding = 10
        self.title = p(f"{stage.number}  {stage.title}", styles["card_title"])
        self.week = p(f"Недели {stage.weeks}" if stage.duration > 1 else f"Неделя {stage.weeks}", styles["week"])
        self.paragraphs = [
            labeled("Разбираем:", stage.topics, styles["card_body"]),
            labeled("Делаем:", stage.practice, styles["card_body"]),
            labeled("Проверяю:", stage.review, styles["card_body"]),
        ]

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        self.width = availWidth
        self.inner_width = availWidth - 2 * self.padding
        self.title_width = self.inner_width - 77
        self.title_height = self.title.wrap(self.title_width, 10_000)[1]
        self.week_height = self.week.wrap(72, 10_000)[1]
        self.header_height = max(self.title_height, self.week_height)
        self.body_heights = [paragraph.wrap(self.inner_width, 10_000)[1] for paragraph in self.paragraphs]
        self.height = 2 * self.padding + self.header_height + 5 + sum(self.body_heights) + 4
        return self.width, self.height

    def draw(self) -> None:
        c = self.canv
        c.saveState()
        c.setFillColor(SURFACE)
        c.roundRect(0, 0, self.width, self.height, 5, stroke=0, fill=1)
        c.setStrokeColor(ACCENT)
        c.setLineWidth(2)
        c.line(0, 9, 0, self.height - 9)
        top = self.height - self.padding
        self.title.drawOn(c, self.padding, top - self.title_height)
        self.week.drawOn(c, self.width - self.padding - 72, top - self.week_height)
        top -= self.header_height + 5
        for paragraph, height in zip(self.paragraphs, self.body_heights):
            top -= height
            paragraph.drawOn(c, self.padding, top)
            top -= 2
        c.restoreState()


def draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_X, 12.5 * mm, PAGE_WIDTH - MARGIN_X, 12.5 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Roadmap", 8)
    label = clean(copy.AUTHOR) if copy.AUTHOR else "Технический roadmap / AI-инженерия"
    canvas.drawString(MARGIN_X, 8 * mm, label)
    canvas.drawRightString(PAGE_WIDTH - MARGIN_X, 8 * mm, f"{doc.page} / 2")
    canvas.restoreState()


def add_cards(items: list, stages: tuple[Stage, ...], styles: dict) -> None:
    for index, stage in enumerate(stages):
        items.append(StageCard(stage, styles))
        if index < len(stages) - 1:
            items.append(Spacer(1, 7))


def make_pages(styles: dict) -> list[list]:
    first = [
        p(copy.SUBTITLE.upper(), styles["eyebrow"]),
        Spacer(1, 4),
        p(copy.TITLE, styles["title"]),
        Spacer(1, 2),
        p(copy.STACK, styles["subtitle"]),
        Spacer(1, 10),
        SummaryStrip(copy.SUMMARY),
        Spacer(1, 9),
        p(copy.INTRO, styles["body"]),
        Spacer(1, 9),
        p("С чего начинаем", styles["section"]),
        Spacer(1, 3),
        p(copy.DIAGNOSTIC, styles["body"]),
        Spacer(1, 5),
    ]
    for period, description in copy.ROUTES:
        first.append(labeled(f"{period}.", description, styles["small"]))
    first.extend([
        Spacer(1, 3),
        p(copy.ENTRY_NOTE, styles["small"]),
        Spacer(1, 9),
        Timeline(copy.STAGES),
        Spacer(1, 6),
    ])
    add_cards(first, copy.STAGES[:3], styles)

    second = [
        p("ПРАКТИКА И СОПРОВОЖДЕНИЕ", styles["eyebrow"]),
        Spacer(1, 5),
        p("От инструментов к запуску", styles["page_title"]),
        Spacer(1, 5),
        p(copy.PROJECT, styles["body"]),
        Spacer(1, 10),
    ]
    add_cards(second, copy.STAGES[3:], styles)
    second.extend([
        Spacer(1, 12),
        p("Как организовано сопровождение", styles["section"]),
        Spacer(1, 4),
    ])
    for duration, activity in copy.MENTORING:
        second.append(labeled(f"{duration}.", activity, styles["body"]))
    second.extend([
        Spacer(1, 5),
        p(copy.PLATFORM_NOTE, styles["small"]),
        Spacer(1, 10),
        p("Что принимаю в конце", styles["section"]),
        Spacer(1, 4),
        p(copy.ACCEPTANCE, styles["body"]),
        Spacer(1, 8),
        p(copy.PILOT_NOTE, styles["small"]),
    ])
    return [first, second]


def validate_content() -> None:
    if len(copy.STAGES) != 6:
        raise ValueError("Этот макет рассчитан на шесть этапов, по три на страницу.")
    if any(stage.duration <= 0 for stage in copy.STAGES):
        raise ValueError("Длительность каждого этапа должна быть положительной.")
    if sum(stage.duration for stage in copy.STAGES) != copy.TOTAL_WEEKS:
        raise ValueError("Сумма duration должна совпадать с TOTAL_WEEKS.")
    if len({stage.number for stage in copy.STAGES}) != len(copy.STAGES):
        raise ValueError("Номера этапов должны быть уникальными.")


def measure_pages(pages: list[list]) -> list[float]:
    heights = []
    for number, items in enumerate(pages, start=1):
        height = sum(item.wrap(CONTENT_WIDTH, CONTENT_HEIGHT)[1] for item in items)
        heights.append(height)
        if height > CONTENT_HEIGHT:
            overflow = (height - CONTENT_HEIGHT) / mm
            raise ValueError(
                f"Страница {number}: текст выходит за макет на {overflow:.1f} мм. "
                "Сократи текст или отступы в make_pages(). "
                "Исходный PDF сохранён."
            )
    return heights


def build(output: Path = DEFAULT_OUTPUT) -> tuple[Path, list[float]]:
    validate_content()
    register_fonts()
    pages = make_pages(make_styles())
    heights = measure_pages(pages)
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.stem}.building.pdf")

    # Нулевые padding делают доступную ширину Frame равной CONTENT_WIDTH.
    frame = Frame(
        MARGIN_X, MARGIN_BOTTOM, CONTENT_WIDTH, CONTENT_HEIGHT,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
        id="body",
    )
    doc = BaseDocTemplate(
        str(temporary), pagesize=A4,
        title=clean(f"{copy.TITLE}: {copy.SUBTITLE}"),
        author=copy.AUTHOR,
        subject="План технической подготовки: Python, LLM, LangChain, RAG и MCP",
        creator="Python / ReportLab",
    )
    doc.addPageTemplates(PageTemplate(id="roadmap", frames=[frame], onPage=draw_footer))
    story = [*pages[0], PageBreak(), *pages[1]]
    try:
        doc.build(story)
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    return output, heights


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Путь к итоговому PDF")
    args = parser.parse_args()
    try:
        output, heights = build(args.output)
    except (ValueError, FileNotFoundError, PermissionError) as exc:
        parser.exit(1, f"Ошибка: {exc}\n")
    print(f"PDF: {output}")
    for number, height in enumerate(heights, 1):
        print(f"Страница {number}: занято {height / mm:.1f} из {CONTENT_HEIGHT / mm:.1f} мм")


if __name__ == "__main__":
    main()
