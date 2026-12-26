import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import { getAnimalSafe, listShelterApplications } from '../../api/applications'
import StatusBadge from '../applications/StatusBadge'
import { formatDate } from '../applications/format'
import {
  APPLICATION_STATUSES,
  EMPTY_FILTERS,
  animalOptions,
  buildApplicationQuery,
  hasFilters,
  listErrorMessage,
  reviewPath,
  sortNewestFirst,
} from '../applicationManagement'
import './ApplicationManagement.css'

// Screen 12 – Application Management (US-14, FR-10): the Shelter Owner lists the applications
// for their own shelter's animals, filters them by status and animal, and opens Screen 13.
export default function ApplicationManagement() {
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [reloadKey, setReloadKey] = useState(0)
  const [state, setState] = useState({ loading: true, error: null, applications: [] })
  // animalId -> name, kept across filter changes so names are fetched once.
  const [names, setNames] = useState({})
  // Animals with applications, from the first unfiltered load: the options of the animal filter.
  const [options, setOptions] = useState([])
  const namesRef = useRef({})

  useEffect(() => {
    let active = true
    const query = buildApplicationQuery(filters)

    async function load() {
      try {
        const applications = await listShelterApplications(query)
        const missing = [...new Set(applications.map((a) => a.animalId))].filter((id) => !(id in namesRef.current))
        const animals = await Promise.all(missing.map((id) => getAnimalSafe(id)))
        missing.forEach((id, i) => {
          namesRef.current[id] = animals[i]?.name ?? `Animal #${id}`
        })
        if (!active) return
        const known = { ...namesRef.current }
        setNames(known)
        if (Object.keys(query).length === 0) setOptions(animalOptions(applications, known))
        setState({ loading: false, error: null, applications: sortNewestFirst(applications) })
      } catch (error) {
        if (active) setState({ loading: false, error, applications: [] })
      }
    }

    void load()
    return () => {
      active = false
    }
  }, [filters, reloadKey])

  function changeFilter(event) {
    const { name, value } = event.target
    setState((current) => ({ ...current, loading: true }))
    setFilters((current) => ({ ...current, [name]: value }))
  }

  function clearFilters() {
    setState((current) => ({ ...current, loading: true }))
    setFilters(EMPTY_FILTERS)
  }

  function retry() {
    setState((current) => ({ ...current, loading: true, error: null }))
    setReloadKey((key) => key + 1)
  }

  const filtered = hasFilters(filters)
  const { loading, error, applications } = state

  return (
    <section>
      <h1 className="page-title">Application Management</h1>
      <p className="page-subtitle">Review the adoption applications for your shelter&apos;s animals.</p>

      <div className="am-filters">
        <label className="am-field">
          <span>Status</span>
          <select name="status" value={filters.status} onChange={changeFilter}>
            <option value="">All statuses</option>
            {APPLICATION_STATUSES.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </label>
        <label className="am-field">
          <span>Animal</span>
          <select name="animalId" value={filters.animalId} onChange={changeFilter}>
            <option value="">All animals</option>
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        {filtered && (
          <button type="button" className="btn btn-secondary am-clear" onClick={clearFilters}>
            Clear filters
          </button>
        )}
      </div>

      {loading && <p className="muted">Loading applications…</p>}

      {!loading && error && (
        <div className="alert alert-error" role="alert">
          <p>{listErrorMessage(error)}</p>
          {error.status === 403 ? (
            <Link to="/shelter/profile" className="btn btn-secondary">
              Go to Shelter Profile
            </Link>
          ) : (
            <button type="button" className="btn btn-secondary" onClick={retry}>
              Try again
            </button>
          )}
        </div>
      )}

      {!loading && !error && applications.length === 0 && (
        <div className="empty-state">
          {filtered ? (
            <>
              <h2>No applications match these filters</h2>
              <p className="muted">Try another status or animal.</p>
              <button type="button" className="btn btn-secondary" onClick={clearFilters}>
                Clear filters
              </button>
            </>
          ) : (
            <>
              <h2>No applications yet</h2>
              <p className="muted">When adopters apply for your animals, their applications will appear here.</p>
            </>
          )}
        </div>
      )}

      {!loading && !error && applications.length > 0 && (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Application</th>
                <th>Animal</th>
                <th>Adopter ID</th>
                <th>Date</th>
                <th>Status</th>
                <th aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {applications.map((application) => (
                <tr key={application.id}>
                  <td>#{application.id}</td>
                  <td>{names[application.animalId] ?? `Animal #${application.animalId}`}</td>
                  <td>{application.adopterId}</td>
                  <td>{formatDate(application.createdAt)}</td>
                  <td>
                    <StatusBadge status={application.status} />
                  </td>
                  <td className="right">
                    <Link to={reviewPath(application.id)} className="btn btn-secondary">
                      Review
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
