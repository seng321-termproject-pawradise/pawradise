import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimalSafe, getApprovedApplication, recordHandover } from '../../api/handover'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'
import './Handover.css'

function StatusBadge({ status }) {
  if (!status) return null
  return <span className={`handover-badge handover-badge-${status.toLowerCase()}`}>{status}</span>
}

// Screen 15 – Handover (US-09, FR-12, BR-04)
export default function Handover() {
  const { animalId } = useParams()
  const [state, setState] = useState({ loading: true, error: null, animal: null, application: null })
  const [dialogOpen, setDialogOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [actionError, setActionError] = useState(null)
  const [done, setDone] = useState(false)
  // Increasing reloadKey loads the data again (for example after a 409).
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const [application, animal] = await Promise.all([
          getApprovedApplication(animalId),
          getAnimalSafe(animalId),
        ])
        if (active) setState({ loading: false, error: null, animal, application })
      } catch (error) {
        if (active) setState({ loading: false, error, animal: null, application: null })
      }
    }

    load()
    return () => {
      active = false
    }
  }, [animalId, reloadKey])

  async function confirmHandover() {
    setSaving(true)
    setActionError(null)
    try {
      const animal = await recordHandover(animalId)
      setState((current) => ({ ...current, animal }))
      setDone(true)
    } catch (error) {
      // 409: the animal is no longer Reserved, so show the reason and reload.
      setActionError(error)
      setReloadKey((key) => key + 1)
    } finally {
      setSaving(false)
      setDialogOpen(false)
    }
  }

  if (state.loading) return <p className="handover-muted">Loading…</p>

  if (state.error) {
    return (
      <ErrorState error={state.error} backTo="/shelter/animals" backLabel="Back to Animal Management" />
    )
  }

  const { animal, application } = state
  const name = animal?.name ?? `Animal #${animalId}`
  // Without getAnimal (US-11) the status is unknown; the server still rejects a wrong status (409).
  const canRecord = !done && application && (!animal || animal.status === 'Reserved')

  return (
    <section className="handover-page">
      <Link to="/shelter/animals" className="handover-back">
        ← Animal Management
      </Link>
      <h1 className="handover-title">Handover</h1>

      <ErrorBanner
        error={actionError}
        onRetry={() => setReloadKey((key) => key + 1)}
        onDismiss={() => setActionError(null)}
      />

      <div className="handover-card handover-animal">
        {animal?.imageUrls?.[0] ? (
          <img src={animal.imageUrls[0]} alt="" className="handover-thumb" />
        ) : (
          <div className="handover-thumb handover-thumb-empty" aria-hidden="true">
            🐾
          </div>
        )}
        <div className="handover-animal-text">
          <strong>{name}</strong>
          {animal?.species && <span className="handover-muted">{animal.species}</span>}
        </div>
        <StatusBadge status={animal?.status} />
      </div>

      <div className="handover-card">
        <h2 className="handover-card-title">Approved application</h2>
        {application ? (
          <>
            <p className="handover-strong">Application #{application.id}</p>
            <p className="handover-muted">Adopter ID: {application.adopterId}</p>
          </>
        ) : (
          <p className="handover-muted">
            This animal has no approved application. A handover is possible only after an
            application is approved.
          </p>
        )}
      </div>

      {done ? (
        <div className="handover-success" role="status">
          Handover recorded. {name} is now Adopted.{' '}
          <Link to={`/shelter/animals/${animalId}/history`}>View status history</Link>
        </div>
      ) : (
        <div className="handover-info">ⓘ The animal becomes Adopted only after the physical handover.</div>
      )}

      {canRecord && (
        <button type="button" className="handover-button" onClick={() => setDialogOpen(true)}>
          Record handover
        </button>
      )}

      {dialogOpen && (
        <div className="handover-overlay" role="presentation">
          <div className="handover-dialog" role="dialog" aria-modal="true" aria-labelledby="handover-dialog-title">
            <h2 id="handover-dialog-title">Record handover?</h2>
            <p>
              Confirm that {name} has been handed over to adopter #{application.adopterId}. The
              status will change from Reserved to Adopted. This cannot be undone.
            </p>
            <div className="handover-dialog-actions">
              <button
                type="button"
                className="handover-button-secondary"
                onClick={() => setDialogOpen(false)}
                disabled={saving}
              >
                Cancel
              </button>
              <button type="button" className="handover-button" onClick={confirmHandover} disabled={saving}>
                {saving ? 'Recording…' : 'Record handover'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
