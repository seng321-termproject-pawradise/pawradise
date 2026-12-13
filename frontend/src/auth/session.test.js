// Tests for session.js: login start, 401 handling, expiry, restore on reload and cross-tab sync.
// Run from the frontend folder: node --test src/auth/session.test.js
//
// The real session.js is used. Only the browser environment is replaced:
// - an in-memory localStorage shared by all "tabs",
// - "storage" events delivered to the other tabs (as browsers do), when deliverEvents() is called,
// - the clock and setTimeout (node:test mock timers).
// Each tab is a separate instance of session.js (imported with its own query string),
// so it has its own in-memory state, like a separate browser tab or a page reload.
import assert from 'node:assert/strict'
import { beforeEach, describe, test } from 'node:test'

const KEYS = {
  token: 'pawradise_token',
  user: 'pawradise_user',
  expiresAt: 'pawradise_expires_at',
  sessionId: 'pawradise_session_id',
  sessionEnd: 'pawradise_session_end',
}
const NOW = Date.UTC(2026, 11, 11, 12, 0, 0)
const MINUTES_30 = 30 * 60

let instanceCount = 0

function createBrowser() {
  const data = new Map()
  const tabs = []
  const pendingEvents = []
  let currentTab = null

  function queueEvent(key, oldValue, newValue) {
    for (const tab of tabs) {
      if (tab === currentTab || tab.closed) continue
      for (const listener of tab.storageListeners) {
        pendingEvents.push(() => tab.run(() => listener({ key, oldValue, newValue, storageArea: localStorage })))
      }
    }
  }

  const localStorage = {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem(key, value) {
      const oldValue = localStorage.getItem(key)
      data.set(key, String(value))
      queueEvent(key, oldValue, String(value))
    },
    removeItem(key) {
      if (!data.has(key)) return
      const oldValue = data.get(key)
      data.delete(key)
      queueEvent(key, oldValue, null)
    },
  }

  globalThis.window = {
    get localStorage() {
      return localStorage
    },
    addEventListener(type, listener) {
      if (type === 'storage') currentTab.storageListeners.push(listener)
    },
  }
  globalThis.document = { visibilityState: 'visible', addEventListener() {} }

  async function openTab() {
    const tab = {
      storageListeners: [],
      closed: false,
      session: null,
      run(fn) {
        const previous = currentTab
        currentTab = tab
        try {
          return fn(tab.session)
        } finally {
          currentTab = previous
        }
      },
      snapshot: () => tab.run((s) => s.getSnapshot()),
      token: () => tab.run((s) => s.getCurrentToken()),
    }
    tabs.push(tab)
    instanceCount += 1
    tab.session = await import(`./session.js?instance=${instanceCount}`)
    tab.snapshot() // first use initializes the tab: restore() and storage listener
    return tab
  }

  return {
    data,
    localStorage,
    openTab,
    // A reload: the old page is gone, a new instance starts from localStorage.
    async reload(tab) {
      tab.closed = true
      return openTab()
    },
    deliverEvents() {
      while (pendingEvents.length) pendingEvents.shift()()
    },
  }
}

function loginResponse(role, token, expiresIn = MINUTES_30) {
  return {
    accessToken: token,
    tokenType: 'Bearer',
    expiresIn,
    user: { id: 7, fullName: 'Test User', email: 'user@example.com', role, banned: false },
  }
}

let browser

beforeEach((t) => {
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'], now: NOW })
  browser = createBrowser()
})

describe('login starts the session', () => {
  test('a valid login response makes the session active and stores it', async () => {
    const tab = await browser.openTab()
    assert.equal(tab.snapshot().status, 'anonymous')

    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))

    const snapshot = tab.snapshot()
    assert.equal(snapshot.status, 'active')
    assert.equal(snapshot.user.role, 'ADOPTER')
    assert.equal(typeof snapshot.sessionId, 'string')
    assert.equal(tab.token(), 'token-1')
    assert.equal(browser.data.get(KEYS.token), 'token-1')
    assert.equal(JSON.parse(browser.data.get(KEYS.user)).role, 'ADOPTER')
    assert.equal(browser.data.get(KEYS.sessionId), snapshot.sessionId)
    // expiresIn is in seconds.
    assert.equal(Number(browser.data.get(KEYS.expiresAt)), NOW + MINUTES_30 * 1000)
  })

  test('subscribers (AuthProvider) are notified when the session starts', async () => {
    const tab = await browser.openTab()
    let calls = 0
    tab.run((s) => s.subscribe(() => (calls += 1)))
    tab.run((s) => s.startSession(loginResponse('SHELTER_OWNER', 'token-1')))
    assert.ok(calls >= 1)
    assert.equal(tab.snapshot().status, 'active')
  })

  for (const [name, response] of [
    ['no token', { ...loginResponse('ADOPTER', 'x'), accessToken: '' }],
    ['no user', { ...loginResponse('ADOPTER', 'x'), user: null }],
    ['unknown role', loginResponse('SUPERUSER', 'x')],
  ]) {
    test(`an invalid login response (${name}) throws and starts nothing`, async () => {
      const tab = await browser.openTab()
      assert.throws(() => tab.run((s) => s.startSession(response)))
      assert.equal(tab.snapshot().status, 'anonymous')
      assert.equal(browser.data.size, 0)
    })
  }
})

