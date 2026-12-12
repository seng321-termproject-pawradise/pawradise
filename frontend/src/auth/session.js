// Frontend session state (token, user, expiry) shared by the API client and AuthProvider.
//
// The backend has no /auth/me endpoint and no refresh token, so a session is restored only
// from localStorage and ends when the token lifetime (LoginResponse.expiresIn, seconds) is
// over, when the server returns 401 for the current token, or on logout.
//
// Every localStorage call is wrapped: a storage error never breaks the app, and the
// in-memory state is always updated first.
//
// Known limit: if a new session cannot be written to storage, it lives in this tab's memory
// only (persisted = false). Such a session ignores storage events from other tabs, so tabs may
// show different users until it ends here (logout, expiry or a 401 for its own token).
import { isValidRole } from './roles.js'

export const STORAGE_KEYS = Object.freeze({
  token: 'pawradise_token',
  user: 'pawradise_user',
  expiresAt: 'pawradise_expires_at',
  sessionId: 'pawradise_session_id',
  // Carries the end reason to other tabs: {"reason", "sid", "at"}.
  sessionEnd: 'pawradise_session_end',
})

export const SESSION_STATUS = Object.freeze({
  ANONYMOUS: 'anonymous',
  ACTIVE: 'active',
  EXPIRED: 'expired',
  LOGGED_OUT: 'loggedOut',
})

const SESSION_KEYS = [
  STORAGE_KEYS.token,
  STORAGE_KEYS.user,
  STORAGE_KEYS.expiresAt,
  STORAGE_KEYS.sessionId,
]
const WATCHED_KEYS = [...SESSION_KEYS, STORAGE_KEYS.sessionEnd]
const END_REASONS = [SESSION_STATUS.EXPIRED, SESSION_STATUS.LOGGED_OUT]
// Cross-tab signal only (never a session status): another tab is replacing the stored
// session with a new login. Tabs on the old session keep their page and wait for it.
const REPLACED = 'replaced'
const RECORD_REASONS = [...END_REASONS, REPLACED]
const REPLACEMENT_WAIT_MS = 5000
const MAX_TIMEOUT_MS = 2147483647 // setTimeout limit

let state = emptyState(SESSION_STATUS.ANONYMOUS)
let snapshot = toSnapshot(state)
let timerId = null
let replacementWait = null // { sid, timerId } while waiting for another tab's new session
let initialized = false
const listeners = new Set()

function emptyState(status) {
  return { status, token: null, user: null, expiresAt: null, sessionId: null }
}

function toSnapshot({ status, user, sessionId }) {
  return Object.freeze({ status, user, sessionId })
}

// --- localStorage helpers (never throw) -------------------------------------------------

function getStorage() {
  try {
    return typeof window === 'undefined' ? null : window.localStorage
  } catch {
    return null
  }
}

function readKey(key) {
  try {
    return getStorage()?.getItem(key) ?? null
  } catch {
    return null
  }
}

function writeKey(key, value) {
  try {
    const storage = getStorage()
    if (!storage) return false
    storage.setItem(key, value)
    return true
  } catch {
    return false
  }
}

function removeKey(key) {
  try {
    getStorage()?.removeItem(key)
  } catch {
    // Ignored: the in-memory state is already updated.
  }
}

function clearSessionKeys() {
  SESSION_KEYS.forEach(removeKey)
}

// --- parsing ----------------------------------------------------------------------------

function parseUser(raw) {
  if (raw === null) return null
  try {
    const user = JSON.parse(raw)
    return user && typeof user === 'object' && isValidRole(user.role) ? user : null
  } catch {
    return null
  }
}

// Missing key -> no client-side timer. Present but not a positive integer -> invalid session.
function parseExpiresAt(raw) {
  if (raw === null) return { present: false, valid: true, value: null }
  const value = Number(raw)
  const valid = raw.trim() !== '' && Number.isInteger(value) && value > 0
  return { present: true, valid, value: valid ? value : null }
}

