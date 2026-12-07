import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'

import { listShelterRequests } from '../../api/adminShelters'
import ErrorState from '../../components/errors/ErrorState'
import StatusBadge from '../applications/StatusBadge'
import { formatDate } from '../applications/format'

const STATUSES = ['Pending', 'Approved', 'Rejected']

// Screen 17 – Shelter Registration Requests (US-03, FR-03)
export default function ShelterRequests() {
    const [searchParams, setSearchParams] = useSearchParams()
    const status = STATUSES.includes(searchParams.get('status'))
        ? searchParams.get('status')
        : 'Pending'
    // result.status remembers which filter the data belongs to, so a new filter shows "Loading"
    // until its own response arrives.
    const [result, setResult] = useState({ status: null, error: null, shelters: [] })

    useEffect(() => {
        let active = true
        listShelterRequests(status)
            .then((shelters) => active && setResult({ status, error: null, shelters }))
            .catch((error) => active && setResult({ status, error, shelters: [] }))
        return () => {
            active = false
        }
    }, [status])

    const loading = result.status !== status
    const state = loading ? { loading, error: null, shelters: [] } : { loading, ...result }

    if (state.error?.status === 401 || state.error?.status === 403) {
        return <ErrorState error={state.error} />
    }

    return (
        <section>
            <div className="page-header-row">
                <h1 className="page-title">Shelter Registration Requests</h1>
                <label className="field filter">
                    Status
                    <select value={status} onChange={(e) => setSearchParams({ status: e.target.value })}>
                        {STATUSES.map((s) => (
                            <option key={s} value={s}>
                                {s}
                            </option>
                        ))}
                    </select>
                </label>
            </div>

            {state.loading && <p className="muted">Loading requests…</p>}

            {state.error && <div className="alert alert-error">{state.error.message}</div>}

            {!state.loading && !state.error && state.shelters.length === 0 && (
                <div className="empty-state">
                    <h2>No {status.toLowerCase()} requests</h2>
                    <p className="muted">Shelter registration requests with this status will appear here.</p>
                </div>
            )}

            {state.shelters.length > 0 && (
                <div className="card">
                    <table className="table">
                        <thead>
                            <tr>
                                <th>Shelter name</th>
                                <th>Owner user ID</th>
                                <th>Address</th>
                                <th>Request date</th>
                                <th>Status</th>
                                <th className="right">Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {state.shelters.map((shelter) => (
                                <tr key={shelter.id}>
                                    <td>{shelter.name}</td>
                                    <td>#{shelter.ownerUserId}</td>
                                    <td className="muted">{shelter.address}</td>
                                    <td>{formatDate(shelter.createdAt)}</td>
                                    <td>
                                        <StatusBadge status={shelter.status} />
                                    </td>
                                    <td className="right">
                                        <Link
                                            to={`/admin/shelter-requests/${shelter.id}`}
                                            state={{ shelter }}
                                            className="btn btn-secondary"
                                        >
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