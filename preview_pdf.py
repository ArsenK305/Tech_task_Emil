"""Рендер страниц PDF в PNG через Poppler: python preview_pdf.py."""

import argparse
from pathlib import Path
import shutil
import subprocess

from build_pdf import DEFAULT_OUTPUT, ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp" / "pdfs")
    parser.add_argument("--dpi", type=int, default=135)
    parser.add_argument("--renderer", type=Path, help="Явный путь к pdftoppm.exe")
    args = parser.parse_args()
    renderer = str(args.renderer) if args.renderer else shutil.which("pdftoppm")
    if not renderer:
        parser.exit(
            1, "Не найден pdftoppm из Poppler. Укажи --renderer или добавь его в PATH. "
            "Для ручной проверки можно открыть PDF обычным просмотрщиком.\n",
        )
    if not args.pdf.is_file():
        parser.exit(1, f"PDF не найден: {args.pdf}. Сначала запусти build_pdf.py.\n")
    if args.dpi <= 0:
        parser.exit(1, "DPI должен быть положительным.\n")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [renderer, "-r", str(args.dpi), "-png", str(args.pdf.resolve()),
             str(args.output_dir.resolve() / "page")],
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Ошибка рендера: {exc}\n")
    print(f"PNG: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
