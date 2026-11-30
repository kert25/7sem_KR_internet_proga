import './App.css'
import { useAuth } from './auth/useAuth.ts'
import { AttemptsPage } from './pages/AttemptsPage.tsx'
import { AuthPage } from './pages/AuthPage.tsx'
import { CatalogPage } from './pages/CatalogPage.tsx'
import { WorkspacePage } from './pages/WorkspacePage.tsx'
import { navigate, useRoute } from './router.ts'

const API_DOCS_URL = 'http://localhost:8000/docs'

function App() {
  const route = useRoute()
  const { user, logout } = useAuth()

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <a className="brand" href="#/" aria-label="ProofLab — на главную">
          <span className="brand-mark">⊢</span>
          <span>ProofLab</span>
        </a>
        <nav aria-label="Основная навигация">
          <a href="#/">Алгоритмы</a>
          <a href="#/attempts">Мои попытки</a>
          {user === null ? (
            <a className="nav-login" href="#/login">
              Войти
            </a>
          ) : (
            <span className="user-box">
              <span className="user-name">{user.display_name}</span>
              <button className="nav-login" type="button" onClick={() => void handleLogout()}>
                Выйти
              </button>
            </span>
          )}
        </nav>
      </header>

      <main>
        {route.name === 'catalog' && <CatalogPage />}
        {route.name === 'algorithm' && (
          <WorkspacePage
            key={`${route.slug}:${route.attemptId ?? 0}`}
            slug={route.slug}
            attemptId={route.attemptId}
          />
        )}
        {route.name === 'attempts' && <AttemptsPage />}
        {route.name === 'auth' && <AuthPage />}
        {route.name === 'not-found' && (
          <section className="content-section">
            <p className="notice notice-error">Страница не найдена.</p>
            <a className="text-link" href="#/">
              ← Вернуться в каталог
            </a>
          </section>
        )}
      </main>

      <footer className="site-footer">
        <p>ProofLab — курсовая работа по дисциплине «Интернет-программирование».</p>
        <p className="muted">
          Проверка доказательств: Lean 4 · API:{' '}
          <a href={API_DOCS_URL} target="_blank" rel="noreferrer">
            OpenAPI
          </a>
        </p>
      </footer>
    </div>
  )
}

export default App
