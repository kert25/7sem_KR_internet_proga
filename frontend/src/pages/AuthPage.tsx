import { useState } from 'react'
import { useAuth } from '../auth/useAuth.ts'
import { navigate } from '../router.ts'

type Mode = 'login' | 'register'

export function AuthPage() {
  const { user, login, register } = useAuth()
  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register(email, displayName, password)
      }
      navigate('/')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Не удалось выполнить вход.')
    } finally {
      setBusy(false)
    }
  }

  if (user !== null) {
    return (
      <section className="content-section auth-section">
        <p className="notice notice-ok">
          Вы вошли как <strong>{user.display_name}</strong> ({user.email}).
        </p>
        <div className="button-row">
          <a className="primary-button" href="#/">
            Перейти в каталог
          </a>
          <a className="secondary-button" href="#/attempts">
            Мои попытки
          </a>
        </div>
      </section>
    )
  }

  return (
    <section className="content-section auth-section" aria-labelledby="auth-title">
      <div className="auth-card">
        <p className="eyebrow">Личный кабинет</p>
        <h2 id="auth-title">
          {mode === 'login' ? 'Вход в ProofLab' : 'Регистрация в ProofLab'}
        </h2>

        <div className="tabs" role="tablist" aria-label="Режим формы">
          <button
            type="button"
            role="tab"
            aria-selected={mode === 'login'}
            className={mode === 'login' ? 'tab tab-active' : 'tab'}
            onClick={() => setMode('login')}
          >
            Вход
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === 'register'}
            className={mode === 'register' ? 'tab tab-active' : 'tab'}
            onClick={() => setMode('register')}
          >
            Регистрация
          </button>
        </div>

        <form className="auth-form" onSubmit={(event) => void handleSubmit(event)}>
          <label className="field">
            <span>Электронная почта</span>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </label>

          {mode === 'register' && (
            <label className="field">
              <span>Отображаемое имя</span>
              <input
                type="text"
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
                autoComplete="name"
                minLength={2}
                required
              />
            </label>
          )}

          <label className="field">
            <span>Пароль</span>
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              minLength={8}
              required
            />
          </label>

          {mode === 'register' && (
            <p className="hint">
              Пароль должен содержать не менее 8 символов, буквы и цифры.
            </p>
          )}

          {error !== null && <p className="notice notice-error">{error}</p>}

          <button className="primary-button" type="submit" disabled={busy}>
            {busy ? 'Подождите…' : mode === 'login' ? 'Войти' : 'Зарегистрироваться'}
          </button>
        </form>
      </div>
    </section>
  )
}
