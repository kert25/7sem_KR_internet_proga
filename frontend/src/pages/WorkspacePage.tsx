import { useCallback, useEffect, useState } from 'react'
import { algorithmApi, attemptApi } from '../api/client.ts'
import type {
  AlgorithmDetail,
  AttemptDetail,
  ProofResult,
  Run,
} from '../api/types.ts'
import { useAuth } from '../auth/useAuth.ts'
import {
  formatDateTime,
  formatDuration,
  statusClass,
  statusLabel,
} from '../lib/format.ts'

type WorkspacePageProps = {
  slug: string
  attemptId: number | null
}

const DEFAULT_TITLE = 'Моя попытка'

export function WorkspacePage({ slug, attemptId }: WorkspacePageProps) {
  const { user } = useAuth()
  const [algorithm, setAlgorithm] = useState<AlgorithmDetail | null>(null)
  const [attempt, setAttempt] = useState<AttemptDetail | null>(null)
  const [title, setTitle] = useState(DEFAULT_TITLE)
  const [proofCode, setProofCode] = useState('')
  const [result, setResult] = useState<ProofResult | null>(null)
  const [runs, setRuns] = useState<Run[]>([])
  const [busy, setBusy] = useState<'verify' | 'auto' | 'save' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    algorithmApi
      .detail(slug)
      .then((detail) => {
        if (!active) {
          return
        }
        setAlgorithm(detail)
        setProofCode(detail.default_proof)
        setTitle(`${DEFAULT_TITLE}: ${detail.title}`)
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Не удалось загрузить алгоритм.')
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
  }, [slug])

  useEffect(() => {
    if (attemptId === null || user === null) {
      return
    }
    let active = true
    attemptApi
      .detail(attemptId)
      .then((detail) => {
        if (!active) {
          return
        }
        setAttempt(detail)
        setProofCode(detail.proof_code)
        setTitle(detail.title)
        return attemptApi.runs(attemptId)
      })
      .then((history) => {
        if (active && history !== undefined) {
          setRuns(history)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Не удалось загрузить попытку.')
        }
      })
    return () => {
      active = false
    }
  }, [attemptId, user])

  const reloadRuns = useCallback(async (id: number) => {
    try {
      setRuns(await attemptApi.runs(id))
    } catch {
      // История запусков не критична для основного сценария.
    }
  }, [])

  async function handleVerify() {
    setError(null)
    setNotice(null)
    if (user === null) {
      setError('Для запуска проверки войдите в систему.')
      return
    }
    if (proofCode.trim().length === 0) {
      setError('Введите доказательный блок.')
      return
    }
    setBusy('verify')
    try {
      const response = await algorithmApi.verify(slug, proofCode, attempt?.id ?? null)
      setResult(response)
      if (attempt !== null) {
        await reloadRuns(attempt.id)
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не удалось проверить доказательство.')
    } finally {
      setBusy(null)
    }
  }

  async function handleAutoProve() {
    setError(null)
    setNotice(null)
    if (user === null) {
      setError('Для автоматического поиска войдите в систему.')
      return
    }
    setBusy('auto')
    try {
      const response = await algorithmApi.autoProve(slug)
      setResult(response)
      if (response.proof_code !== null) {
        setProofCode(response.proof_code)
        setNotice('Доказательство найдено автоматически и подставлено в редактор.')
      } else {
        setNotice('Автоматический поиск не нашёл доказательство за отведённое время.')
      }
      if (attempt !== null) {
        await reloadRuns(attempt.id)
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не удалось выполнить автопоиск.')
    } finally {
      setBusy(null)
    }
  }

  async function handleSave() {
    setError(null)
    setNotice(null)
    if (user === null) {
      setError('Для сохранения попытки войдите в систему.')
      return
    }
    if (title.trim().length === 0) {
      setError('Укажите название попытки.')
      return
    }
    setBusy('save')
    try {
      if (attempt === null) {
        const created = await attemptApi.create(slug, title, proofCode)
        setAttempt(created)
        setNotice('Попытка сохранена. Дальнейшие запуски будут записаны в её историю.')
      } else {
        const updated = await attemptApi.update(attempt.id, title, proofCode)
        setAttempt(updated)
        setNotice('Изменения сохранены.')
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не удалось сохранить попытку.')
    } finally {
      setBusy(null)
    }
  }

  if (loading) {
    return <p className="notice">Загружаем спецификацию…</p>
  }

  if (algorithm === null) {
    return (
      <section className="content-section">
        <p className="notice notice-error">{error ?? 'Алгоритм не найден.'}</p>
        <a className="text-link" href="#/">
          ← Вернуться в каталог
        </a>
      </section>
    )
  }

  return (
    <section className="content-section" aria-labelledby="workspace-title">
      <a className="text-link" href="#/">
        ← Каталог алгоритмов
      </a>

      <div className="section-heading workspace-heading">
        <div>
          <p className="eyebrow">{algorithm.category}</p>
          <h2 id="workspace-title">{algorithm.title}</h2>
        </div>
        <span className="status-chip">{algorithm.difficulty}</span>
      </div>

      {user === null && (
        <p className="notice notice-hint">
          Вы работаете как гость: спецификации доступны, но проверка и сохранение
          попыток требуют <a href="#/login">входа в систему</a>.
        </p>
      )}

      {error !== null && <p className="notice notice-error">{error}</p>}
      {notice !== null && <p className="notice notice-ok">{notice}</p>}

      <div className="workspace-grid">
        <aside className="specification-panel">
          <h3>Формальная спецификация</h3>
          <p>{algorithm.description}</p>
          <dl>
            <div>
              <dt>Входные данные</dt>
              <dd>{algorithm.input_data}</dd>
            </div>
            <div>
              <dt>Выходные данные</dt>
              <dd>{algorithm.output_data}</dd>
            </div>
            <div>
              <dt>Предусловие</dt>
              <dd>{algorithm.preconditions}</dd>
            </div>
            <div>
              <dt>Постусловие</dt>
              <dd>{algorithm.postconditions}</dd>
            </div>
            {algorithm.invariant_description !== null && (
              <div>
                <dt>Инвариант</dt>
                <dd>{algorithm.invariant_description}</dd>
              </div>
            )}
          </dl>
          <h4>Псевдокод</h4>
          <pre>{algorithm.pseudocode}</pre>
          <h4>Доказываемая теорема</h4>
          <pre>{algorithm.proof_template.replace('{{USER_PROOF}}', '⟨ваш блок⟩')}</pre>
        </aside>

        <div className="proof-panel">
          <div className="editor-heading">
            <div>
              <h3>Доказательный блок</h3>
              <p>Введите тактики Lean 4 и отправьте их на проверку.</p>
            </div>
            <span className="file-label">Proof.lean</span>
          </div>

          <label className="sr-only" htmlFor="proof-code">
            Доказательный блок Lean
          </label>
          <textarea
            id="proof-code"
            value={proofCode}
            onChange={(event) => setProofCode(event.target.value)}
            spellCheck={false}
          />

          <label className="field">
            <span>Название попытки</span>
            <input
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={160}
            />
          </label>

          <div className="editor-actions">
            <div className="button-row">
              <button
                className="primary-button"
                type="button"
                onClick={() => void handleVerify()}
                disabled={busy !== null || proofCode.trim().length === 0}
              >
                {busy === 'verify' ? 'Проверяем…' : 'Проверить доказательство'}
              </button>
              <button
                className="secondary-button"
                type="button"
                onClick={() => void handleAutoProve()}
                disabled={busy !== null}
              >
                {busy === 'auto' ? 'Ищем доказательство…' : 'Доказать автоматически'}
              </button>
              <button
                className="secondary-button"
                type="button"
                onClick={() => void handleSave()}
                disabled={busy !== null}
              >
                {busy === 'save' ? 'Сохраняем…' : attempt === null ? 'Сохранить попытку' : 'Сохранить изменения'}
              </button>
            </div>
          </div>

          {result !== null && (
            <div className={`proof-result proof-result-${result.status}`} role="status">
              <div>
                <strong>{statusLabel(result.status)}</strong>
                <span>{formatDuration(result.duration_ms)}</span>
              </div>
              <pre>{result.diagnostic}</pre>
            </div>
          )}

          {attempt !== null && (
            <div className="history-block">
              <h4>История запусков этой попытки</h4>
              {runs.length === 0 ? (
                <p className="muted">Запусков пока не было.</p>
              ) : (
                <table className="run-table">
                  <thead>
                    <tr>
                      <th>Время</th>
                      <th>Режим</th>
                      <th>Статус</th>
                      <th>Длительность</th>
                    </tr>
                  </thead>
                  <tbody>
                    {runs.map((run) => (
                      <tr key={run.id}>
                        <td>{formatDateTime(run.created_at)}</td>
                        <td>{run.mode === 'auto' ? 'авто' : 'ручной'}</td>
                        <td>
                          <span className={statusClass(run.status)}>
                            {statusLabel(run.status)}
                          </span>
                        </td>
                        <td>{formatDuration(run.duration_ms)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
