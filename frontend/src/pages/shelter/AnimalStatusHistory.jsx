import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { getAnimalName, getAnimalStatusHistory } from '../../api/statusHistory'
import './AnimalStatusHistory.css'

// Colours follow the Pawradise design system (docs/09-ui-ux.md).
const STATUS_CLASS = {
  Available: 'status-available',
  Reserved: 'status-reserved',
  Adopted: 'status-adopted',
  Archived: 'status-archived',
}

function StatusLabel({ status }) {
  if (!status) return <span className="history-muted">– (created)</span>
  return <span className={`history-badge ${STATUS_CLASS[status] ?? ''}`}>{status}</span>
}

function formatDateTime(value) {
  return new Date(value).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function errorMessage(error) {
  if (error?.status === 401) return 'Your session has expired. Please log in again.'
  if (error?.status === 403) return 'You can only view the history of your own shelter’s animals.'
  if (error?.status === 404) return 'The animal was not found.'
  return error?.message ?? 'Something went wrong. Please try again.'
}

// Screen 14 – Animal Status History (US-15, FR-21)
export default function AnimalStatusHistory() {
  const { animalId } = useParams()
  const [state, setState] = useState({ loading: true, error: null, history: [], name: null })

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const [history, name] = await Promise.all([
          getAnimalStatusHistory(animalId),
          getAnimalName(animalId),
        ])
        if (active) setState({ loading: false, error: null, history, name })
      } catch (error) {
        if (active) setState({ loading: false, error, history: [], name: null })
      }
    }

    load()
    return () => {
      active = false
    }
  }, [animalId])

  const title = state.name ?? `Animal #${animalId}`

  return (
    <section className="history-page">
      <Link to="/shelter/animals" className="history-back">
        ← Animal Management
      </Link>

      <h1 className="history-title">Status history – {title}</h1>
      <p className="history-subtitle">
        Every status change is recorded automatically and cannot be edited or deleted.
      </p>

      {state.loading && <p className="history-muted">Loading status history…</p>}

      {state.error && <div className="history-error">{errorMessage(state.error)}</div>}

      {!state.loading && !state.error && state.history.length === 0 && (
        <p className="history-muted">No status changes have been recorded for this animal yet.</p>
      )}

      {!state.loading && !state.error && state.history.length > 0 && (
        <div className="history-card">
          <table className="history-table">
            <thead>
              <tr>
                <th>Date and time</th>
                <th>Previous status</th>
                <th>New status</th>
                <th>Changed by (user ID)</th>
              </tr>
            </thead>
            <tbody>
              {state.history.map((change) => (
                <tr key={change.id}>
                  <td>{formatDateTime(change.changedAt)}</td>
                  <td>
                    <StatusLabel status={change.previousStatus} />
                  </td>
                  <td>
                    <StatusLabel status={change.newStatus} />
                  </td>
                  <td>#{change.changedBy}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
