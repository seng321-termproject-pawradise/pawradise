import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimalSafe, getApplication, withdrawApplication } from '../../api/applications'
import StatusBadge from './StatusBadge'
import { errorMessage, formatDate } from './format'

const STATUS_TEXT = {
  Pending: 'Your application is waiting for the shelter’s decision.',
  Approved: 'Your application was approved. The shelter will contact you for the handover.',
  Rejected: 'Your application was rejected.',
  Withdrawn: 'You withdrew this application.',
}

// Screen 7 – Application Detail (US-13, FR-17, FR-18)
export default function ApplicationDetail() {
  const { applicationId } = useParams()
  const [state, setState] = useState({ loading: true, error: null, application: null, animal: null })
  const [dialogOpen, setDialogOpen] = useState(false)
  const [withdrawing, setWithdrawing] = useState(false)
  const [actionError, setActionError] = useState(null)

  // Increasing reloadKey loads the application again (for example after a withdrawal).
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const application = await getApplication(applicationId)
        const animal = await getAnimalSafe(application.animalId)
        if (active) setState({ loading: false, error: null, application, animal })
      } catch (error) {
        if (active) setState({ loading: false, error, application: null, animal: null })
      }
    }

    void load()
    return () => {
      active = false
    }
  }, [applicationId, reloadKey])

  async function confirmWithdraw() {
    setWithdrawing(true)
    setActionError(null)
    try {
      await withdrawApplication(applicationId)
      setDialogOpen(false)
      setReloadKey((key) => key + 1)
    } catch (error) {
      // 409: the status changed in the meantime (BR-03), so reload the current status.
      setActionError(
        error.status === 409
          ? 'This application can no longer be withdrawn because its status has changed.'
          : errorMessage(error),
      )
      setDialogOpen(false)
      setReloadKey((key) => key + 1)
    } finally {
      setWithdrawing(false)
    }
  }

  if (state.loading) return <p className="muted">Loading application…</p>

  if (state.error) {
    return (
      <section>
        <div className="alert alert-error">{errorMessage(state.error)}</div>
        <Link to="/my-applications" className="btn btn-secondary">
          Back to My Applications
        </Link>
      </section>
    )
  }

  const { application, animal } = state
  const history = [...(application.statusHistory ?? [])].sort(
    (a, b) => new Date(a.changedAt) - new Date(b.changedAt),
  )

  return (
    <section>
      <Link to="/my-applications" className="back-link">
        ← My Applications
      </Link>

      <div className="page-header">
        <h1 className="page-title">Application #{application.id}</h1>
        <StatusBadge status={application.status} />
      </div>
      <p className="page-subtitle">{STATUS_TEXT[application.status]}</p>

      {actionError && <div className="alert alert-error">{actionError}</div>}

      <div className="detail-grid">
        <div className="card">
          <h2 className="card-title">Animal</h2>
          <div className="animal-cell">
            {animal?.imageUrls?.[0] && <img src={animal.imageUrls[0]} alt="" className="thumb-lg" />}
            <div>
              <strong>{animal?.name ?? `Animal #${application.animalId}`}</strong>
              {animal?.species && <div className="muted">{animal.species}</div>}
            </div>
          </div>
        </div>

        <div className="card">
          <h2 className="card-title">Application</h2>
          <dl className="facts">
            <dt>Submitted</dt>
            <dd>{formatDate(application.createdAt)}</dd>
            <dt>Last update</dt>
            <dd>{formatDate(application.updatedAt)}</dd>
            <dt>Lives in an apartment</dt>
            <dd>{application.livesInApartment ? 'Yes' : 'No'}</dd>
            {application.note && (
              <>
                <dt>Note</dt>
                <dd>{application.note}</dd>
              </>
            )}
          </dl>
        </div>

        <div className="card">
          <h2 className="card-title">Documents</h2>
          {application.documents?.length ? (
            <ul className="plain-list">
              {application.documents.map((doc) => (
                <li key={`${doc.type}-${doc.url}`}>
                  <span className="muted">{doc.type}</span>{' '}
                  <a href={doc.url} target="_blank" rel="noreferrer">
                    Open document
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">No documents.</p>
          )}
        </div>

        <div className="card">
          <h2 className="card-title">Status history</h2>
          <ol className="plain-list">
            {history.map((change) => (
              <li key={change.id}>
                <StatusBadge status={change.newStatus} />{' '}
                <span className="muted">{formatDate(change.changedAt)}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>

      {/* Withdraw is shown only for Pending applications (BR-03). */}
      {application.status === 'Pending' && (
        <button type="button" className="btn btn-danger" onClick={() => setDialogOpen(true)}>
          Withdraw application
        </button>
      )}

      {dialogOpen && (
        <div className="overlay" role="presentation">
          <div className="dialog" role="dialog" aria-modal="true" aria-labelledby="withdraw-title">
            <h2 id="withdraw-title">Withdraw application?</h2>
            <p>
              Your application for {animal?.name ?? `animal #${application.animalId}`} will be
              withdrawn. This cannot be undone.
            </p>
            <div className="dialog-actions">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setDialogOpen(false)}
                disabled={withdrawing}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={confirmWithdraw}
                disabled={withdrawing}
              >
                {withdrawing ? 'Withdrawing…' : 'Withdraw'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
