import ErrorState from '../../components/errors/ErrorState'

// Shown for every unknown address (route "*").
export default function NotFoundPage() {
  return <ErrorState error={{ status: 404 }} />
}
