"""Проверка структуры и сохранности текста PDF. Визуальный просмотр обязателен."""

import argparse
from pathlib import Path

import content as copy
from build_pdf import DEFAULT_OUTPUT, PAGE_HEIGHT, PAGE_WIDTH, clean


def compact(text: str) -> str:
    return "".join(clean(text).split())


def check(pdf_path: Path) -> list[str]:
    try:
        from pypdf import PdfReader
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Не установлен pypdf. Выполни: "
            ".\\.venv\\Scripts\\python.exe -m pip install -r requirements-check.txt"
        ) from exc

    reader = PdfReader(pdf_path)
    if len(reader.pages) != 2:
        raise ValueError(f"Ожидалось 2 страницы, получено: {len(reader.pages)}")
    texts = [page.extract_text() or "" for page in reader.pages]
    full_text = compact("\n".join(texts))
    if "\ufffd" in full_text or "\x00" in full_text:
        raise ValueError("В извлечённом тексте есть повреждённые символы.")

    expected = {
        "Заголовок": copy.TITLE,
        "Вводная": copy.INTRO,
        "Диагностика": copy.DIAGNOSTIC,
        "Входной уровень": copy.ENTRY_NOTE,
        "Проект": copy.PROJECT,
        "Платформа": copy.PLATFORM_NOTE,
        "Итоговая проверка": copy.ACCEPTANCE,
        "Пилот": copy.PILOT_NOTE,
    }
    for stage in copy.STAGES:
        for field in ("title", "topics", "practice", "review"):
            expected[f"Этап {stage.number}, {field}"] = getattr(stage, field)
    for index, (duration, text) in enumerate(copy.ROUTES):
        expected[f"Маршрут {index + 1}"] = f"{duration}. {text}"
    for index, (duration, text) in enumerate(copy.MENTORING):
        expected[f"Сопровождение {index + 1}"] = f"{duration}. {text}"
    for label, text in expected.items():
        if compact(text) not in full_text:
            raise ValueError(f"Текст не найден в PDF: {label}. Пересобери документ.")

    embedded = set()
    for number, page in enumerate(reader.pages, start=1):
        if abs(float(page.mediabox.width) - PAGE_WIDTH) > 0.5 or abs(float(page.mediabox.height) - PAGE_HEIGHT) > 0.5:
            raise ValueError(f"Страница {number} имеет размер, отличный от A4.")
        for ref in page["/Resources"].get("/Font", {}).values():
            font = ref.get_object()
            descriptor = font.get("/FontDescriptor")
            if descriptor and "/FontFile2" in descriptor.get_object():
                embedded.add(str(font.get("/BaseFont")))
    if len(embedded) < 2:
        raise ValueError("Не найдены два встроенных TrueType-шрифта: обычный и жирный.")

    return [
        "2 страницы A4",
        "Все шесть этапов и остальные текстовые блоки сохранены",
        "Кириллица извлекается без повреждённых символов",
        "Обычный и жирный TrueType-шрифты встроены",
        "Следующий шаг: визуально проверить обе страницы",
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        messages = check(args.pdf)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"Ошибка: {exc}\n")
    for message in messages:
        print(f"OK: {message}")


if __name__ == "__main__":
    main()
