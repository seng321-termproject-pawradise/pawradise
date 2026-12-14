import { errorInfo } from './errorInfo'
import './errors.css'

// Inline error banner for 409 and 422 (and other errors shown inside a screen).
// onRetry: optional, for example to reload the record after a 409.
export default function ErrorBanner({ error, onRetry, onDismiss }) {
  if (!error) return null
  const info = errorInfo(error)

  return (
    <div className={`error-banner error-banner-${info.status ?? 'other'}`} role="alert">
      <div>
        <strong>{info.title}</strong>
        <p>{info.message}</p>
      </div>
      <div className="error-banner-actions">
        {onRetry && (
          <button type="button" onClick={onRetry}>
            Refresh
          </button>
        )}
        {onDismiss && (
          <button type="button" onClick={onDismiss} aria-label="Dismiss">
            ×
          </button>
        )}
      </div>
    </div>
  )
}
