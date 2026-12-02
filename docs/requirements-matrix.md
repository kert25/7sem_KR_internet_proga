# Матрица прослеживаемости требований

| Требование | Раздел ПЗ | Код | Тест | Итог |
|---|---|---|---|---|
| FR-01 Аутентификация: регистрация, вход, выход, серверные сессии | 4.2 Описание логической структуры | `backend/app/api/auth.py`, `backend/app/services/auth.py` | `backend/tests/test_auth.py` | OK |
| FR-02 Каталог алгоритмов с описанием и спецификациями | 4.1 Функциональное назначение | `backend/app/api/algorithms.py`, `backend/app/services/algorithm_catalog.py` | `backend/tests/test_catalog.py` | OK |
| FR-03 Формальные модели алгоритмов в Lean 4 | 3.3 Формализация алгоритмов в Lean 4 | `lean/ProofLab/Basic.lean`, `lean/ProofLab/LinearSearch.lean` | `backend/tests/test_catalog.py` | OK |
| FR-04 Попытки доказательств: создание, изменение, удаление | 4.2 Описание логической структуры | `backend/app/api/attempts.py`, `backend/app/services/attempts.py` | `backend/tests/test_attempts.py` | OK |
| FR-05 Серверная проверка доказательства с таймаутом и изоляцией | 3.4 Алгоритм проверки доказательства | `backend/app/services/proof_runner.py` | `backend/tests/test_proof_runner.py`, `backend/tests/test_proofs.py` | OK |
| FR-06 Автоматический поиск доказательства по библиотеке тактик | 3.5 Автоматический поиск доказательства | `backend/app/services/proof_runner.py`, `backend/app/services/proof_templates.py` | `backend/tests/test_proofs.py` | OK |
| FR-07 История запусков и показ диагностики Lean | 5.2 Выполнение приложения | `backend/app/api/attempts.py`, `frontend/src/pages/AttemptsPage.tsx` | `backend/tests/test_attempts.py` | OK |
| FR-08 Административное управление каталогом алгоритмов | 2.2 Требования к веб-приложению | `backend/app/api/admin.py` | — | OK |
