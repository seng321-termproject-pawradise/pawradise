import { NavLink, Outlet } from 'react-router-dom'

import { ROLE_LABELS } from '../auth/roles'
import { useAuth } from '../auth/useAuth'
import styles from './AppLayout.module.css'

const MENU = {
    ADOPTER: [
        { to: '/animals', label: 'Animals' },
        { to: '/my-applications', label: 'My Applications' },
    ],
    SHELTER_OWNER: [
        { to: '/shelter/animals', label: 'Animals' },
        { to: '/shelter/applications', label: 'Applications' },
        { to: '/shelter/profile', label: 'Shelter Profile' },
    ],
    ADMIN: [
        { to: '/admin/users', label: 'User Management' },
        { to: '/admin/shelter-requests', label: 'Shelter Requests' },
        { to: '/shelter/animals', label: 'Animals' }, // K25
    ],
}

// The role comes from the auth session. A `role` prop passed by older call sites is ignored.
export default function AppLayout() {
    const { user, logout } = useAuth()
    const role = user?.role

    return (
        <div className="app">
            <header className="topbar">
                <span className="logo">Pawradise</span>
                {user && (
                    <div className={styles.account}>
                        <span className={styles.role}>
                            <span className={styles.avatar} aria-hidden="true">
                                <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                                    <circle cx="8" cy="5.5" r="2.75" stroke="currentColor" strokeWidth="1.5" />
                                    <path
                                        d="M2.75 13.5c.7-2.3 2.8-3.75 5.25-3.75s4.55 1.45 5.25 3.75"
                                        stroke="currentColor"
                                        strokeWidth="1.5"
                                        strokeLinecap="round"
                                    />
                                </svg>
                            </span>
                            <span className={styles.visuallyHidden}>Signed in as </span>
                            {ROLE_LABELS[role] ?? role}
                        </span>
                        <button type="button" className={styles.logout} onClick={() => logout()}>
                            Log out
                        </button>
                    </div>
                )}
            </header>
            <div className="workspace">
                <nav className="sidebar" aria-label="Main navigation">
                    {(MENU[role] ?? []).map((item) => (
                        <NavLink key={item.to} to={item.to} className="nav-item">
                            {item.label}
                        </NavLink>
                    ))}
                </nav>
                <main className="content">
                    <Outlet />
                </main>
            </div>
        </div>
    )
}
