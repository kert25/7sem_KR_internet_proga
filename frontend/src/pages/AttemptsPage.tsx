import { useEffect, useState } from 'react'
import { attemptApi } from '../api/client.ts'
import type { AttemptSummary } from '../api/types.ts'
import { useAuth } from '../auth/useAuth.ts'
import { formatDateTime, statusClass, statusLabel } from '../lib/format.ts'

export function AttemptsPage() {
  const { user, loading: authLoading } = useAuth()
  const [attempts, setAttempts] = useState<AttemptSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (user === null) {
      return
    }
    let active = true
    attemptApi
      .list()
      .then((items) => {
        if (active) {
          setAttempts(items)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Не удалось загрузить попытки.')
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })
    return () => {
      active = false
    }
  }, [user])

  async function handleDelete(attemptId: number) {
    setError(null)
    try {
      await attemptApi.remove(attemptId)
      setAttempts((current) => current.filter((item) => item.id !== attemptId))
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не удалось удалить попытку.')
    }
  }

  if (authLoading) {
    return <p className="notice">Проверяем сеанс…</p>
  }

  if (user === null) {
    return (
      <section className="content-section">
        <p className="notice notice-hint">
          Список попыток доступен после <a href="#/login">входа в систему</a>.
        </p>
      </section>
    )
  }

  return (
    <section className="content-section" aria-labelledby="attempts-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Личный кабинет</p>
          <h2 id="attempts-title">Мои попытки доказательств</h2>
        </div>
        <span className="catalog-count">{attempts.length} сохранено</span>
      </div>

      {error !== null && <p className="notice notice-error">{error}</p>}
      {loading && <p className="notice">Загружаем попытки…</p>}

      {!loading && attempts.length === 0 && (
        <p className="notice">
          Сохранённых попыток нет. Откройте <a href="#/">каталог</a>, выберите алгоритм
          и сохраните доказательство.
        </p>
      )}

      {!loading && attempts.length > 0 && (
        <ul className="attempt-list">
          {attempts.map((attempt) => (
            <li className="attempt-row" key={attempt.id}>
              <div className="attempt-main">
                <a
                  className="attempt-title"
                  href={`#/algorithm/${attempt.algorithm_slug}?attempt=${attempt.id}`}
                >
                  {attempt.title}
                </a>
                <p className="muted">
                  {attempt.algorithm_title} · обновлено {formatDateTime(attempt.updated_at)}
                </p>
              </div>
              <span className={statusClass(attempt.last_status)}>
                {statusLabel(attempt.last_status)}
              </span>
              <div className="attempt-actions">
                <a
                  className="secondary-button"
                  href={`#/algorithm/${attempt.algorithm_slug}?attempt=${attempt.id}`}
                >
                  Открыть
                </a>
                <button
                  className="danger-button"
                  type="button"
                  onClick={() => void handleDelete(attempt.id)}
                >
                  Удалить
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