function parseEndRecord(raw) {
  if (raw === null) return null
  try {
    const record = JSON.parse(raw)
    if (record && RECORD_REASONS.includes(record.reason) && typeof record.sid === 'string' && record.sid) {
      return { reason: record.reason, sid: record.sid }
    }
    return null
  } catch {
    return null
  }
}

function readStoredSession() {
  const token = readKey(STORAGE_KEYS.token)
  if (!token) return { kind: 'none' }

  const user = parseUser(readKey(STORAGE_KEYS.user))
  const sessionId = readKey(STORAGE_KEYS.sessionId)
  const expires = parseExpiresAt(readKey(STORAGE_KEYS.expiresAt))
  if (!user || !sessionId || !expires.valid) return { kind: 'invalid' }

  const end = parseEndRecord(readKey(STORAGE_KEYS.sessionEnd))
  // A "replaced" record does not end the session: it is still valid until its token is removed.
  if (end && end.sid === sessionId && end.reason !== REPLACED) return { kind: 'ended' }
  if (expires.present && expires.value <= Date.now()) return { kind: 'expired' }

  return { kind: 'valid', session: { token, user, expiresAt: expires.value, sessionId, persisted: true } }
}

function newSessionId() {
  const cryptoApi = globalThis.crypto
  // randomUUID exists only in secure contexts (HTTPS or localhost).
  if (typeof cryptoApi?.randomUUID === 'function') return cryptoApi.randomUUID()
  if (typeof cryptoApi?.getRandomValues === 'function') {
    const bytes = cryptoApi.getRandomValues(new Uint8Array(16))
    return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`
}

// --- state changes ----------------------------------------------------------------------

function publish(next) {
  state = next
  snapshot = toSnapshot(state)
  listeners.forEach((listener) => listener())
}

function clearTimer() {
  if (timerId !== null) {
    clearTimeout(timerId)
    timerId = null
  }
}

function scheduleExpiryTimer() {
  clearTimer()
  if (state.status !== SESSION_STATUS.ACTIVE || state.expiresAt === null) return
  const delay = Math.min(Math.max(state.expiresAt - Date.now(), 0), MAX_TIMEOUT_MS)
  timerId = setTimeout(() => {
    timerId = null
    if (!expireIfDue()) scheduleExpiryTimer()
  }, delay)
}

function clearReplacementWait() {
  if (replacementWait !== null) {
    clearTimeout(replacementWait.timerId)
    replacementWait = null
  }
}

// This tab's session (sid) is being replaced by another tab: keep the page and wait for the
// new session. If it does not arrive within REPLACEMENT_WAIT_MS, end only that same session.
function startReplacementWait(sid) {
  if (replacementWait !== null && replacementWait.sid === sid) return
  clearReplacementWait()
  replacementWait = { sid, timerId: setTimeout(() => onReplacementTimeout(sid), REPLACEMENT_WAIT_MS) }
}

function onReplacementTimeout(sid) {
  if (replacementWait === null || replacementWait.sid !== sid) return
  replacementWait = null
  // A newer session (or an already ended one) is never touched by an old timer.
  if (state.status !== SESSION_STATUS.ACTIVE || state.sessionId !== sid) return
  const stored = readStoredSession()
  if (stored.kind === 'valid') {
    if (stored.session.sessionId !== sid) activate(stored.session)
    return
  }
  endSessionInternal(SESSION_STATUS.LOGGED_OUT, false)
}

function activate(session) {
  clearTimer()
  clearReplacementWait()
  publish({ status: SESSION_STATUS.ACTIVE, ...session })
  scheduleExpiryTimer()
}

// Ends the active session once. The first reason wins: a later call (timer, 401, another
// tab) cannot turn "loggedOut" into "expired" or the other way round.
// broadcast=false is used when reacting to another tab. With broadcast=true, storage is
// changed only while it still holds this same session, so ending an old session (timer, 401)
// can never remove a newer session that another tab has already written.
function endSessionInternal(reason, broadcast) {
  if (state.status !== SESSION_STATUS.ACTIVE || !END_REASONS.includes(reason)) return null
  const { token, sessionId } = state
  clearTimer()
  clearReplacementWait()
  publish(emptyState(reason))
  if (broadcast && readKey(STORAGE_KEYS.sessionId) === sessionId) {
    writeKey(STORAGE_KEYS.sessionEnd, JSON.stringify({ reason, sid: sessionId, at: Date.now() }))
    clearSessionKeys()
  }
  return token
}

function writeEndRecord(reason, sid) {
  return writeKey(STORAGE_KEYS.sessionEnd, JSON.stringify({ reason, sid, at: Date.now() }))
}

function persist({ token, user, expiresAt, sessionId }) {
  // The session currently in storage (it can differ from this tab's memory).
  const oldSid = readKey(STORAGE_KEYS.token) !== null ? readKey(STORAGE_KEYS.sessionId) : null

  if (oldSid) {
    // Tell tabs on the old session to keep their page and wait for the new one. If this
    // write fails, the switch still continues and those tabs fall back to loggedOut.
    writeEndRecord(REPLACED, oldSid)
  } else {
    removeKey(STORAGE_KEYS.sessionEnd)
  }

  // Remove the previous token first. While the new keys are written, other tabs see no
  // session at all, so they can never read the old token together with the new user or
  // session id, and the new session becomes visible only when its token is written last.
  removeKey(STORAGE_KEYS.token)
  if (readKey(STORAGE_KEYS.token) !== null) {
    // The old token could not be removed: cancel the switch. Removing the marker leaves the
    // old session intact for the other tabs; this tab keeps the new session in memory only.
    if (oldSid) removeKey(STORAGE_KEYS.sessionEnd)
    return false
  }

  let ok = writeKey(STORAGE_KEYS.user, JSON.stringify(user))
  if (ok) {
    if (expiresAt === null) {
      // No lifetime for the new session: an old expires_at must not be carried over to it.
      removeKey(STORAGE_KEYS.expiresAt)
      ok = readKey(STORAGE_KEYS.expiresAt) === null
    } else {
      ok = writeKey(STORAGE_KEYS.expiresAt, String(expiresAt))
    }
  }
  if (ok) ok = writeKey(STORAGE_KEYS.sessionId, sessionId)
  // The token is written last: other tabs read the session only after it is complete.
  if (ok) ok = writeKey(STORAGE_KEYS.token, token)

  if (!ok) {
    // Partial write: keep the session in memory only (this tab) and remove the rest.
    clearSessionKeys()
    // Give waiting tabs a final answer: loggedOut, or (if even that cannot be written) no
    // record at all, which they also treat as loggedOut. The marker never stays behind.
    if (oldSid && !writeEndRecord(SESSION_STATUS.LOGGED_OUT, oldSid)) removeKey(STORAGE_KEYS.sessionEnd)
    return false
  }

  // Switch complete: the marker is no longer needed.
  if (oldSid) removeKey(STORAGE_KEYS.sessionEnd)
  return true
}

// --- restore and cross-tab sync ---------------------------------------------------------

function restore() {
  const stored = readStoredSession()
  if (stored.kind === 'valid') {
    activate(stored.session)
    return
  }
  // No token: nothing is cleared. Leftover keys without a token never form a session, and
  // another tab may be writing a new session right now (its token comes last).
  if (stored.kind !== 'none') clearSessionKeys()
  publish(emptyState(stored.kind === 'expired' ? SESSION_STATUS.EXPIRED : SESSION_STATUS.ANONYMOUS))
}

// Decisions are based on the current storage content, not on the event payload, so late
// or reordered events from an older session cannot end a newer one.
function syncFromStorage() {
  // A memory-only session (not written to storage) is not ended or replaced by other tabs.
  if (state.status === SESSION_STATUS.ACTIVE && state.persisted === false) return

  const stored = readStoredSession()

  if (state.status === SESSION_STATUS.ACTIVE) {
    const end = parseEndRecord(readKey(STORAGE_KEYS.sessionEnd))
    if (end && end.sid === state.sessionId) {
      if (end.reason !== REPLACED) {
        endSessionInternal(end.reason, false)
        return
      }
      // Another tab is replacing this session with a new login.
      if (stored.kind === 'valid' && stored.session.sessionId !== state.sessionId) {
        activate(stored.session)
      } else if (stored.kind === 'valid') {
        clearReplacementWait() // old token not removed yet, or the switch was cancelled
      } else {
        startReplacementWait(state.sessionId) // stay active on this page until it arrives
      }
      return
    }
    if (stored.kind === 'valid') {
      // The token is compared too: another tab writes the keys one by one during login.
      const { sessionId, token } = stored.session
      if (sessionId !== state.sessionId || token !== state.token) activate(stored.session)
      else clearReplacementWait() // e.g. the switch was cancelled and the marker removed
      return
    }
    if (expireIfDue()) return
    // Session removed without a matching end record: unknown reason, so no "expired" message.
    endSessionInternal(SESSION_STATUS.LOGGED_OUT, false)
    return
  }

  if (stored.kind === 'valid') activate(stored.session)
}

function onStorage(event) {
  const storage = getStorage()
  if (storage && event.storageArea && event.storageArea !== storage) return
  if (event.key !== null && !WATCHED_KEYS.includes(event.key)) return
  syncFromStorage()
}

function onVisibilityChange() {
  if (document.visibilityState === 'visible') expireIfDue()
}

function ensureInit() {
  if (initialized) return
  initialized = true
  restore()
  if (typeof window !== 'undefined') {
    window.addEventListener('storage', onStorage)
    window.addEventListener('focus', expireIfDue)
    document.addEventListener('visibilitychange', onVisibilityChange)
  }
}

// --- public API -------------------------------------------------------------------------

export function subscribe(listener) {
  ensureInit()
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function getSnapshot() {
  ensureInit()
  return snapshot
}

// Token of the active session, or null.
export function getCurrentToken() {
  ensureInit()
  return state.status === SESSION_STATUS.ACTIVE ? state.token : null
}

// Ends the session if its lifetime is over. Returns true only when it ended it now.
export function expireIfDue() {
  ensureInit()
  if (state.status === SESSION_STATUS.ACTIVE && state.expiresAt !== null && Date.now() >= state.expiresAt) {
    endSessionInternal(SESSION_STATUS.EXPIRED, true)
    return true
  }
  return false
}

// Starts a session from a LoginResponse {accessToken, tokenType, expiresIn, user}.
export function startSession(response) {
  ensureInit()
  const token = response?.accessToken
  const user = response?.user
  if (typeof token !== 'string' || !token || !user || !isValidRole(user.role)) {
    throw new Error('The login response is missing the token or the user role.')
  }
  const { expiresIn } = response
  const expiresAt = Number.isInteger(expiresIn) && expiresIn > 0 ? Date.now() + expiresIn * 1000 : null
  const session = { token, user, expiresAt, sessionId: newSessionId(), persisted: true }
  activate(session)
  // Not written (cancelled or partial write): keep it in memory only, isolated from other tabs.
  if (!persist(session)) state = { ...state, persisted: false }
}

// Ends the active session with the given reason. Returns the ended token (for the logout
// request), or null if there was no active session.
export function endSession(reason) {
  ensureInit()
  return endSessionInternal(reason, true)
}

// A 401 ends the session only when it was caused by the current token. 401s from requests
// sent with an older token (or with no token, e.g. a wrong password on login) are ignored,
// so several concurrent 401s end the session and redirect only once.
export function handleUnauthorized(tokenUsed) {
  ensureInit()
  if (state.status === SESSION_STATUS.ACTIVE && tokenUsed && tokenUsed === state.token) {
    endSessionInternal(SESSION_STATUS.EXPIRED, true)
  }
}