describe('401 handling (wrong email or password must not end a session)', () => {
  test('a 401 for a request sent without a token (the login request) changes nothing', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.handleUnauthorized(null))
    assert.equal(tab.snapshot().status, 'anonymous')
    assert.equal(browser.data.has(KEYS.sessionEnd), false)
  })

  test('a 401 without a token or with an old token does not end the active session', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    tab.run((s) => s.handleUnauthorized(null))
    tab.run((s) => s.handleUnauthorized(undefined))
    tab.run((s) => s.handleUnauthorized('older-token'))
    assert.equal(tab.snapshot().status, 'active')
    assert.equal(browser.data.get(KEYS.token), 'token-1')
  })

  test('a 401 for the current token ends the session as expired and clears storage', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    tab.run((s) => s.handleUnauthorized('token-1'))
    assert.equal(tab.snapshot().status, 'expired')
    assert.equal(tab.token(), null)
    for (const key of [KEYS.token, KEYS.user, KEYS.expiresAt, KEYS.sessionId]) assert.equal(browser.data.has(key), false)
    assert.equal(JSON.parse(browser.data.get(KEYS.sessionEnd)).reason, 'expired')
  })

  test('several 401s for the same token end the session only once', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    const statuses = []
    tab.run((s) => s.subscribe(() => statuses.push(s.getSnapshot().status)))
    tab.run((s) => {
      s.handleUnauthorized('token-1')
      s.handleUnauthorized('token-1')
      s.handleUnauthorized('token-1')
    })
    assert.deepEqual(statuses, ['expired'])
  })

  test('the first end reason is kept (expired, then logout)', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    tab.run((s) => s.handleUnauthorized('token-1'))
    tab.run((s) => s.endSession('loggedOut'))
    assert.equal(tab.snapshot().status, 'expired')
  })

  test('logout ends the session as loggedOut and returns the old token for the logout request', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    const token = tab.run((s) => s.endSession('loggedOut'))
    assert.equal(token, 'token-1')
    assert.equal(tab.snapshot().status, 'loggedOut')
    assert.equal(browser.data.has(KEYS.token), false)
  })
})

describe('session lifetime (expiresIn)', () => {
  test('the session expires when the lifetime is over', async (t) => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))

    t.mock.timers.tick(MINUTES_30 * 1000 - 1)
    assert.equal(tab.snapshot().status, 'active')

    t.mock.timers.tick(1)
    assert.equal(tab.snapshot().status, 'expired')
    assert.equal(tab.token(), null)
  })

  test('expireIfDue ends a session whose time is over (used before each request)', async (t) => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1', 60)))
    assert.equal(tab.run((s) => s.expireIfDue()), false)
    t.mock.timers.setTime(NOW + 60 * 1000)
    assert.equal(tab.run((s) => s.expireIfDue()), true)
    assert.equal(tab.snapshot().status, 'expired')
  })

  test('without expiresIn there is no client-side timer', async (t) => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession({ ...loginResponse('ADOPTER', 'token-1'), expiresIn: undefined }))
    t.mock.timers.tick(24 * 60 * 60 * 1000)
    assert.equal(tab.snapshot().status, 'active')
    assert.equal(browser.data.has(KEYS.expiresAt), false)
  })
})

