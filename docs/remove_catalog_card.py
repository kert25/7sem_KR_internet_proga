"""Удалить карточку алгоритма из каталога демонстрационной базы.

В API нет эндпоинта удаления (см. docs/ГАЙД_К_ЗАЩИТЕ.md, §10.1), поэтому лишнюю
карточку, созданную на демонстрации админского API, убирают прямо из SQLite.

Запуск из корня проекта:

    py docs/remove_catalog_card.py --list
    py docs/remove_catalog_card.py <slug>

Сервер можно не останавливать: SQLite отдаёт изменения следующему запросу,
в браузере достаточно обновить страницу каталога.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "backend" / "prooflab.db"
SEED_SLUGS = ("maximum-in-list", "linear-search")


def _connect() -> sqlite3.Connection:
    if not DB.is_file():
        sys.exit(f"База не найдена: {DB}")
    connection = sqlite3.connect(DB)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _list(connection: sqlite3.Connection) -> None:
    rows = connection.execute(
        "select a.id, a.slug, a.title,"
        " (select count(*) from proof_attempts p where p.algorithm_id = a.id) as attempts,"
        " (select count(*) from proof_runs r where r.algorithm_id = a.id) as runs"
        " from algorithms a order by a.id"
    ).fetchall()
    print(f"{len(rows)} карточек в {DB.name}:")
    for card_id, slug, title, attempts, runs in rows:
        mark = " " if slug in SEED_SLUGS else "*"
        print(f" {mark} id={card_id} {slug} — «{title}»; попыток {attempts}, прогонов {runs}")
    print("   (* — не из начального набора, обычно это лишняя карточка)")


def _remove(connection: sqlite3.Connection, slug: str) -> None:
    row = connection.execute(
        "select id, title from algorithms where slug = ?", (slug,)
    ).fetchone()
    if row is None:
        sys.exit(f"Карточки с slug «{slug}» нет в базе.")

    card_id, title = row
    if slug in SEED_SLUGS:
        sys.exit(f"«{slug}» — карточка из начального набора, удалять её нельзя.")

    attempts = connection.execute(
        "select count(*) from proof_attempts where algorithm_id = ?", (card_id,)
    ).fetchone()[0]
    runs = connection.execute(
        "select count(*) from proof_runs where algorithm_id = ?", (card_id,)
    ).fetchone()[0]

    connection.execute("delete from proof_runs where algorithm_id = ?", (card_id,))
    connection.execute("delete from proof_attempts where algorithm_id = ?", (card_id,))
    connection.execute("delete from algorithms where id = ?", (card_id,))
    connection.commit()

    print(f"Удалена карточка id={card_id} «{title}» ({slug}).")
    print(f"Вместе с ней удалено попыток: {attempts}, прогонов: {runs}.")
    left = [r[0] for r in connection.execute("select slug from algorithms order by id")]
    print(f"В каталоге осталось {len(left)}: {', '.join(left)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Удаление карточки алгоритма из демонстрационной базы."
    )
    parser.add_argument("slug", nargs="?", help="slug карточки, которую надо убрать")
    parser.add_argument("--list", action="store_true", help="показать карточки и выйти")
    args = parser.parse_args(argv)

    if not args.list and not args.slug:
        parser.error("укажи slug карточки или --list")

    connection = _connect()
    try:
        _list(connection)
        if args.slug:
            print()
            _remove(connection, args.slug)
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
