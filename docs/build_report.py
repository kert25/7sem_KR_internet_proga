"""Assemble the explanatory note (пояснительная записка) as a .docx file.

Run from the repository root:

    python -m docs.build_report

The generated document follows the department guide: title page, assignment sheet,
table of contents, five sections, conclusion, bibliography and appendix with listings.
Field-based page numbers and the table of contents are refreshed by
``docs/update_fields.ps1``.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from docs.report import chapters1, chapters2, front  # noqa: E402
from docs.report.docx_kit import Report  # noqa: E402


def build() -> Path:
    report = Report(ROOT / "docs" / "images")

    front.title_page(report)
    front.task_page(report)
    front.contents_page(report)

    chapters1.introduction(report)
    chapters1.domain_analysis(report)
    chapters1.technical_specification(report)

    chapters2.modelling(report)
    chapters2.application_description(report)
    chapters2.operation_guide(report)
    chapters2.conclusion(report)
    chapters2.bibliography(report)
    chapters2.appendix(report)

    output = ROOT / "docs" / "Пояснительная_записка.docx"
    report.save(output)
    return output


if __name__ == "__main__":
    path = build()
    print(f"saved {path}")
