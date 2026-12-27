import { useEffect, useState } from 'react'

import {
  createShelterProfile,
  getMyShelterProfile,
  updateMyShelterProfile,
} from '../../api/shelters'
import StatusBadge from '../applications/StatusBadge'

const FIELDS = [
  { name: 'name', label: 'Shelter name', required: true },
  { name: 'address', label: 'Address', required: true },
  { name: 'contactEmail', label: 'Contact email', type: 'email', required: true },
  { name: 'phone', label: 'Phone', type: 'tel', required: true },
  { name: 'operatingHours', label: 'Operating hours', placeholder: 'Mon-Fri 09:00-17:00' },
  { name: 'description', label: 'Description', multiline: true },
]

const EMPTY = Object.fromEntries(FIELDS.map((field) => [field.name, '']))

const STATUS_BANNER = {
  Pending: {
    className: 'alert alert-warning',
    text: 'Your registration request is waiting for admin review. Animal and application management will be available after approval.',
  },
  Approved: {
    className: 'alert alert-success',
    text: 'Your shelter is approved. You can manage animals and adoption applications.',
  },
  Rejected: {
    className: 'alert alert-error',
    text: 'Your registration request was rejected. A new request cannot be submitted.',
  },
}

function toForm(profile) {
  return Object.fromEntries(FIELDS.map((field) => [field.name, profile?.[field.name] ?? '']))
}

function errorText(error) {
  if (error?.status === 400) return 'Please check the fields and try again.'
  if (error?.status === 401) return 'Your session has expired. Please log in again.'
  if (error?.status === 403) return 'Only shelter owners can manage a shelter profile.'
  if (error?.status === 409) return 'A shelter profile already exists for this account.'
  return error?.message ?? 'Something went wrong. Please try again.'
}

function ProfileForm({ initial, submitLabel, saving, onSubmit, onCancel }) {
  const [values, setValues] = useState(initial)

  function change(event) {
    setValues({ ...values, [event.target.name]: event.target.value })
  }

  function submit(event) {
    event.preventDefault()
    onSubmit(values)
  }

  return (
    <form className="card form" onSubmit={submit}>
      {FIELDS.map((field) => (
        <label key={field.name} className={field.multiline ? 'field field-wide' : 'field'}>
          <span>
            {field.label}
            {field.required && <span className="required"> *</span>}
          </span>
          {field.multiline ? (
            <textarea name={field.name} rows={4} value={values[field.name]} onChange={change} />
          ) : (
            <input
              name={field.name}
              type={field.type ?? 'text'}
              required={field.required}
              placeholder={field.placeholder}
              value={values[field.name]}
              onChange={change}
            />
          )}
        </label>
      ))}
      <div className="form-actions">
        {onCancel && (
          <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={saving}>
            Cancel
          </button>
        )}
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Saving…' : submitLabel}
        </button>
      </div>
    </form>
  )
}

// Screen 8 – Shelter Profile (US-02 FR-03, US-06 FR-07)
// States: New (no profile yet), Pending, Approved, Rejected.
export default function ShelterProfile() {
  const [state, setState] = useState({ loading: true, error: null, profile: null })
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState(null)
  const [message, setMessage] = useState(null)

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const profile = await getMyShelterProfile()
        if (active) setState({ loading: false, error: null, profile })
      } catch (error) {
        // 404 means the shelter owner has no profile yet: show the registration form (state New).
        if (active) {
          setState({ loading: false, error: error.status === 404 ? null : error, profile: null })
        }
      }
    }

    void load()
    return () => {
      active = false
    }
  }, [])

  async function create(values) {
    setSaving(true)
    setFormError(null)
    try {
      const payload = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== ''))
      const profile = await createShelterProfile(payload)
      setState({ loading: false, error: null, profile })
      setMessage('Your registration request was submitted for admin review.')
    } catch (error) {
      setFormError(errorText(error))
    } finally {
      setSaving(false)
    }
  }

  async function update(values) {
    setSaving(true)
    setFormError(null)
    try {
      const changes = Object.fromEntries(
        Object.entries(values).filter(([key, value]) => value !== (state.profile[key] ?? '')),
      )
      const profile =
        Object.keys(changes).length > 0 ? await updateMyShelterProfile(changes) : state.profile
      setState({ loading: false, error: null, profile })
      setEditing(false)
      setMessage('Shelter profile updated.')
    } catch (error) {
      setFormError(errorText(error))
    } finally {
      setSaving(false)
    }
  }

  if (state.loading) return <p className="muted">Loading shelter profile…</p>

  if (state.error) return <div className="alert alert-error">{errorText(state.error)}</div>

  // State New: no profile yet.
  if (!state.profile) {
    return (
      <section>
        <h1 className="page-title">Register your shelter</h1>
        <p className="page-subtitle">
          Submit your shelter details. An administrator reviews the request before you can publish
          animals.
        </p>
        {formError && <div className="alert alert-error">{formError}</div>}
        <ProfileForm initial={EMPTY} submitLabel="Submit for review" saving={saving} onSubmit={create} />
      </section>
    )
  }

  const { profile } = state
  const banner = STATUS_BANNER[profile.status]

  return (
    <section>
      <div className="page-header">
        <h1 className="page-title">Shelter Profile</h1>
        <StatusBadge status={profile.status} />
      </div>
      <p className="page-subtitle">Keep your shelter information up to date for adopters.</p>

      {banner && <div className={banner.className}>{banner.text}</div>}
      {message && <div className="alert alert-success">{message}</div>}
      {formError && <div className="alert alert-error">{formError}</div>}

      {editing ? (
        <ProfileForm
          initial={toForm(profile)}
          submitLabel="Save changes"
          saving={saving}
          onSubmit={update}
          onCancel={() => {
            setEditing(false)
            setFormError(null)
          }}
        />
      ) : (
        <div className="card">
          <dl className="facts">
            {FIELDS.map((field) => (
              <div key={field.name} className="fact-row">
                <dt>{field.label}</dt>
                <dd>{profile[field.name] || '–'}</dd>
              </div>
            ))}
          </dl>
          <div className="form-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setEditing(true)
                setMessage(null)
              }}
            >
              Edit profile
            </button>
          </div>
        </div>
      )}
    </section>
  )
}
