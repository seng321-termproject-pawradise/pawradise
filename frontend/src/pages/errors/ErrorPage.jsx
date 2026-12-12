import { useParams } from 'react-router-dom'

import ErrorBanner from '../../components/errors/ErrorBanner'
import ErrorState from '../../components/errors/ErrorState'

// /error/:code
// 401, 403, 404: full-page error state, so any screen can redirect here.
// 409, 422: these are shown inside a screen as a banner; this route previews the banner.
export default function ErrorPage() {
  const status = Number(useParams().code)

  if (status === 409 || status === 422) {
    return (
      <section className="error-preview">
        <ErrorBanner error={{ status }} />
      </section>
    )
  }
  return <ErrorState error={{ status }} />
}
