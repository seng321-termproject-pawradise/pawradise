import { NavLink, Outlet } from 'react-router-dom'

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
    ],
}

export default function AppLayout({ role }) {
    return (
        <div className="app">
            <header className="topbar">
                <span className="logo">Pawradise</span>
            </header>
            <div className="workspace">
                <nav className="sidebar">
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