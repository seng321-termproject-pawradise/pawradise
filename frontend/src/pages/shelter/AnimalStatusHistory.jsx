import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimalSafe, getAnimalStatusHistory } from '../../api/statusHistory'
import AnimalStatusBadge from '../../components/AnimalStatusBadge'
import ErrorState from '../../components/errors/ErrorState'
import './AnimalStatusHistory.css'

// "2026-11-18 10:20 UTC": the API stores UTC, and the design shows UTC.
function formatUtc(value) {
  return `${new Date(value).toISOString().slice(0, 16).replace('T', ' ')} UTC`
}

// Screen 14 – Animal Status History (US-15, FR-21)
export default function AnimalStatusHistory() {
  const { animalId } = useParams()
  const [state, setState] = useState({ loading: true, error: null, history: [], animal: null })

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const [history, animal] = await Promise.all([
          getAnimalStatusHistory(animalId),
          getAnimalSafe(animalId),
        ])
        if (active) setState({ loading: false, error: null, history, animal })
      } catch (error) {
        if (active) setState({ loading: false, error, history: [], animal: null })
      }
    }

    void load()
    return () => {
      active = false
    }
  }, [animalId])

  // 401, 403 and 404 use the shared full-page error state (docs/09-ui-ux.md, Section 8).
  if (state.error) {
    return (
      <ErrorState error={state.error} backTo="/shelter/animals" backLabel="Back to Animal Management" />
    )
  }

  const { animal, history } = state

  return (
    <section className="history-page">
      <Link to="/shelter/animals" className="history-back">
        ← Animal Management
      </Link>
      <h1 className="history-title">Animal Status History</h1>

      <div className="history-card history-animal">
        {animal?.imageUrls?.[0] ? (
          <img src={animal.imageUrls[0]} alt="" className="history-thumb" />
        ) : (
          <div className="history-thumb history-thumb-empty" aria-hidden="true">
            🐾
          </div>
        )}
        <strong>{animal?.name ?? `Animal #${animalId}`}</strong>
      </div>

      <div className="history-card">
        {state.loading && <p className="history-muted">Loading status history…</p>}

        {!state.loading && history.length === 0 && (
          <p className="history-muted">No status changes have been recorded for this animal yet.</p>
        )}

        {!state.loading && history.length > 0 && (
          <ol className="history-timeline">
            {history.map((change) => (
              <li key={change.id} className="history-entry">
                <div className="history-change">
                  {change.previousStatus ? (
                    <>
                      <AnimalStatusBadge status={change.previousStatus} />
                      <span className="history-arrow" aria-label="changed to">
                        →
                      </span>
                    </>
                  ) : (
                    <span className="history-muted">Created as</span>
                  )}
                  <AnimalStatusBadge status={change.newStatus} />
                </div>
                <div className="history-meta">
                  User ID: {change.changedBy} · {formatUtc(change.changedAt)}
                </div>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  )
}
