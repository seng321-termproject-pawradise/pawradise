import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { getAnimalSafe, listMyApplications } from '../../api/applications'
import StatusBadge from './StatusBadge'
import { errorMessage, formatDate } from './format'

// Screen 6 – My Applications (US-13, FR-17)
export default function MyApplications() {
  const [state, setState] = useState({ loading: true, error: null, rows: [] })

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const applications = await listMyApplications()
        const animals = await Promise.all(applications.map((a) => getAnimalSafe(a.animalId)))
        const rows = applications
          .map((application, i) => ({ application, animal: animals[i] }))
          .sort((a, b) => new Date(b.application.createdAt) - new Date(a.application.createdAt))
        if (active) setState({ loading: false, error: null, rows })
      } catch (error) {
        if (active) setState({ loading: false, error, rows: [] })
      }
    }

    void load()
    return () => {
      active = false
    }
  }, [])

  return (
    <section>
      <h1 className="page-title">My Applications</h1>
      <p className="page-subtitle">Track the status of your adoption applications.</p>

      {state.loading && <p className="muted">Loading applications…</p>}

      {state.error && <div className="alert alert-error">{errorMessage(state.error)}</div>}

      {!state.loading && !state.error && state.rows.length === 0 && (
        <div className="empty-state">
          <h2>No applications yet</h2>
          <p className="muted">When you apply for an animal, your application will appear here.</p>
          <Link to="/animals" className="btn btn-primary">
            Browse animals
          </Link>
        </div>
      )}

      {state.rows.length > 0 && (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Animal</th>
                <th>Submitted</th>
                <th>Status</th>
                <th aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {state.rows.map(({ application, animal }) => (
                <tr key={application.id}>
                  <td>
                    <div className="animal-cell">
                      {animal?.imageUrls?.[0] && (
                        <img src={animal.imageUrls[0]} alt="" className="thumb" />
                      )}
                      <div>
                        <strong>{animal?.name ?? `Animal #${application.animalId}`}</strong>
                        {animal?.species && <div className="muted">{animal.species}</div>}
                      </div>
                    </div>
                  </td>
                  <td>{formatDate(application.createdAt)}</td>
                  <td>
                    <StatusBadge status={application.status} />
                  </td>
                  <td className="right">
                    <Link to={`/my-applications/${application.id}`} className="btn btn-secondary">
                      View details
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
