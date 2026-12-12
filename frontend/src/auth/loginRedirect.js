import { ROLE_HOME } from './roles.js'
import { canAccess } from './routeAccess.js'

// Where a signed-in user goes from the Login screen (docs/09-ui-ux.md: route by the returned role).
// `from` is the page the user wanted before being sent to /login (RequireAuth state.from):
// a location object {pathname, search, hash} or a path string.
// The user returns to it only if their role may open it; otherwise they go to the home page
// of their role. An unknown role goes back to /login.
export function loginRedirectTarget(role, from) {
  const home = ROLE_HOME[role]
  if (!home) return '/login'

  const pathname = typeof from === 'string' ? from : from?.pathname
  if (typeof pathname !== 'string' || !pathname.startsWith('/')) return home
  if (!canAccess(pathname, role)) return home

  const search = typeof from === 'object' && typeof from.search === 'string' ? from.search : ''
  const hash = typeof from === 'object' && typeof from.hash === 'string' ? from.hash : ''
  return `${pathname}${search}${hash}`
}
