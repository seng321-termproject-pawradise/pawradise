import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimal } from '../api/animalDetail'
import { submitApplication } from '../api/applicationSubmit'
import { useAuth } from '../auth/useAuth'
import ErrorBanner from '../components/errors/ErrorBanner'
import ErrorState from '../components/errors/ErrorState'
import { animalSubtitle, applyAvailability, detailView, normalizeAnimal, parseAnimalId } from './animalDetail'
import {
  EMPTY_APPLICATION,
  EMPTY_DOCUMENT,
  LIVING_ARRANGEMENTS,
  NOTE_MAX,
  buildApplication,
  needsApartmentPermission,
  submitErrorResult,
  validateApplication,
} from './applicationForm'
import styles from './AdoptionApplicationPage.module.css'

// Screen 5 – Adoption Application Form (US-12, FR-16). Figma: "5 – Adoption Application Form".
// The form follows the API (NewApplication): living arrangement, document links and a note.
// Not in the API, so not shown: full name, phone, household members, file upload (A-06).
// The animal id comes from the route (/animals/:animalId/apply), so a reload keeps working.

function FieldError({ id, message }) {
  if (!message) return null
  return (
    <p id={id} className={styles.fieldError}>
      {message}
    </p>
  )
}

export default function AdoptionApplicationPage() {
  const { animalId: param } = useParams()
  const { user } = useAuth()
  const animalId = parseAnimalId(param)

  const [reloadKey, setReloadKey] = useState(0)
  const requestKey = `${animalId}:${reloadKey}`
  const [loaded, setLoaded] = useState({ key: null, animal: null, error: null })

  const [form, setForm] = useState(EMPTY_APPLICATION)
  const [fieldErrors, setFieldErrors] = useState({})
  const [submitError, setSubmitError] = useState(null) // { banner } or { message }
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState(null) // the created Application
  const inFlight = useRef(false)
  const errorSummaryRef = useRef(null)
  const nextRowKey = useRef(1) // stable React keys for document rows (not sent to the API)

  useEffect(() => {
    if (animalId === null) return undefined
    let active = true
    const key = `${animalId}:${reloadKey}`
    getAnimal(animalId)
      .then((data) => normalizeAnimal(data))
      .then(
        (animal) => active && setLoaded({ key, animal, error: null }),
        (error) => active && setLoaded({ key, animal: null, error }),
      )
    return () => {
      active = false
    }
  }, [animalId, reloadKey])

  if (animalId === null) {
    return <ErrorState error={{ status: 404 }} backTo="/animals" backLabel="Back to animals" />
  }

  const view = detailView({ loading: loaded.key !== requestKey, ...loaded })
  if (view === 'loading') {
    return (
      <p className={styles.state} role="status">
        Loading application form…
      </p>
    )
  }
  if (view === 'notFound' || view === 'forbidden') {
    return <ErrorState error={loaded.error ?? { status: 404 }} backTo="/animals" backLabel="Back to animals" />
  }
  if (view === 'error') {
    return (
      <div className={styles.narrow}>
        <ErrorBanner error={loaded.error} onRetry={() => setReloadKey((key) => key + 1)} />
        <Link to="/animals" className={styles.secondaryButton}>
          Back to animals
        </Link>
      </div>
    )
  }

  const { animal } = loaded
  const detailPath = `/animals/${animal.id}`

  // After 201: the form is replaced, so it cannot be sent twice.
  if (submitted) {
    return (
      <section className={styles.narrow} aria-labelledby="application-sent">
        <div className={styles.success} role="status">
          <h1 id="application-sent" className={styles.successTitle}>
            Application submitted
          </h1>
          <p>
            Your application for {animal.name} has been sent to the shelter. Its status is {submitted.status ?? 'Pending'}.
          </p>
        </div>
        <div className={styles.row}>
          {submitted.id !== undefined && (
            <Link to={`/my-applications/${submitted.id}`} className={styles.primaryButton}>
              View my application
            </Link>
          )}
          <Link to="/animals" className={styles.secondaryButton}>
            Back to animals
          </Link>
        </div>
      </section>
    )
  }

  const apply = applyAvailability(animal, user)
  if (!apply.allowed) {
    return (
      <section className={styles.narrow} aria-labelledby="application-title">
        <h1 id="application-title" className={styles.title}>
          Adoption application
        </h1>
        <p className={styles.notice} role="note">
          {apply.reason}
        </p>
        <Link to={detailPath} className={styles.secondaryButton}>
          Back to {animal.name}
        </Link>
      </section>
    )
  }

  const permissionRequired = needsApartmentPermission(animal, form.livingArrangement)

  const clearError = (name) => setFieldErrors((prev) => (prev[name] ? { ...prev, [name]: undefined } : prev))

  const handleChange = (event) => {
    const { name, value } = event.target
    setForm((prev) => ({ ...prev, [name]: value }))
    clearError(name)
  }

  const changeDocument = (index, key, value) => {
    setForm((prev) => ({
      ...prev,
      documents: prev.documents.map((row, i) => (i === index ? { ...row, [key]: value } : row)),
    }))
    clearError(`documents.${index}.${key}`)
  }

  const addDocument = () => {
    const rowKey = nextRowKey.current
    nextRowKey.current += 1
    setForm((prev) => ({ ...prev, documents: [...prev.documents, { ...EMPTY_DOCUMENT, rowKey }] }))
  }

  const removeDocument = (index) => {
    setForm((prev) => ({ ...prev, documents: prev.documents.filter((_, i) => i !== index) }))
    // Row indexes shift, so errors of document rows are cleared.
    setFieldErrors((prev) => Object.fromEntries(Object.entries(prev).filter(([key]) => !key.startsWith('documents.'))))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (inFlight.current) return

    const errors = validateApplication(form, animal)
    setFieldErrors(errors)
    setSubmitError(null)
    if (Object.keys(errors).length > 0) {
      errorSummaryRef.current?.focus()
      return
    }

    const { body, documentFields } = buildApplication(animal.id, form)
    inFlight.current = true
    setSubmitting(true)
    try {
      const application = await submitApplication(body)
      setSubmitted(application ?? {})
    } catch (error) {
      const result = submitErrorResult(error, documentFields)
      if (result.fields) setFieldErrors(result.fields)
      else setSubmitError(result)
      // Entered data is kept (09-ui-ux.md §3.4).
      errorSummaryRef.current?.focus()
    } finally {
      inFlight.current = false
      setSubmitting(false)
    }
  }

  const errorCount = Object.values(fieldErrors).filter(Boolean).length
  const describedBy = (name) => (fieldErrors[name] ? `application-${name.replaceAll('.', '-')}-error` : undefined)

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <div>
          <h1 className={styles.title}>Adoption application</h1>
          <p className={styles.subtitle}>Tell the shelter a little about the home you can offer.</p>
        </div>
        <p className={styles.animalLabel}>Animal: {animal.name}</p>
      </div>

      <div className={styles.layout}>
        <form id="application-form" className={styles.card} onSubmit={handleSubmit} noValidate>
          <div ref={errorSummaryRef} tabIndex={-1} className={styles.summaryAnchor}>
            {errorCount > 0 && (
              <p className={styles.formError} role="alert">
                Please correct the {errorCount === 1 ? 'highlighted field' : `${errorCount} highlighted fields`}.
              </p>
            )}
            {submitError?.banner && <ErrorBanner error={submitError.banner} onDismiss={() => setSubmitError(null)} />}
            {submitError?.message && (
              <p className={styles.formError} role="alert">
                {submitError.message}
              </p>
            )}
          </div>

          <h2 className={styles.sectionTitle}>About your home</h2>
          <div className={styles.field}>
            <label htmlFor="application-livingArrangement" className={styles.label}>
              Living arrangement
            </label>
            <select
              id="application-livingArrangement"
              name="livingArrangement"
              className={styles.input}
              value={form.livingArrangement}
              onChange={handleChange}
              aria-invalid={fieldErrors.livingArrangement ? 'true' : undefined}
              aria-describedby={describedBy('livingArrangement')}
            >
              <option value="">House / Apartment</option>
              {LIVING_ARRANGEMENTS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
            <FieldError id={describedBy('livingArrangement')} message={fieldErrors.livingArrangement} />
          </div>

          <div className={styles.field}>
            <label htmlFor="application-note" className={styles.label}>
              Why do you want to adopt {animal.name}? <span className={styles.optional}>(optional)</span>
            </label>
            <textarea
              id="application-note"
              name="note"
              rows={4}
              className={`${styles.input} ${styles.textarea}`}
              placeholder={`Tell us about your experience with pets and why ${animal.name} would be a good fit for your home.`}
              value={form.note}
              onChange={handleChange}
              aria-invalid={fieldErrors.note ? 'true' : undefined}
              aria-describedby={['application-note-count', describedBy('note')].filter(Boolean).join(' ')}
            />
            <p id="application-note-count" className={styles.hint}>
              {form.note.trim().length} / {NOTE_MAX}
            </p>
            <FieldError id={describedBy('note')} message={fieldErrors.note} />
          </div>

          <h2 className={styles.sectionTitle}>Required documents</h2>
          <p className={styles.hint}>
            Add your documents as links (for example a shared PDF). File upload is not available.
          </p>

          {form.livingArrangement === 'APARTMENT' && (
            <div className={styles.field}>
              <label htmlFor="application-permissionUrl" className={styles.label}>
                Apartment permission document link{' '}
                {permissionRequired ? (
                  <span className={styles.required}>(required for a dog)</span>
                ) : (
                  <span className={styles.optional}>(optional)</span>
                )}
              </label>
              <input
                id="application-permissionUrl"
                name="permissionUrl"
                type="url"
                inputMode="url"
                className={styles.input}
                placeholder="https://"
                value={form.permissionUrl}
                onChange={handleChange}
                aria-invalid={fieldErrors.permissionUrl ? 'true' : undefined}
                aria-describedby={describedBy('permissionUrl')}
              />
              <FieldError id={describedBy('permissionUrl')} message={fieldErrors.permissionUrl} />
            </div>
          )}

          <fieldset className={styles.documents}>
            <legend className={styles.label}>
              Other document links <span className={styles.optional}>(optional)</span>
            </legend>
            {form.documents.map((row, index) => {
              const typeName = `documents.${index}.type`
              const urlName = `documents.${index}.url`
              return (
                <div key={row.rowKey} className={styles.documentRow}>
                  <div className={styles.field}>
                    <label htmlFor={`application-doc-${index}-type`} className={styles.smallLabel}>
                      Document type
                    </label>
                    <input
                      id={`application-doc-${index}-type`}
                      className={styles.input}
                      placeholder="For example ID_DOCUMENT"
                      value={row.type}
                      onChange={(event) => changeDocument(index, 'type', event.target.value)}
                      aria-invalid={fieldErrors[typeName] ? 'true' : undefined}
                      aria-describedby={describedBy(typeName)}
                    />
                    <FieldError id={describedBy(typeName)} message={fieldErrors[typeName]} />
                  </div>
                  <div className={styles.field}>
                    <label htmlFor={`application-doc-${index}-url`} className={styles.smallLabel}>
                      Link
                    </label>
                    <input
                      id={`application-doc-${index}-url`}
                      type="url"
                      inputMode="url"
                      className={styles.input}
                      placeholder="https://"
                      value={row.url}
                      onChange={(event) => changeDocument(index, 'url', event.target.value)}
                      aria-invalid={fieldErrors[urlName] ? 'true' : undefined}
                      aria-describedby={describedBy(urlName)}
                    />
                    <FieldError id={describedBy(urlName)} message={fieldErrors[urlName]} />
                  </div>
                  <button
                    type="button"
                    className={styles.linkButton}
                    onClick={() => removeDocument(index)}
                    aria-label={`Remove document ${index + 1}`}
                  >
                    Remove
                  </button>
                </div>
              )
            })}
            <button type="button" className={styles.secondaryButton} onClick={addDocument}>
              Add a document link
            </button>
          </fieldset>
        </form>

        <aside className={styles.card} aria-labelledby="summary-title">
          <h2 id="summary-title" className={styles.summaryTitle}>
            Application summary
          </h2>
          <p className={styles.summaryName}>{animal.name}</p>
          <p className={styles.subtitle}>{animalSubtitle(animal)}</p>
          <div className={styles.infoBox}>
            <strong>Before you submit</strong>
            <span>Make sure all mandatory documents are added. Missing documents can stop the approval.</span>
          </div>
          <p className={styles.subtitle}>Your application will be reviewed by the shelter.</p>
          <button
            type="submit"
            form="application-form"
            className={styles.primaryButton}
            disabled={submitting}
            aria-busy={submitting || undefined}
          >
            Submit application
          </button>
          <span className={styles.visuallyHidden} role="status">
            {submitting ? 'Submitting your application…' : ''}
          </span>
          <Link to={detailPath} className={styles.secondaryButton}>
            Cancel
          </Link>
        </aside>
      </div>
    </div>
  )
}
