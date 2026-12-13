import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'

import {
    approveShelterRequest,
    findShelterRequest,
    rejectShelterRequest,
} from '../../api/adminShelters'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'
import StatusBadge from '../applications/StatusBadge'
import { formatDate } from '../applications/format'

const ACTIONS = {
    approve: {
        run: approveShelterRequest,
        title: 'Approve this shelter?',
        text: 'The shelter owner will be able to publish animal listings.',
        button: 'Approve',
        className: 'btn btn-primary',
        done: 'The shelter registration was approved.',
    },
    reject: {
        run: rejectShelterRequest,
        title: 'Reject this shelter?',
        text: 'A rejected shelter cannot apply again (K3). This cannot be undone.',
        button: 'Reject',
        className: 'btn btn-danger',
        done: 'The shelter registration was rejected.',
    },
}

// Screen 18 – Shelter Registration Review (US-03, FR-04)
export default function ShelterRequestReview() {
    const { shelterId } = useParams()
    const location = useLocation()
    const [shelter, setShelter] = useState(location.state?.shelter ?? null)
    const [loading, setLoading] = useState(!location.state?.shelter)
    const [pageError, setPageError] = useState(null)
    const [actionError, setActionError] = useState(null)
    const [confirm, setConfirm] = useState(null) // 'approve' | 'reject' | null
    const [busy, setBusy] = useState(false)
    const [success, setSuccess] = useState(null)

    // reloadKey: increased by "Refresh" after a 409 to fetch the latest data again.
    const [reloadKey, setReloadKey] = useState(0)

    useEffect(() => {
        // The shelter from the list (location.state) is shown at once, but the latest data is
        // always fetched too: the browser keeps location.state after a refresh (F5), so it can
        // be out of date, for example after the request was approved.
        let active = true
        findShelterRequest(shelterId)
            .then((found) => {
                if (!active) return
                if (found) setShelter(found)
                else setPageError({ status: 404 })
                setLoading(false)
            })
            .catch((error) => {
                if (!active) return
                setPageError(error)
                setLoading(false)
            })
        return () => {
            active = false
        }
    }, [shelterId, reloadKey])

    function reload() {
        setLoading(true)
        setPageError(null)
        setActionError(null)
        setReloadKey((key) => key + 1)
    }

    async function decide(kind) {
        setBusy(true)
        setActionError(null)
        try {
            const updated = await ACTIONS[kind].run(shelter.id)
            setShelter(updated)
            setSuccess(ACTIONS[kind].done)
        } catch (error) {
            // 409: another admin decided first; the banner offers to reload the latest data.
            setActionError(error)
        } finally {
            setBusy(false)
            setConfirm(null)
        }
    }

    if (loading) return <p className="muted">Loading request…</p>
    if (pageError) {
        return (
            <ErrorState error={pageError} backTo="/admin/shelter-requests" backLabel="Back to requests" />
        )
    }

    const action = confirm && ACTIONS[confirm]

    return (
        <section>
            <Link to="/admin/shelter-requests" className="back-link">
                ← Back to requests
            </Link>

            <div className="page-header">
                <h1 className="page-title">{shelter.name}</h1>
                <StatusBadge status={shelter.status} />
            </div>
            <p className="page-subtitle">Requested on {formatDate(shelter.createdAt)}</p>

            {success && <div className="alert alert-success">{success}</div>}
            <ErrorBanner error={actionError} onRetry={reload} onDismiss={() => setActionError(null)} />

            <div className="card">
                <div className="detail-grid">
                    <Fact label="Address" value={shelter.address} />
                    <Fact label="Contact email" value={shelter.contactEmail} />
                    <Fact label="Phone" value={shelter.phone} />
                    <Fact label="Operating hours" value={shelter.operatingHours} />
                    <Fact label="Owner user ID" value={`#${shelter.ownerUserId}`} />
                </div>
                <Fact label="Description" value={shelter.description} />

                {shelter.status === 'Pending' && (
                    <div className="form-actions start">
                        <button
                            type="button"
                            className="btn btn-primary"
                            disabled={busy}
                            onClick={() => setConfirm('approve')}
                        >
                            Approve
                        </button>
                        <button
                            type="button"
                            className="btn btn-danger"
                            disabled={busy}
                            onClick={() => setConfirm('reject')}
                        >
                            Reject
                        </button>
                    </div>
                )}
            </div>

            {action && (
                <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
                    <div className="dialog">
                        <h2 id="confirm-title">{action.title}</h2>
                        <p className="muted">{action.text}</p>
                        <div className="dialog-actions">
                            <button
                                type="button"
                                className="btn btn-secondary"
                                disabled={busy}
                                onClick={() => setConfirm(null)}
                            >
                                Cancel
                            </button>
                            <button
                                type="button"
                                className={action.className}
                                disabled={busy}
                                onClick={() => decide(confirm)}
                            >
                                {busy ? 'Saving…' : action.button}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </section>
    )
}

function Fact({ label, value }) {
    return (
        <div>
            <div className="muted fact-label">{label}</div>
            <div>{value || '–'}</div>
        </div>
    )
}