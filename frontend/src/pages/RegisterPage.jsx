import { useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'

import { loginRedirectTarget } from '../auth/loginRedirect'
import { SESSION_STATUS } from '../auth/session'
import { useAuth } from '../auth/useAuth'
import { ACCOUNT_TYPES, normalizeRegisterForm, registerErrorMessage, validateRegisterForm } from './registerForm'
import styles from './RegisterPage.module.css'

// Screen 2 – Register (US-01, FR-01/FR-02). Figma: "2 – Register".
// Public registration is for Adopter and Shelter Owner only. There is no automatic login:
// after 201 the user goes to Login, which shows a confirmation and keeps the email.

const FIELD_ORDER = ['role', 'fullName', 'email', 'password', 'confirmPassword']

const TEXT_FIELDS = [
  { name: 'fullName', label: 'Full name', type: 'text', autoComplete: 'name', placeholder: 'Your full name' },
  { name: 'email', label: 'Email address', type: 'email', autoComplete: 'email', placeholder: 'you@example.com', inputMode: 'email' },
  { name: 'password', label: 'Password', type: 'password', autoComplete: 'new-password', placeholder: 'Create a password' },
  { name: 'confirmPassword', label: 'Confirm password', type: 'password', autoComplete: 'new-password', placeholder: 'Re-enter your password' },
]

export default function RegisterPage() {
  const { status, user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ role: 'ADOPTER', fullName: '', email: '', password: '', confirmPassword: '' })
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const inFlight = useRef(false)
  const fieldRefs = useRef({})

  // A signed-in user does not need to register: go to their home page.
  if (status === SESSION_STATUS.ACTIVE && user) {
    return <Navigate to={loginRedirectTarget(user.role, null)} replace />
  }

  const focusField = (name) => fieldRefs.current[name]?.focus()

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => (prev[name] ? { ...prev, [name]: undefined } : prev))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (inFlight.current) return

    const values = normalizeRegisterForm(form)
    const errors = validateRegisterForm(values)
    setFieldErrors(errors)
    setFormError('')
    const firstInvalid = FIELD_ORDER.find((name) => errors[name])
    if (firstInvalid) {
      focusField(firstInvalid)
      return
    }

    inFlight.current = true
    setSubmitting(true)
    try {
      await register({ fullName: values.fullName, email: values.email, password: values.password, role: values.role })
      navigate('/login', { state: { registered: true, email: values.email } })
    } catch (error) {
      const result = registerErrorMessage(error)
      if (result.field) {
        setFieldErrors({ [result.field]: result.message })
        focusField(result.field)
      } else {
        setFormError(result.message)
      }
      inFlight.current = false
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.page}>
      <header className="topbar">
        <span className="logo">Pawradise</span>
        <span className={styles.divider} aria-hidden="true" />
        <span className={styles.pageTitle}>Register</span>
      </header>

      <main className={styles.content}>
        <section className={styles.card} aria-labelledby="register-title">
          <h1 id="register-title" className={styles.title}>
            Create your Pawradise account
          </h1>
          <p className={styles.subtitle}>Join a community helping animals find a loving home.</p>

          {formError && (
            <div className={styles.error} role="alert">
              {formError}
            </div>
          )}

          <form className={styles.form} onSubmit={handleSubmit} noValidate>
            <fieldset
              className={styles.accountTypes}
              aria-describedby={fieldErrors.role ? 'register-role-error' : undefined}
            >
              <legend className={styles.label}>Choose account type</legend>
              <div className={styles.options}>
                {ACCOUNT_TYPES.map((type, index) => (
                  <label key={type.role} className={styles.option}>
                    <input
                      ref={
                        index === 0
                          ? (el) => {
                              fieldRefs.current.role = el
                            }
                          : undefined
                      }
                      className={styles.optionInput}
                      type="radio"
                      name="role"
                      value={type.role}
                      checked={form.role === type.role}
                      onChange={handleChange}
                    />
                    <span className={styles.optionTitle}>{type.title}</span>
                    <span className={styles.optionDescription}>{type.description}</span>
                  </label>
                ))}
              </div>
              {fieldErrors.role && (
                <p id="register-role-error" className={styles.fieldError}>
                  {fieldErrors.role}
                </p>
              )}
            </fieldset>

            {TEXT_FIELDS.map((field) => {
              const id = `register-${field.name}`
              const error = fieldErrors[field.name]
              return (
                <div key={field.name} className={styles.field}>
                  <label htmlFor={id} className={styles.label}>
                    {field.label}
                  </label>
                  <input
                    id={id}
                    ref={(el) => {
                      fieldRefs.current[field.name] = el
                    }}
                    className={styles.input}
                    name={field.name}
                    type={field.type}
                    inputMode={field.inputMode}
                    autoComplete={field.autoComplete}
                    placeholder={field.placeholder}
                    value={form[field.name]}
                    onChange={handleChange}
                    aria-invalid={error ? 'true' : undefined}
                    aria-describedby={error ? `${id}-error` : undefined}
                  />
                  {error && (
                    <p id={`${id}-error`} className={styles.fieldError}>
                      {error}
                    </p>
                  )}
                </div>
              )
            })}

            <p className={styles.hint}>Admin accounts are provisioned separately and cannot be created here.</p>

            <button type="submit" className={styles.submit} disabled={submitting} aria-busy={submitting || undefined}>
              Create account
            </button>
            <span className={styles.visuallyHidden} role="status">
              {submitting ? 'Creating your account…' : ''}
            </span>
          </form>

          <p className={styles.prompt}>
            <span>Already have an account?</span>
            <Link to="/login" className={styles.promptLink}>
              Sign in
            </Link>
          </p>
        </section>
      </main>
    </div>
  )
}
