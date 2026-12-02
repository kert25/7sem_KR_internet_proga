"""Generate the diagrams used in the explanatory note.

The figures are drawn with Pillow on a compact canvas so that the text stays
readable when the picture is inserted into the document at 16 cm width. The
canvas is cropped to the drawn content, so there is no empty band under a
diagram. Run from the repository root:

    python docs/diagrams.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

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
ORANGE_BORDER = "#d8b98f"
GREEN_BORDER = "#9dc3ae"

SCALE = 2
PAD = 18


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size * SCALE)


class Canvas:
    """Drawing helper with a device-pixel scale factor and tight cropping."""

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

    def relation(
        self,
        points: list[tuple[int, int]],
        start_label: str | None = "1",
        end_label: str | None = "N",
    ) -> None:
        """Связь «один ко многим»: подпись «1» у родителя, «N» у потомка.

        Подписи ставятся только там, где для них есть место: на тесных
        ортогональных обходах роль связи читается по полям FK в таблицах.
        """

        self.path(points)
        if not start_label and not end_label:
            return
        start, second = points[0], points[1]
        end, before = points[-1], points[-2]
        if second[0] != start[0]:
            direction = 1 if second[0] > start[0] else -1
            if start_label:
                self.text(start[0] + 12 * direction, start[1] - 20, start_label, size=13,
                          fill=MUTED, anchor="la" if direction > 0 else "ra")
            if end_label:
                self.text(end[0] - 22 * direction, end[1] - 20, end_label, size=13,
                          fill=MUTED, anchor="ra" if direction > 0 else "la")
        else:
            if start_label:
                self.text(start[0] + 10, start[1] + 8, start_label, size=13, fill=MUTED)
            if end_label:
                self.text(end[0] + 10, end[1] - 20, end_label, size=13, fill=MUTED)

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
            outline=ORANGE_BORDER,
            width=2 * SCALE,
        )
        self.text(cx, cy, text, size=size, fill=ORANGE, anchor="mm")

    def save(self, name: str) -> None:
        """Сохранить, обрезав белые поля по нарисованному содержимому."""

        OUT.mkdir(parents=True, exist_ok=True)
        background = Image.new("RGB", self.image.size, "white")
        bbox = ImageChops.difference(self.image, background).getbbox()
        image = self.image
        if bbox:
            margin = PAD * SCALE
            image = self.image.crop(
                (
                    max(0, bbox[0] - margin),
                    max(0, bbox[1] - margin),
                    min(self.image.width, bbox[2] + margin),
                    min(self.image.height, bbox[3] + margin),
                )
            )
        image.save(OUT / name, dpi=(220, 220))
        print("saved", OUT / name, image.size)


def architecture() -> None:
    canvas = Canvas(1000, 620)

    canvas.text(36, 18, "Клиент", size=19, bold=True, fill=ACCENT)
    canvas.box(36, 46, 320, 120, fill=ACCENT_SOFT)
    canvas.text(56, 62, "React SPA", size=19, bold=True)
    canvas.wrapped(56, 92, "каталог · рабочее место · попытки", 270, size=15, line_height=22)
    canvas.wrapped(56, 136, "cookie: HttpOnly", 270, size=13)

    canvas.text(430, 18, "Сервер (FastAPI)", size=19, bold=True, fill=ACCENT)
    canvas.box(430, 46, 534, 374, fill=SOFT)

    canvas.box(456, 72, 482, 66, fill="white")
    canvas.text(474, 86, "API-слой", size=16, bold=True)
    canvas.text(474, 110, "маршруты, валидация, коды ответов", size=13, fill=MUTED)

    canvas.box(456, 152, 482, 62, fill="white")
    canvas.text(474, 166, "Слой сервисов", size=16, bold=True)
    canvas.text(474, 188, "сессии, попытки, каталог, права", size=13, fill=MUTED)

    canvas.box(456, 228, 232, 96, fill=GREEN_SOFT, outline=GREEN_BORDER)
    canvas.text(472, 240, "Автопоиск", size=16, bold=True, fill=GREEN)
    canvas.wrapped(472, 266, "кандидаты, exact?", 200, size=13, fill=GREEN)

    canvas.box(706, 228, 232, 96, fill="white")
    canvas.text(722, 240, "ProofRunner", size=16, bold=True)
    canvas.wrapped(722, 266, "запуск, тайм-аут", 200, size=13)

    canvas.box(456, 338, 250, 62, fill="white")
    canvas.text(474, 352, "Доступ к данным", size=16, bold=True)
    canvas.text(474, 374, "SQLAlchemy 2", size=13, fill=MUTED)

    canvas.box(36, 468, 320, 90, fill=SOFT)
    canvas.text(56, 482, "База данных", size=17, bold=True)
    canvas.text(56, 510, "SQLite / PostgreSQL", size=14, fill=MUTED)
    canvas.text(56, 532, "миграции Alembic", size=13, fill=MUTED)

    canvas.box(620, 468, 344, 90, fill=ORANGE_SOFT, outline=ORANGE_BORDER)
    canvas.text(638, 482, "Lean 4.35.0", size=17, bold=True, fill=ORANGE)
    canvas.text(638, 510, "временный каталог,", size=13, fill=ORANGE)
    canvas.text(638, 530, "тайм-аут 20 с", size=13, fill=ORANGE)

    canvas.arrow((360, 106), (428, 106))
    canvas.text(394, 62, "REST", size=13, fill=MUTED, anchor="ma")
    canvas.text(394, 80, "JSON", size=13, fill=MUTED, anchor="ma")

    canvas.path([(454, 369), (330, 369), (330, 466)])
    canvas.text(338, 340, "SQL", size=14, fill=MUTED)

    canvas.arrow((822, 326), (822, 466))
    canvas.text(834, 366, "запуск и", size=13, fill=MUTED)
    canvas.text(834, 384, "диагностика", size=13, fill=MUTED)

    canvas.arrow((690, 276), (704, 276))

    canvas.save("architecture.png")


def data_model() -> None:
    canvas = Canvas(780, 660)

    def table(x: int, y: int, w: int, title: str, rows: list[str]) -> int:
        header = 36
        row_height = 24
        height = header + row_height * len(rows) + 10
        canvas.box(x, y, w, height, fill="white")
        canvas.draw.rounded_rectangle(
            (x * SCALE, y * SCALE, (x + w) * SCALE, (y + header) * SCALE),
            radius=9 * SCALE,
            fill=ACCENT_SOFT,
            corners=(True, True, False, False),
        )
        canvas.text(x + 12, y + 9, title, size=17, bold=True, fill=ACCENT)
        for index, row in enumerate(rows):
            name, _, mark = row.partition(" ")
            canvas.text(x + 12, y + header + 6 + index * row_height, name, size=15, fill=INK)
            if mark:
                canvas.text(x + w - 10, y + header + 6 + index * row_height, mark, size=13,
                            fill=MUTED, anchor="ra")
        return height

    table(
        20, 30, 200, "users",
        ["id PK", "email UNIQUE", "display_name", "password_hash", "role", "…"],
    )
    table(540, 30, 220, "user_sessions",
          ["token_fingerprint PK", "user_id FK", "expires_at", "…"])

    table(
        20, 280, 200, "algorithms",
        ["id PK", "slug UNIQUE", "title", "proof_template", "…"],
    )
    table(
        300, 180, 220, "proof_attempts",
        ["id PK", "user_id FK", "algorithm_id FK", "title", "…"],
    )
    table(
        300, 450, 220, "proof_runs",
        ["id PK", "attempt_id FK", "mode", "status", "duration_ms"],
    )

    # users → user_sessions
    canvas.relation([(220, 80), (538, 80)])
    # users → proof_attempts (ортогональный обход между таблицами)
    canvas.relation([(220, 150), (260, 150), (260, 240), (298, 240)],
                    start_label=None, end_label=None)
    # algorithms → proof_attempts
    canvas.relation([(220, 320), (260, 320), (260, 300), (298, 300)],
                    start_label=None, end_label=None)
    # proof_attempts → proof_runs
    canvas.relation([(410, 346), (410, 448)])

    canvas.save("data-model.png")


def verification_flow() -> None:
    canvas = Canvas(1000, 800)

    def step(y: int, text: str, fill: str = "white") -> None:
        canvas.box(230, y, 540, 56, fill=fill)
        canvas.text(250, y + 16, text, size=16)

    canvas.box(390, 18, 220, 44, fill=ACCENT_SOFT)
    canvas.text(500, 30, "Начало", size=17, bold=True, fill=ACCENT, anchor="ma")
    canvas.arrow((500, 62), (500, 88))

    step(88, "Проверка сессии и владельца попытки")
    canvas.arrow((500, 144), (500, 170))

    step(170, "Валидация размера и маркера шаблона")
    canvas.arrow((500, 226), (500, 252))

    step(252, "Сборка Proof.lean во временном каталоге")
    canvas.arrow((500, 308), (500, 334))

    step(334, "Запуск Lean 4 без shell, с тайм-аутом")
    canvas.arrow((500, 390), (500, 416))

    canvas.diamond(500, 468, 170, 52, "Код возврата 0?")

    canvas.arrow((330, 468), (252, 468))
    canvas.text(270, 438, "нет", size=14, fill=ORANGE)
    canvas.box(50, 440, 200, 56, fill=ORANGE_SOFT, outline=ORANGE_BORDER)
    canvas.text(70, 454, "not_proved", size=15, bold=True, fill=ORANGE)

    canvas.arrow((670, 468), (748, 468))
    canvas.text(700, 438, "да", size=14, fill=GREEN)
    canvas.box(750, 440, 210, 56, fill=GREEN_SOFT, outline=GREEN_BORDER)
    canvas.text(770, 454, "proved", size=15, bold=True, fill=GREEN)

    canvas.line((150, 496), (150, 558))
    canvas.line((855, 496), (855, 558))
    canvas.line((150, 558), (855, 558))
    canvas.arrow((500, 558), (500, 590))

    canvas.box(230, 590, 540, 56, fill="white")
    canvas.text(250, 606, "Запись запуска в историю", size=16)
    canvas.arrow((500, 646), (500, 672))

    step(672, "Ответ: статус, время, диагностика", fill=ACCENT_SOFT)
    canvas.arrow((500, 728), (500, 754))

    canvas.box(390, 754, 220, 44, fill=ACCENT_SOFT)
    canvas.text(500, 766, "Конец", size=17, bold=True, fill=ACCENT, anchor="ma")

    canvas.save("verification-flow.png")


def auto_proof_flow() -> None:
    canvas = Canvas(1000, 660)

    canvas.box(300, 18, 400, 44, fill=ACCENT_SOFT)
    canvas.text(500, 30, "Запрос автодоказательства", size=17, bold=True, fill=ACCENT,
                anchor="ma")
    canvas.arrow((500, 62), (500, 90))

    canvas.box(210, 90, 580, 56, fill="white")
    canvas.text(230, 106, "Кандидаты: hints, exact?, simp, simp_all", size=16)
    canvas.arrow((500, 146), (500, 174))

    canvas.box(210, 174, 580, 56, fill="white")
    canvas.text(230, 190, "Проверка кандидата тем же ProofRunner", size=16)
    canvas.arrow((500, 230), (500, 258))

    canvas.diamond(500, 314, 160, 56, "Доказано?")

    canvas.arrow((660, 314), (758, 314))
    canvas.text(690, 284, "да", size=14, fill=GREEN)
    canvas.box(760, 278, 220, 72, fill=GREEN_SOFT, outline=GREEN_BORDER)
    canvas.wrapped(778, 294, "блок и статус proved", 190, size=14, fill=GREEN, line_height=22)

    canvas.arrow((500, 370), (500, 410))
    canvas.text(512, 380, "нет", size=14, fill=ORANGE)

    canvas.box(210, 410, 580, 64, fill=ORANGE_SOFT, outline=ORANGE_BORDER)
    canvas.wrapped(
        230,
        422,
        "следующий кандидат; подсказка «Try this:» проверяется отдельно",
        540,
        size=15,
        fill=ORANGE,
        line_height=22,
    )

    # Возврат в цикл: из блока «следующий кандидат» к проверке кандидата.
    canvas.path([(208, 442), (150, 442), (150, 202), (208, 202)])
    canvas.text(52, 296, "ещё есть", size=13, fill=MUTED)
    canvas.text(52, 314, "кандидат", size=13, fill=MUTED)

    canvas.arrow((500, 474), (500, 518))
    canvas.text(512, 486, "бюджет исчерпан", size=13, fill=MUTED)

    canvas.box(210, 518, 580, 56, fill="white")
    canvas.text(230, 534, "Бюджет времени или кандидаты исчерпаны", size=15)
    canvas.arrow((500, 574), (500, 602))

    canvas.box(300, 602, 400, 48, fill=ORANGE_SOFT, outline=ORANGE_BORDER)
    canvas.text(500, 616, "status = not_proved", size=15, bold=True, fill=ORANGE, anchor="ma")

    canvas.save("auto-proof-flow.png")


if __name__ == "__main__":
    architecture()
    data_model()
    verification_flow()
    auto_proof_flow()
