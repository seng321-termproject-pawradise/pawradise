import { useRef, useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { loginRedirectTarget } from '../auth/loginRedirect'
import { SESSION_STATUS } from '../auth/session'
import { useAuth } from '../auth/useAuth'
import { errorInfo } from '../components/errors/errorInfo'
import styles from './LoginPage.module.css'

// Screen 1 – Login (US-01, FR-01/FR-02). Figma: "1 – Login".
// "Remember me" and "Forgot password?" are left out on purpose: the backend has no support for them.

const EMAIL_PATTERN = /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/

function validate({ email, password }) {
  const errors = {}
  if (!email) errors.email = 'Enter your email address.'
  else if (!EMAIL_PATTERN.test(email)) errors.email = 'Enter a valid email address, for example you@example.com.'
  if (!password) errors.password = 'Enter your password.'
  return errors
}

// On this screen a 401 means wrong credentials, not an expired session, so the shared
// ErrorBanner (which shows "Your session has expired" for 401) is not used here.
function loginErrorMessage(error) {
  const serverMessage = error?.message && error.message !== 'Request failed' ? error.message : null
  switch (error?.status) {
    case 401:
      return serverMessage ?? 'Invalid email or password.'
    case 403:
      return serverMessage ?? 'You cannot log in with this account.'
    case 400:
      return 'Please enter a valid email address and password.'
    case 0:
      return 'We could not reach the server. Check your connection and try again.'
    default:
      return 'Something went wrong. Please try again.'
  }
}

const SESSION_EXPIRED = errorInfo({ status: 401 })

export default function LoginPage() {
  const { status, user, login } = useAuth()
  const location = useLocation()
  // After registration (Screen 2) the email is kept so only the password is needed.
  const [form, setForm] = useState(() => ({ email: location.state?.email ?? '', password: '' }))
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const inFlight = useRef(false)
  const emailRef = useRef(null)
  const passwordRef = useRef(null)

  // A signed-in user (already signed in, or just signed in below) leaves this screen:
  // back to the page they wanted if their role may open it, otherwise to their home page.
  if (status === SESSION_STATUS.ACTIVE && user) {
    return <Navigate to={loginRedirectTarget(user.role, location.state?.from)} replace />
  }

  const sessionExpired = location.state?.reason === SESSION_STATUS.EXPIRED || status === SESSION_STATUS.EXPIRED
  const registered = location.state?.registered === true && !sessionExpired

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => (prev[name] ? { ...prev, [name]: undefined } : prev))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (inFlight.current) return

    const values = { email: form.email.trim(), password: form.password }
    const errors = validate(values)
    setFieldErrors(errors)
    setFormError('')
    if (errors.email) {
      emailRef.current?.focus()
      return
    }
    if (errors.password) {
      passwordRef.current?.focus()
      return
    }

    inFlight.current = true
    setSubmitting(true)
    try {
      await login(values.email, values.password)
      // Success: the session becomes active and the redirect above takes over.
    } catch (error) {
      setFormError(loginErrorMessage(error))
      setForm((prev) => ({ ...prev, password: '' }))
      passwordRef.current?.focus()
    } finally {
      inFlight.current = false
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.page}>
      <header className="topbar">
        <span className="logo">Pawradise</span>
        <span className={styles.divider} aria-hidden="true" />
        <span className={styles.pageTitle}>Login</span>
      </header>

      <main className={styles.content}>
        <section className={styles.card} aria-labelledby="login-title">
          <h1 id="login-title" className={styles.title}>
            Welcome back
          </h1>
          <p className={styles.subtitle}>Sign in to continue your adoption journey.</p>

          {sessionExpired && !formError && (
            <div className={styles.notice} role="status">
              <strong>{SESSION_EXPIRED.title}</strong>
              <span>{SESSION_EXPIRED.message}</span>
            </div>
          )}
          {registered && !formError && (
            <div className={styles.notice} role="status">
              <strong>Your account has been created</strong>
              <span>Sign in with your email and password to continue.</span>
            </div>
          )}
          {formError && (
            <div className={styles.error} role="alert">
              {formError}
            </div>
          )}

          <form className={styles.form} onSubmit={handleSubmit} noValidate>
            <div className={styles.field}>
              <label htmlFor="login-email" className={styles.label}>
                Email address
              </label>
              <input
                id="login-email"
                ref={emailRef}
                className={styles.input}
                name="email"
                type="email"
                inputMode="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={handleChange}
                aria-invalid={fieldErrors.email ? 'true' : undefined}
                aria-describedby={fieldErrors.email ? 'login-email-error' : undefined}
              />
              {fieldErrors.email && (
                <p id="login-email-error" className={styles.fieldError}>
                  {fieldErrors.email}
                </p>
              )}
            </div>

            <div className={styles.field}>
              <label htmlFor="login-password" className={styles.label}>
                Password
              </label>
              <input
                id="login-password"
                ref={passwordRef}
                className={styles.input}
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                value={form.password}
                onChange={handleChange}
                aria-invalid={fieldErrors.password ? 'true' : undefined}
                aria-describedby={fieldErrors.password ? 'login-password-error' : undefined}
              />
              {fieldErrors.password && (
                <p id="login-password-error" className={styles.fieldError}>
                  {fieldErrors.password}
                </p>
              )}
            </div>

            {/* The label and width stay the same while loading (Figma button rules). */}
            <button type="submit" className={styles.submit} disabled={submitting} aria-busy={submitting || undefined}>
              Sign in
            </button>
            <span className={styles.visuallyHidden} role="status">
              {submitting ? 'Signing in…' : ''}
            </span>
          </form>

          <p className={styles.prompt}>
            <span>New to Pawradise?</span>
            <Link to="/register" className={styles.promptLink}>
              Create an account
            </Link>
          </p>
        </section>
      </main>
    </div>
  )
}