describe('restore on page reload', () => {
  test('a valid stored session is restored with the same user and session id', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADMIN', 'token-1')))
    const before = tab.snapshot()

    const reloaded = await browser.reload(tab)
    const after = reloaded.snapshot()
    assert.equal(after.status, 'active')
    assert.equal(after.user.role, 'ADMIN')
    assert.equal(after.sessionId, before.sessionId)
    assert.equal(reloaded.token(), 'token-1')
  })

  test('a restored session still expires at the stored time', async (t) => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    t.mock.timers.tick(20 * 60 * 1000)
    const reloaded = await browser.reload(tab)
    assert.equal(reloaded.snapshot().status, 'active')
    t.mock.timers.tick(10 * 60 * 1000)
    assert.equal(reloaded.snapshot().status, 'expired')
  })

  test('a stored session whose time is over is restored as expired (Login shows the notice)', async (t) => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    tab.closed = true
    t.mock.timers.setTime(NOW + MINUTES_30 * 1000 + 1)
    const reloaded = await browser.openTab()
    assert.equal(reloaded.snapshot().status, 'expired')
    assert.equal(browser.data.has(KEYS.token), false)
  })

  test('a session ended in storage (end record for its id) is not restored', async () => {
    const tab = await browser.openTab()
    tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    const sid = tab.snapshot().sessionId
    tab.closed = true
    browser.data.set(KEYS.sessionEnd, JSON.stringify({ reason: 'loggedOut', sid, at: NOW }))
    const reloaded = await browser.openTab()
    assert.equal(reloaded.snapshot().status, 'anonymous')
    assert.equal(browser.data.has(KEYS.token), false)
  })

  for (const [name, key, value] of [
    ['broken user JSON', KEYS.user, '{not json'],
    ['unknown role', KEYS.user, JSON.stringify({ id: 1, role: 'ROOT' })],
    ['broken expiry', KEYS.expiresAt, 'soon'],
  ]) {
    test(`an invalid stored session (${name}) is not restored and its keys are removed`, async () => {
      const tab = await browser.openTab()
      tab.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
      tab.closed = true
      browser.data.set(key, value)
      const reloaded = await browser.openTab()
      assert.equal(reloaded.snapshot().status, 'anonymous')
      assert.equal(reloaded.token(), null)
      assert.equal(browser.data.has(KEYS.token), false)
    })
  }

  test('keys without a token are left alone (another tab may be writing a login)', async () => {
    browser.data.set(KEYS.user, JSON.stringify({ id: 1, role: 'ADOPTER' }))
    browser.data.set(KEYS.sessionId, 'sid-in-progress')
    const tab = await browser.openTab()
    assert.equal(tab.snapshot().status, 'anonymous')
    assert.equal(browser.data.get(KEYS.sessionId), 'sid-in-progress')
  })
})

describe('cross-tab sync', () => {
  async function twoTabs() {
    const a = await browser.openTab()
    const b = await browser.openTab()
    return { a, b }
  }

  test('login in one tab signs in the other tab with the same session', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    assert.equal(b.snapshot().status, 'anonymous')
    browser.deliverEvents()
    assert.equal(b.snapshot().status, 'active')
    assert.equal(b.snapshot().sessionId, a.snapshot().sessionId)
    assert.equal(b.token(), 'token-1')
  })

  test('logout in one tab logs out the other tab (no "expired" message)', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    browser.deliverEvents()
    a.run((s) => s.endSession('loggedOut'))
    browser.deliverEvents()
    assert.equal(b.snapshot().status, 'loggedOut')
    assert.equal(b.token(), null)
  })

  test('a 401 for the session in one tab shows the other tab as expired', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    browser.deliverEvents()
    a.run((s) => s.handleUnauthorized('token-1'))
    browser.deliverEvents()
    assert.equal(b.snapshot().status, 'expired')
  })

  test('a new login in one tab moves the other tab to the new session', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    browser.deliverEvents()
    const oldSid = b.snapshot().sessionId

    a.run((s) => s.startSession(loginResponse('SHELTER_OWNER', 'token-2')))
    browser.deliverEvents()

    const snapshot = b.snapshot()
    assert.equal(snapshot.status, 'active')
    assert.equal(snapshot.user.role, 'SHELTER_OWNER')
    assert.notEqual(snapshot.sessionId, oldSid)
    assert.equal(b.token(), 'token-2')
  })

  test('a late 401 for the old token after a new login does not end the new session', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    browser.deliverEvents()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-2')))
    browser.deliverEvents()

    b.run((s) => s.handleUnauthorized('token-1'))
    a.run((s) => s.handleUnauthorized('token-1'))
    browser.deliverEvents()
    assert.equal(a.snapshot().status, 'active')
    assert.equal(b.snapshot().status, 'active')
    assert.equal(browser.data.get(KEYS.token), 'token-2')
  })

  test('a tab opened after login in another tab starts signed in', async () => {
    const a = await browser.openTab()
    a.run((s) => s.startSession(loginResponse('ADMIN', 'token-1')))
    const c = await browser.openTab()
    assert.equal(c.snapshot().status, 'active')
    assert.equal(c.snapshot().user.role, 'ADMIN')
  })

  test('events for keys outside the session are ignored', async () => {
    const { a, b } = await twoTabs()
    a.run((s) => s.startSession(loginResponse('ADOPTER', 'token-1')))
    browser.deliverEvents()
    a.run(() => browser.localStorage.setItem('some_other_key', 'x'))
    browser.deliverEvents()
    assert.equal(b.snapshot().status, 'active')
  })
})
