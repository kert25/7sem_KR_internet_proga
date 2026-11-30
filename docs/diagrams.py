"""Generate the diagrams used in the explanatory note.

The figures are drawn with Pillow on a compact canvas so that the text stays
readable when the picture is inserted into the document at 16 cm width.
Run from the repository root:

    python docs/diagrams.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "images"
FONT_REGULAR = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"

INK = "#17233a"
MUTED = "#3d4d68"
ACCENT = "#315fbe"
ACCENT_SOFT = "#e5edfd"
BORDER = "#b9cae6"
SOFT = "#f4f7fc"
GREEN_SOFT = "#e3f3e9"
GREEN = "#2c7a52"
ORANGE_SOFT = "#fbeedf"
ORANGE = "#8a5210"

SCALE = 2


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size * SCALE)


class Canvas:
    """Drawing helper with a device-pixel scale factor."""

    def __init__(self, width: int, height: int) -> None:
        self.image = Image.new("RGB", (width * SCALE, height * SCALE), "white")
        self.draw = ImageDraw.Draw(self.image)

    def box(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fill: str = "white",
        outline: str = BORDER,
        radius: int = 10,
        width: int = 2,
    ) -> None:
        self.draw.rounded_rectangle(
            (x * SCALE, y * SCALE, (x + w) * SCALE, (y + h) * SCALE),
            radius=radius * SCALE,
            fill=fill,
            outline=outline,
            width=width * SCALE,
        )

    def text(
        self,
        x: int,
        y: int,
        value: str,
        size: int = 17,
        fill: str = INK,
        bold: bool = False,
        anchor: str = "la",
    ) -> None:
        self.draw.text(
            (x * SCALE, y * SCALE), value, font=font(size, bold), fill=fill, anchor=anchor
        )

    def wrapped(
        self,
        x: int,
        y: int,
        value: str,
        max_width: int,
        size: int = 17,
        fill: str = MUTED,
        bold: bool = False,
        line_height: int = 24,
    ) -> None:
        fnt = font(size, bold)
        lines: list[str] = []
        current = ""
        for word in value.split():
            candidate = f"{current} {word}".strip()
            if self.draw.textlength(candidate, font=fnt) <= max_width * SCALE:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        for index, line in enumerate(lines):
            self.text(x, y + index * line_height, line, size=size, fill=fill, bold=bold)

    def line(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        color: str = MUTED,
        width: int = 2,
    ) -> None:
        self.draw.line(
            (start[0] * SCALE, start[1] * SCALE, end[0] * SCALE, end[1] * SCALE),
            fill=color,
            width=width * SCALE,
        )

    def arrow(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        color: str = MUTED,
        width: int = 2,
    ) -> None:
        self.line(start, end, color=color, width=width)
        self._head(start, end, color)

    def _head(self, start: tuple[int, int], end: tuple[int, int], color: str) -> None:
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        size = 9
        left = (
            end[0] - size * math.cos(angle - math.pi / 7),
            end[1] - size * math.sin(angle - math.pi / 7),
        )
        right = (
            end[0] - size * math.cos(angle + math.pi / 7),
            end[1] - size * math.sin(angle + math.pi / 7),
        )
        self.draw.polygon(
            [
                (end[0] * SCALE, end[1] * SCALE),
                (left[0] * SCALE, left[1] * SCALE),
                (right[0] * SCALE, right[1] * SCALE),
            ],
            fill=color,
        )

    def path(self, points: list[tuple[int, int]], color: str = MUTED, width: int = 2) -> None:
        for index in range(len(points) - 1):
            self.line(points[index], points[index + 1], color=color, width=width)
        self._head(points[-2], points[-1], color)

    def diamond(
        self, cx: int, cy: int, half_w: int, half_h: int, text: str, size: int = 17
    ) -> None:
        self.draw.polygon(
            [
                (cx * SCALE, (cy - half_h) * SCALE),
                ((cx + half_w) * SCALE, cy * SCALE),
                (cx * SCALE, (cy + half_h) * SCALE),
                ((cx - half_w) * SCALE, cy * SCALE),
            ],
            fill=ORANGE_SOFT,
            outline="#d8b98f",
            width=2 * SCALE,
        )
        self.text(cx, cy - size // 2, text, size=size, fill=ORANGE, anchor="mm")

    def save(self, name: str) -> None:
        OUT.mkdir(parents=True, exist_ok=True)
        self.image.save(OUT / name, dpi=(220, 220))
        print("saved", OUT / name)


def architecture() -> None:
    canvas = Canvas(1000, 640)

    canvas.text(36, 20, "Клиент", size=19, bold=True, fill=ACCENT)
    canvas.box(36, 48, 330, 150, fill=ACCENT_SOFT)
    canvas.text(56, 64, "React SPA", size=19, bold=True)
    canvas.wrapped(56, 94, "каталог · рабочее место · попытки", 280, size=15, line_height=22)
    canvas.wrapped(56, 146, "cookie: HttpOnly", 280, size=13)

    canvas.text(430, 20, "Сервер (FastAPI)", size=19, bold=True, fill=ACCENT)
    canvas.box(430, 48, 534, 492, fill=SOFT)

    canvas.box(456, 74, 482, 66, fill="white")
    canvas.text(474, 88, "API-слой", size=16, bold=True)
    canvas.text(474, 112, "маршруты, валидация, коды ответов", size=13, fill=MUTED)

    canvas.box(456, 154, 482, 62, fill="white")
    canvas.text(474, 168, "Слой сервисов", size=16, bold=True)
    canvas.text(474, 190, "сессии, попытки, каталог, права", size=13, fill=MUTED)

    canvas.box(456, 230, 232, 96, fill=GREEN_SOFT, outline="#9dc3ae")
    canvas.text(472, 242, "Автопоиск", size=16, bold=True, fill=GREEN)
    canvas.wrapped(472, 268, "кандидаты, exact?", 200, size=13, fill=GREEN)

    canvas.box(706, 230, 232, 96, fill="white")
    canvas.text(722, 242, "ProofRunner", size=16, bold=True)
    canvas.wrapped(722, 268, "запуск, тайм-аут", 200, size=13)

    canvas.box(456, 340, 250, 62, fill="white")
    canvas.text(474, 354, "Доступ к данным", size=16, bold=True)
    canvas.text(474, 376, "SQLAlchemy 2", size=13, fill=MUTED)

    canvas.box(36, 470, 330, 90, fill=SOFT)
    canvas.text(56, 484, "База данных", size=17, bold=True)
    canvas.text(56, 512, "SQLite / PostgreSQL", size=14, fill=MUTED)
    canvas.text(56, 534, "миграции Alembic", size=13, fill=MUTED)

    canvas.box(620, 470, 344, 90, fill=ORANGE_SOFT, outline="#d8b98f")
    canvas.text(638, 484, "Lean 4.35.0", size=17, bold=True, fill=ORANGE)
    canvas.text(638, 512, "временный каталог,", size=13, fill=ORANGE)
    canvas.text(638, 532, "тайм-аут 20 с", size=13, fill=ORANGE)

    canvas.arrow((368, 120), (428, 108))
    canvas.text(372, 78, "REST", size=14, fill=MUTED)
    canvas.text(372, 96, "JSON", size=14, fill=MUTED)

    canvas.path([(454, 371), (330, 371), (330, 468)])
    canvas.text(336, 340, "SQL", size=14, fill=MUTED)

    canvas.arrow((822, 328), (822, 468))
    canvas.text(834, 370, "запуск и", size=13, fill=MUTED)
    canvas.text(834, 388, "диагностика", size=13, fill=MUTED)

    canvas.arrow((690, 278), (704, 278))

    canvas.save("architecture.png")


def data_model() -> None:
    canvas = Canvas(1000, 700)

    def table(x: int, y: int, w: int, title: str, rows: list[str]) -> None:
        header = 34
        row_height = 22
        canvas.box(x, y, w, header + row_height * len(rows) + 10, fill="white")
        canvas.draw.rectangle(
            (x * SCALE, y * SCALE, (x + w) * SCALE, (y + header) * SCALE), fill=ACCENT_SOFT
        )
        canvas.text(x + 12, y + 8, title, size=15, bold=True, fill=ACCENT)
        for index, row in enumerate(rows):
            canvas.text(x + 12, y + header + 5 + index * row_height, row, size=13, fill=INK)

    table(30, 30, 300, "users", ["id PK", "email UNIQUE", "password_hash", "role", "created_at"])
    table(660, 30, 310, "user_sessions", ["token_fingerprint PK", "user_id FK", "expires_at"])

    table(
        30,
        250,
        300,
        "algorithms",
        ["id PK", "slug UNIQUE", "спецификация", "proof_template", "auto_proof_hints"],
    )
    table(
        380,
        200,
        300,
        "proof_attempts",
        ["id PK", "user_id FK", "algorithm_id FK", "title", "proof_code"],
    )
    table(
        380,
        470,
        300,
        "proof_runs",
        ["id PK", "attempt_id FK", "mode, status", "duration_ms", "template_snapshot"],
    )

    canvas.arrow((332, 80), (658, 80))
    canvas.text(470, 56, "1 : N", size=13, fill=MUTED)

    canvas.arrow((332, 180), (378, 270))
    canvas.text(336, 200, "1 : N", size=13, fill=MUTED)

    canvas.arrow((332, 340), (378, 340))
    canvas.text(340, 316, "1 : N", size=13, fill=MUTED)

    canvas.arrow((530, 400), (530, 468))
    canvas.text(542, 424, "1 : N", size=13, fill=MUTED)

    canvas.save("data-model.png")


def verification_flow() -> None:
    canvas = Canvas(1000, 860)

    def step(y: int, text: str, fill: str = "white") -> None:
        canvas.box(230, y, 540, 56, fill=fill)
        canvas.text(250, y + 18, text, size=16)

    canvas.box(390, 20, 220, 44, fill=ACCENT_SOFT)
    canvas.text(500, 32, "Начало", size=17, bold=True, fill=ACCENT, anchor="ma")
    canvas.arrow((500, 64), (500, 90))

    step(90, "Проверка сессии и владельца попытки")
    canvas.arrow((500, 146), (500, 172))

    step(172, "Валидация размера и маркера шаблона")
    canvas.arrow((500, 228), (500, 254))

    step(254, "Сборка Proof.lean во временном каталоге")
    canvas.arrow((500, 310), (500, 336))

    step(336, "Запуск Lean 4 без shell, с тайм-аутом")
    canvas.arrow((500, 392), (500, 418))

    canvas.diamond(500, 470, 170, 52, "Код возврата 0?")

    canvas.arrow((330, 470), (250, 470))
    canvas.text(268, 442, "нет", size=14, fill=ORANGE)
    canvas.box(50, 442, 200, 56, fill=ORANGE_SOFT, outline="#d8b98f")
    canvas.text(70, 456, "not_proved", size=15, bold=True, fill=ORANGE)

    canvas.arrow((670, 470), (750, 470))
    canvas.text(700, 442, "да", size=14, fill=GREEN)
    canvas.box(750, 442, 210, 56, fill=GREEN_SOFT, outline="#9dc3ae")
    canvas.text(770, 456, "proved", size=15, bold=True, fill=GREEN)

    canvas.line((150, 498), (150, 560))
    canvas.line((855, 498), (855, 560))
    canvas.line((150, 560), (855, 560))
    canvas.arrow((500, 560), (500, 592))

    canvas.box(230, 592, 540, 56, fill="white")
    canvas.text(250, 610, "Запись запуска в историю", size=16)
    canvas.arrow((500, 648), (500, 674))

    step(674, "Ответ: статус, время, диагностика", fill=ACCENT_SOFT)
    canvas.arrow((500, 730), (500, 756))

    canvas.box(390, 756, 220, 44, fill=ACCENT_SOFT)
    canvas.text(500, 768, "Конец", size=17, bold=True, fill=ACCENT, anchor="ma")

    canvas.save("verification-flow.png")


def auto_proof_flow() -> None:
    canvas = Canvas(1000, 700)

    canvas.box(300, 20, 400, 44, fill=ACCENT_SOFT)
    canvas.text(500, 32, "Запрос автодоказательства", size=17, bold=True, fill=ACCENT, anchor="ma")
    canvas.arrow((500, 64), (500, 92))

    canvas.box(210, 92, 580, 56, fill="white")
    canvas.text(230, 110, "Кандидаты: hints, exact?, simp, simp_all", size=16)
    canvas.arrow((500, 148), (500, 176))

    canvas.box(210, 176, 580, 56, fill="white")
    canvas.text(230, 194, "Проверка кандидата тем же ProofRunner", size=16)
    canvas.arrow((500, 232), (500, 260))

    canvas.diamond(500, 316, 160, 56, "Доказано?")

    canvas.arrow((660, 316), (760, 316))
    canvas.text(690, 288, "да", size=14, fill=GREEN)
    canvas.box(760, 280, 220, 72, fill=GREEN_SOFT, outline="#9dc3ae")
    canvas.wrapped(778, 296, "блок и статус proved", 190, size=14, fill=GREEN, line_height=22)

    canvas.arrow((500, 372), (500, 412))
    canvas.text(512, 384, "нет", size=14, fill=ORANGE)

    canvas.box(210, 412, 580, 64, fill=ORANGE_SOFT, outline="#d8b98f")
    canvas.wrapped(
        230,
        424,
        "следующий кандидат; подсказка «Try this:» проверяется отдельно",
        540,
        size=15,
        fill=ORANGE,
        line_height=22,
    )

    canvas.path([(208, 444), (150, 444), (150, 204), (208, 204)])
    canvas.text(48, 300, "ещё есть", size=13, fill=MUTED)
    canvas.text(48, 318, "кандидат", size=13, fill=MUTED)

    canvas.arrow((500, 476), (500, 520))
    canvas.text(512, 490, "исчерпаны", size=13, fill=MUTED)

    canvas.box(230, 520, 540, 56, fill="white")
    canvas.text(250, 538, "Бюджет времени или кандидаты исчерпаны", size=15)
    canvas.arrow((500, 576), (500, 604))

    canvas.box(300, 604, 400, 48, fill=ORANGE_SOFT, outline="#d8b98f")
    canvas.text(500, 618, "status = not_proved", size=15, bold=True, fill=ORANGE, anchor="ma")

    canvas.save("auto-proof-flow.png")


if __name__ == "__main__":
    architecture()
    data_model()
    verification_flow()
    auto_proof_flow()
