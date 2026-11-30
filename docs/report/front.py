"""Title page, assignment sheet and table of contents."""

from __future__ import annotations

from docx.shared import Pt

from docs.report.docx_kit import Report

TITLE = (
    "Разработка системы автоматического доказательства корректности алгоритмов "
    "на основе интерактивного theorem proving"
)
STUDENT = "К. Лаукерт"
GROUP = "220032-11"


def _center(report: Report, text: str, *, bold: bool = False, size: Pt = Pt(14)) -> None:
    report.p(text, bold=bold, align="center", indent=False, size=size)


def _form(report: Report, text: str, *, size: Pt = Pt(12)) -> None:
    report.p(text, indent=False, align="left", size=size)


def title_page(report: Report) -> None:
    """Reproduce the title page of appendix 2."""

    _center(report, "МИНОБРНАУКИ РОССИИ", bold=True)
    _center(report, "Федеральное государственное бюджетное образовательное", bold=True)
    _center(report, "учреждение высшего образования", bold=True)
    _center(report, "«Тульский государственный университет»", bold=True)
    report.p()
    _center(report, "Институт прикладной математики и компьютерных наук")
    _center(report, "Кафедра «Информационная безопасность»")

    for _ in range(4):
        report.p()

    _center(report, "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", bold=True, size=Pt(16))
    _center(report, "к курсовой работе")
    _center(report, "по дисциплине «ИНТЕРНЕТ-ПРОГРАММИРОВАНИЕ»", bold=True)

    report.p()
    _center(report, "на тему: «" + TITLE + "»", bold=True)

    for _ in range(3):
        report.p()

    _form(report, "Студент гр. " + GROUP + " ____________________ " + STUDENT)
    _form(
        report,
        "                             (индекс группы)                (подпись и дата)                 (инициалы и фамилия)",
        size=Pt(8),
    )
    report.p()
    _form(report, "Руководитель ____________________ ________________ ________________")
    _form(
        report,
        "                  (должность и ученая степень)                    (подпись и дата)                 (инициалы и фамилия)",
        size=Pt(8),
    )

    for _ in range(3):
        report.p()

    _center(report, "ТУЛА 2026")

    report.page_break()


def task_page(report: Report) -> None:
    """Reproduce the assignment sheet of appendix 1."""

    _center(report, "ЗАДАНИЕ", bold=True, size=Pt(16))
    _center(report, "на курсовую работу по дисциплине «Интернет-программирование»")
    report.p()

    _form(report, "студента гр. " + GROUP + " " + STUDENT, size=Pt(14))
    report.p()
    _form(report, "ТЕМА: " + TITLE, size=Pt(14))
    report.p()
    _form(
        report,
        "Исходные данные: методические указания по выполнению курсовой работы; "
        "индивидуальный вариант № 9; инструмент интерактивного доказательства теорем "
        "Lean 4; документация Lean, FastAPI, SQLAlchemy, React.",
        size=Pt(14),
    )
    report.p()
    _form(report, "Задание получил: ____________________   «____» ____________ 2026 г.")
    report.p()
    _form(report, "Дата выдачи задания: «____» ____________ 2026 г.")
    report.p()
    _form(report, "Задание выдал: ____________________")
    report.p()
    _form(report, "Срок защиты курсовой работы: «____» ____________ 2026 г.")
    report.p()
    _form(report, "Замечания консультанта: ______________________________________")
    _form(report, "______________________________________________________________")
    report.p()
    _form(report, "К защите допущен. Консультант работы ____________________")
    report.p()
    _form(report, '«____» ________________ 2026 г.')

    report.page_break()


def contents_page(report: Report) -> None:
    """Heading plus a TOC field that Word fills with real page numbers."""

    _center(report, "Содержание", bold=True)
    report.p()
    report.toc()
    report.page_break()
