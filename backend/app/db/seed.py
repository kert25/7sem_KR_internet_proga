"""Initial catalogue of algorithms and the bootstrap administrator account."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import Algorithm, User

MAXIMUM_TEMPLATE = """import ProofLab

namespace ProofLab

/-
Постусловие алгоритма поиска максимума: каждый элемент непустого списка
не превосходит вычисленного результата.
-/
theorem maximum_in_list_correct (initial value : Nat) (tail : List Nat)
    (membership : value ∈ initial :: tail) : value ≤ maximumFrom initial tail := {{USER_PROOF}}

end ProofLab
"""

LINEAR_SEARCH_TEMPLATE = """import ProofLab

namespace ProofLab

/-
Полнота алгоритма линейного поиска: если результат равен `none`,
то искомого значения в списке нет.
-/
theorem linear_search_complete (target : Nat) (values : List Nat)
    (notFound : linearSearch target values = none) : target ∉ values := {{USER_PROOF}}

end ProofLab
"""

ALGORITHM_SEEDS: tuple[dict[str, object], ...] = (
    {
        "slug": "maximum-in-list",
        "title": "Поиск максимума в списке",
        "category": "Обработка последовательностей",
        "difficulty": "Начальный",
        "short_description": (
            "Поиск наибольшего значения в непустой последовательности натуральных чисел."
        ),
        "description": (
            "Алгоритм последовательно просматривает элементы списка и хранит текущий "
            "максимум. Корректность основывается на инварианте: после обработки префикса "
            "текущий максимум не меньше каждого элемента этого префикса."
        ),
        "input_data": "Непустой список натуральных чисел.",
        "output_data": "Натуральное число — максимум входного списка.",
        "preconditions": "Входной список содержит хотя бы один элемент.",
        "postconditions": (
            "Каждый элемент входного списка не больше результата алгоритма. "
            "Свойство доказано в Lean 4 теоремой member_le_maximumFrom."
        ),
        "invariant_description": (
            "После обработки первых i элементов переменная maximum равна максимуму "
            "обработанного префикса."
        ),
        "pseudocode": (
            "maximum ← first(values)\n"
            "for each value in values after first(values):\n"
            "    if value > maximum:\n"
            "        maximum ← value\n"
            "return maximum"
        ),
        "proof_template": MAXIMUM_TEMPLATE,
        "default_proof": (
            "by\n"
            "  exact member_le_maximumFrom initial value tail membership\n"
        ),
        "auto_proof_hints": [
            "by\n  exact member_le_maximumFrom initial value tail membership",
            "by\n  simpa using member_le_maximumFrom initial value tail membership",
        ],
    },
    {
        "slug": "linear-search",
        "title": "Линейный поиск",
        "category": "Поиск",
        "difficulty": "Начальный",
        "short_description": (
            "Последовательный поиск значения в списке с проверкой корректности "
            "отрицательного результата."
        ),
        "description": (
            "Алгоритм проверяет элементы списка слева направо и возвращает индекс "
            "первого совпадения либо признак отсутствия. Формальная спецификация "
            "связывает отрицательный результат с отсутствием значения в списке."
        ),
        "input_data": "Список натуральных чисел и искомое натуральное число.",
        "output_data": (
            "Индекс найденного элемента или признак отсутствия элемента в списке."
        ),
        "preconditions": "Дополнительные предусловия отсутствуют.",
        "postconditions": (
            "Если элемент не найден, искомое значение отсутствует в списке. "
            "Свойство доказано в Lean 4 теоремой linearSearch_absent."
        ),
        "invariant_description": (
            "Перед проверкой элемента с индексом i искомое значение отсутствует "
            "в префиксе длины i."
        ),
        "pseudocode": (
            "for index, value in enumerate(values):\n"
            "    if value = target:\n"
            "        return index\n"
            "return not_found"
        ),
        "proof_template": LINEAR_SEARCH_TEMPLATE,
        "default_proof": "by\n  exact linearSearch_absent values notFound\n",
        "auto_proof_hints": [
            "by\n  exact linearSearch_absent values notFound",
            "by\n  simpa using linearSearch_absent values notFound",
        ],
    },
)


def seed_initial_data(session: Session) -> None:
    """Insert the bootstrap administrator and the initial algorithm catalogue."""

    settings = get_settings()

    admin = session.scalar(select(User).where(User.email == settings.admin_email))
    if admin is None:
        session.add(
            User(
                email=settings.admin_email,
                display_name="Администратор ProofLab",
                password_hash=hash_password(settings.admin_password),
                role="admin",
            )
        )

    existing = set(session.scalars(select(Algorithm.slug)).all())
    for seed in ALGORITHM_SEEDS:
        if seed["slug"] in existing:
            continue
        session.add(Algorithm(**seed))

    session.commit()
