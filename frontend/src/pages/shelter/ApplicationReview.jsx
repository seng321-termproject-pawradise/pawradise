import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { approveApplication, rejectApplication } from '../../api/applicationDecisions'
import { getAnimalSafe, getApplication } from '../../api/applications'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'
import StatusBadge from '../applications/StatusBadge'
import { formatDate } from '../applications/format'

const ACTIONS = {
    approve: {
        run: approveApplication,
        title: 'Approve this application?',
        text: 'The animal will be reserved for this adopter. All other Pending applications for this animal will be rejected automatically.',
        button: 'Approve',
        className: 'btn btn-primary',
    },
    reject: {
        run: rejectApplication,
        title: 'Reject this application?',
        text: 'The application will be rejected. The animal stays available for other adopters.',
        button: 'Reject',
        className: 'btn btn-danger',
    },
}

// Screen 13 – Application Review (US-14, FR-10, FR-11, FR-19, FR-20)
export default function ApplicationReview() {
    const { applicationId } = useParams()
    const [state, setState] = useState({ loading: true, error: null, application: null, animal: null })
    const [confirm, setConfirm] = useState(null) // 'approve' | 'reject' | null
    const [busy, setBusy] = useState(false)
    const [success, setSuccess] = useState(null)
    const [actionError, setActionError] = useState(null)

    // Increasing reloadKey loads the application again (after a decision or "Refresh").
    const [reloadKey, setReloadKey] = useState(0)

    useEffect(() => {
        let active = true

        async function load() {
            try {
                const application = await getApplication(applicationId)
                // The application only has animalId; name and photo come from getAnimal (US-11).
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

    function reload() {
        setActionError(null)
        setReloadKey((key) => key + 1)
    }

    async function decide() {
        setBusy(true)
        setActionError(null)
        setSuccess(null)
        try {
            const result = await ACTIONS[confirm].run(applicationId)
            setSuccess(successMessage(confirm, result, state.animal))
            // Reload so the status and the status history show the new state.
            setReloadKey((key) => key + 1)
        } catch (error) {
            // 409: already decided or the animal is no longer Available (BR-02).
            // 422: a required document is missing (BR-06) or the adopter already has three
            // Reserved/Adopted animals (BR-08). The banner shows the server's message.
            setActionError(error)
        } finally {
            setBusy(false)
            setConfirm(null)
        }
    }

    if (state.loading) return <p className="muted">Loading application…</p>
    if (state.error) {
        return (
            <ErrorState
                error={state.error}
                backTo="/shelter/applications"
                backLabel="Back to applications"
            />
        )
    }

    const { application, animal } = state
    const history = [...(application.statusHistory ?? [])].sort(
        (a, b) => new Date(a.changedAt) - new Date(b.changedAt),
    )
    const action = confirm && ACTIONS[confirm]

    return (
        <section>
            <Link to="/shelter/applications" className="back-link">
                ← Back to applications
            </Link>

            <div className="page-header">
                <h1 className="page-title">Application #{application.id}</h1>
                <StatusBadge status={application.status} />
            </div>
            <p className="page-subtitle">Submitted on {formatDate(application.createdAt)}</p>

            {success && <div className="alert alert-success">{success}</div>}
            <ErrorBanner error={actionError} onRetry={reload} onDismiss={() => setActionError(null)} />

            <div className="detail-grid">
                <div className="card">
                    <h2 className="card-title">Animal</h2>
                    <div className="animal-cell">
                        {animal?.imageUrls?.[0] && <img src={animal.imageUrls[0]} alt="" className="thumb-lg" />}
                        <div>
                            <strong>{animal?.name ?? `Animal #${application.animalId}`}</strong>
                            {animal?.species && <div className="muted">{animal.species}</div>}
                            {animal?.status && (
                                <div className="muted">Animal status: {animal.status}</div>
                            )}
                        </div>
                    </div>
                </div>

                <div className="card">
                    <h2 className="card-title">Applicant</h2>
                    <dl className="facts">
                        <dt>Adopter ID</dt>
                        <dd>#{application.adopterId}</dd>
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
                                        View document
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
                                <span className="muted">
                                    {formatDate(change.changedAt)} · by user #{change.changedBy}
                                </span>
                            </li>
                        ))}
                    </ol>
                </div>
            </div>

            {/* Decisions are possible only while the application is Pending (FR-11). */}
            {application.status === 'Pending' && (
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
                                onClick={decide}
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

function successMessage(kind, result, animal) {
    if (kind === 'reject') return 'The application was rejected.'
    const name = result.animal?.name ?? animal?.name ?? 'The animal'
    const count = result.autoRejectedApplicationIds?.length ?? 0
    const others =
        count === 0
            ? ''
            : ` ${count} other pending ${count === 1 ? 'application was' : 'applications were'} rejected automatically.`
    return `The application was approved. ${name} is now reserved.${others}`
}
