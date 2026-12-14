import { Link } from 'react-router-dom'
import './errors.css'

import { errorInfo } from './errorInfo'

// Full-page error state for 401, 403 and 404.
// backTo / backLabel: the safe route back to the relevant list (09-ui-ux.md, Section 8).
export default function ErrorState({ error, backTo = '/animals', backLabel = 'Go to animals' }) {
  const info = errorInfo(error)
  const isSessionError = info.status === 401

  return (
    <div className="error-state" role="alert">
      {info.status && <div className="error-code">{info.status}</div>}
      <h1 className="error-title">{info.title}</h1>
      <p className="error-message">{info.message}</p>
      {isSessionError ? (
        <Link to="/login" className="error-action">
          Log in
        </Link>
      ) : (
        <Link to={backTo} className="error-action">
          {backLabel}
        </Link>
      )}
    </div>
  )
}
