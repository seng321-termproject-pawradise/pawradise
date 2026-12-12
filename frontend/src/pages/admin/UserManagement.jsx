import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { banUser, listUsers, unbanUser } from '../../api/adminUsers'
import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'

// Role filter options: value sent to the API -> label shown in the UI.
const ROLES = {
    '': 'All',
    ADMIN: 'Admin',
    SHELTER_OWNER: 'Shelter Owner',
    ADOPTER: 'Adopter',
}

// Badge colours follow the Pawradise design system (docs/09-ui-ux.md).
const BADGE = {
    Active: { color: '#2F6848', background: '#E8F2EB' },
    Banned: { color: '#B42318', background: '#FEECEB' },
}

const ACTIONS = {
    ban: {
        run: banUser,
        title: 'Ban this user?',
        text: 'The user can no longer log in. Pending adoption applications of an adopter are rejected automatically; approved ones stay unchanged.',
        button: 'Ban',
        className: 'btn btn-danger',
    },
    unban: {
        run: unbanUser,
        title: 'Unban this user?',
        text: 'The user will be able to log in again. Applications rejected by the ban stay rejected.',
        button: 'Unban',
        className: 'btn btn-primary',
    },
}

// Screen 16 – User Management (US-04, FR-06)
export default function UserManagement() {
    const [searchParams, setSearchParams] = useSearchParams()
    const role = searchParams.get('role') in ROLES ? searchParams.get('role') : ''

    // result.key remembers which filter (and reload) the data belongs to, so a new filter shows
    // "Loading" until its own response arrives (same pattern as Screen 17).
    const [reloadKey, setReloadKey] = useState(0)
    const key = `${role}|${reloadKey}`
    const [result, setResult] = useState({ key: null, error: null, users: [] })

    const [confirm, setConfirm] = useState(null) // { kind: 'ban' | 'unban', user } | null
    const [busy, setBusy] = useState(false)
    const [success, setSuccess] = useState(null)
    const [actionError, setActionError] = useState(null)

    useEffect(() => {
        let active = true
        listUsers(role)
            .then((users) => active && setResult({ key, error: null, users }))
            .catch((error) => active && setResult({ key, error, users: [] }))
        return () => {
            active = false
        }
    }, [role, key])

    const loading = result.key !== key
    const state = loading ? { loading, error: null, users: [] } : { loading, ...result }

    function reload() {
        setActionError(null)
        setReloadKey((k) => k + 1)
    }

    function changeRole(value) {
        setSuccess(null)
        setActionError(null)
        setSearchParams(value ? { role: value } : {})
    }

    async function decide() {
        const { kind, user } = confirm
        setBusy(true)
        setActionError(null)
        setSuccess(null)
        try {
            const response = await ACTIONS[kind].run(user.id)
            // ban returns { user, autoRejectedApplicationIds }, unban returns the user itself.
            const updated = kind === 'ban' ? response.user : response
            setResult((r) => ({
                ...r,
                users: r.users.map((u) => (u.id === updated.id ? updated : u)),
            }))
            setSuccess(successMessage(kind, updated, response))
        } catch (error) {
            // 409 (K18): already banned/unbanned by someone else; the banner offers a refresh.
            setActionError(error)
        } finally {
            setBusy(false)
            setConfirm(null)
        }
    }

    if (state.error?.status === 401 || state.error?.status === 403) {
        return <ErrorState error={state.error} />
    }

    const action = confirm && ACTIONS[confirm.kind]

    return (
        <section>
            <div className="page-header-row">
                <h1 className="page-title">Users</h1>
                <label className="field filter">
                    Role
                    <select value={role} onChange={(e) => changeRole(e.target.value)}>
                        {Object.entries(ROLES).map(([value, label]) => (
                            <option key={value} value={value}>
                                {label}
                            </option>
                        ))}
                    </select>
                </label>
            </div>

            {success && <div className="alert alert-success">{success}</div>}
            <ErrorBanner error={actionError} onRetry={reload} onDismiss={() => setActionError(null)} />

            {state.loading && <p className="muted">Loading users…</p>}

            {state.error && <div className="alert alert-error">{state.error.message}</div>}

            {!state.loading && !state.error && state.users.length === 0 && (
                <div className="empty-state">
                    <h2>No users found</h2>
                    <p className="muted">Users with this role will appear here.</p>
                </div>
            )}

            {state.users.length > 0 && (
                <div className="card">
                    <table className="table">
                        <thead>
                            <tr>
                                <th>Full name</th>
                                <th>Email</th>
                                <th>Role</th>
                                <th>Status</th>
                                <th className="right">Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {state.users.map((user) => (
                                <tr key={user.id}>
                                    <td>{user.fullName}</td>
                                    <td className="muted">{user.email}</td>
                                    <td>{ROLES[user.role] ?? user.role}</td>
                                    <td>
                                        <UserStatus banned={user.banned} />
                                    </td>
                                    <td className="right">
                                        <UserAction
                                            user={user}
                                            disabled={busy}
                                            onClick={(kind) => setConfirm({ kind, user })}
                                        />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {action && (
                <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
                    <div className="dialog">
                        <h2 id="confirm-title">{action.title}</h2>
                        <p>
                            <strong>{confirm.user.fullName}</strong> ({confirm.user.email})
                        </p>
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

function UserStatus({ banned }) {
    const label = banned ? 'Banned' : 'Active'
    return (
        <span className="badge" style={BADGE[label]}>
            {label}
        </span>
    )
}

// Admin accounts cannot be banned (K19), so they get no button.
function UserAction({ user, disabled, onClick }) {
    if (user.role === 'ADMIN') return <span className="muted">—</span>
    if (user.banned) {
        return (
            <button type="button" className="btn btn-secondary" disabled={disabled} onClick={() => onClick('unban')}>
                Unban
            </button>
        )
    }
    return (
        <button type="button" className="btn btn-danger" disabled={disabled} onClick={() => onClick('ban')}>
            Ban
        </button>
    )
}

function successMessage(kind, user, response) {
    if (kind === 'unban') return `${user.fullName} was unbanned.`
    const count = response.autoRejectedApplicationIds?.length ?? 0
    if (count === 0) return `${user.fullName} was banned.`
    const noun = count === 1 ? 'application was' : 'applications were'
    return `${user.fullName} was banned. ${count} pending ${noun} rejected automatically.`
}
