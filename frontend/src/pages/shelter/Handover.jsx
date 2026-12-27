import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { cancelReservation, getAnimalSafe, getApprovedApplication, recordHandover } from '../../api/handover'
import AnimalStatusBadge from '../../components/AnimalStatusBadge'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'
import './Handover.css'

// Screen 15 – Handover (US-09, FR-12, BR-04) and Cancel reservation (OI-01, K35)
export default function Handover() {
  const { animalId } = useParams()
  const [state, setState] = useState({ loading: true, error: null, animal: null, application: null })
  // Open dialog: 'handover', 'cancel' or null.
  const [dialog, setDialog] = useState(null)
  const [saving, setSaving] = useState(false)
  const [actionError, setActionError] = useState(null)
  // Finished action: 'handover', 'cancel' or null.
  const [done, setDone] = useState(null)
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

    void load()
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
      setDone('handover')
    } catch (error) {
      // 409: the animal is no longer Reserved, so show the reason and reload.
      setActionError(error)
      setReloadKey((key) => key + 1)
    } finally {
      setSaving(false)
      setDialog(null)
    }
  }

  // OI-01: Reserved -> Available; the approved application becomes Rejected.
  async function confirmCancel() {
    setSaving(true)
    setActionError(null)
    try {
      const animal = await cancelReservation(animalId)
      setState((current) => ({ ...current, animal, application: null }))
      setDone('cancel')
    } catch (error) {
      // 409: the animal is no longer Reserved (for example, already handed over), so reload.
      setActionError(error)
      setReloadKey((key) => key + 1)
    } finally {
      setSaving(false)
      setDialog(null)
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
        <AnimalStatusBadge status={animal?.status} />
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
          {done === 'cancel'
            ? `Reservation cancelled. ${name} is Available again and the application was rejected.`
            : `Handover recorded. ${name} is now Adopted.`}{' '}
          <Link to={`/shelter/animals/${animalId}/history`}>View status history</Link>
        </div>
      ) : (
        <div className="handover-info">ⓘ The animal becomes Adopted only after the physical handover.</div>
      )}

      {canRecord && (
        <div className="handover-actions">
          <button type="button" className="handover-button" onClick={() => setDialog('handover')}>
            Record handover
          </button>
          <button type="button" className="handover-button-secondary" onClick={() => setDialog('cancel')}>
            Cancel reservation
          </button>
        </div>
      )}

      {dialog === 'handover' && (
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
                onClick={() => setDialog(null)}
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

      {dialog === 'cancel' && (
        <div className="handover-overlay" role="presentation">
          <div className="handover-dialog" role="dialog" aria-modal="true" aria-labelledby="cancel-dialog-title">
            <h2 id="cancel-dialog-title">Cancel reservation?</h2>
            <p>
              {name} will be Available again and application #{application.id} of adopter #
              {application.adopterId} will be rejected. Applications rejected earlier stay rejected;
              those adopters can apply again. This cannot be undone.
            </p>
            <div className="handover-dialog-actions">
              <button
                type="button"
                className="handover-button-secondary"
                onClick={() => setDialog(null)}
                disabled={saving}
              >
                Keep reservation
              </button>
              <button type="button" className="handover-button" onClick={confirmCancel} disabled={saving}>
                {saving ? 'Cancelling…' : 'Cancel reservation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
