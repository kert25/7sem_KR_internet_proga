import { useEffect, useState } from 'react'
import { algorithmApi } from '../api/client.ts'
import type { AlgorithmSummary } from '../api/types.ts'

export function CatalogPage() {
  const [algorithms, setAlgorithms] = useState<AlgorithmSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    algorithmApi
      .list()
      .then((catalog) => {
        if (active) {
          setAlgorithms(catalog)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Не удалось загрузить каталог.')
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
  }, [])

  return (
    <>
      <section className="hero">
        <p className="eyebrow">Interactive theorem proving · Lean 4</p>
        <h1>Доказывайте корректность алгоритмов, а не только тестируйте их</h1>
        <p className="hero-copy">
          Веб-среда для изучения формальных спецификаций, инвариантов циклов и
          интерактивных доказательств. Каталог содержит готовые формальные модели,
          проверяемые настоящим proof assistant.
        </p>
        <a className="primary-button" href="#/algorithm/maximum-in-list">
          Открыть рабочее место <span aria-hidden="true">→</span>
        </a>
      </section>

      <section className="content-section" id="algorithms" aria-labelledby="algorithms-title">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Библиотека примеров</p>
            <h2 id="algorithms-title">Поддерживаемые алгоритмы</h2>
          </div>
          <span className="catalog-count">
            {loading ? 'загрузка…' : `${algorithms.length} в каталоге`}
          </span>
        </div>

        {error !== null && <p className="notice notice-error">{error}</p>}
        {loading && error === null && <p className="notice">Загружаем каталог…</p>}

        {!loading && error === null && (
          <div className="algorithm-grid">
            {algorithms.map((algorithm) => (
              <article className="algorithm-card" key={algorithm.slug}>
                <div className="card-meta">
                  <span>{algorithm.category}</span>
                  <span>{algorithm.difficulty}</span>
                </div>
                <h3>{algorithm.title}</h3>
                <p>{algorithm.short_description}</p>
                <a className="card-link" href={`#/algorithm/${algorithm.slug}`}>
                  Изучить спецификацию <span aria-hidden="true">→</span>
                </a>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="content-section">
        <div className="feature-grid">
          <div className="feature">
            <h3>Формальная спецификация</h3>
            <p>
              Предусловие, постусловие и инвариант цикла записаны в терминах Lean и
              доступны для изучения до попытки доказательства.
            </p>
          </div>
          <div className="feature">
            <h3>Проверка на сервере</h3>
            <p>
              Доказательство собирается с неизменяемым шаблоном и проверяется Lean 4 в
              изолированном временном каталоге с ограничением времени.
            </p>
          </div>
          <div className="feature">
            <h3>Автоматический поиск</h3>
            <p>
              Режим автодоказательства перебирает библиотеку тактик и подсказки Lean,
              возвращая найденный скрипт для повторного использования.
            </p>
          </div>
        </div>
      </section>
    </>
  )
}
