// Screen 2 – Register: form rules and server error mapping (no React, tested with node:test).
// Limits follow backend/app/schemas/auth.py (RegisterRequest).

export const ACCOUNT_TYPES = Object.freeze([
  Object.freeze({ role: 'ADOPTER', title: 'Adopter', description: 'Browse animals and apply to adopt.' }),
  Object.freeze({ role: 'SHELTER_OWNER', title: 'Shelter Owner', description: 'Manage your shelter and animals.' }),
])

export const FULL_NAME_MAX = 120
export const PASSWORD_MIN = 8
// bcrypt uses at most 72 bytes; non-ASCII characters (ç, ğ, ş …) take 2 bytes or more.
export const PASSWORD_MAX_BYTES = 72

const EMAIL_PATTERN = /^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/
const ROLES = ACCOUNT_TYPES.map((type) => type.role)
const FIELDS = ['fullName', 'email', 'password', 'role']

export function utf8Length(text) {
  return new TextEncoder().encode(text).length
}

// Values sent to the API. The password is never trimmed.
export function normalizeRegisterForm(form) {
  return {
    role: form.role,
    fullName: form.fullName.trim(),
    email: form.email.trim(),
    password: form.password,
    confirmPassword: form.confirmPassword,
  }
}

export function validateRegisterForm(values) {
  const errors = {}
  if (!ROLES.includes(values.role)) errors.role = 'Choose an account type.'

  if (!values.fullName) errors.fullName = 'Enter your full name.'
  else if (values.fullName.length > FULL_NAME_MAX) errors.fullName = `Use at most ${FULL_NAME_MAX} characters.`

  if (!values.email) errors.email = 'Enter your email address.'
  else if (!EMAIL_PATTERN.test(values.email)) errors.email = 'Enter a valid email address, for example you@example.com.'

  if (!values.password) errors.password = 'Create a password.'
  else if (values.password.length < PASSWORD_MIN) errors.password = `Use at least ${PASSWORD_MIN} characters.`
  else if (utf8Length(values.password) > PASSWORD_MAX_BYTES) errors.password = 'This password is too long. Use a shorter one.'

  if (!values.confirmPassword) errors.confirmPassword = 'Re-enter your password.'
  else if (values.password && values.confirmPassword !== values.password) errors.confirmPassword = 'The passwords do not match.'

  return errors
}

// Returns { field, message } for an error shown under a field, or { form, message } for the
// message above the form. Errors come from api/client.js as {status, message}.
export function registerErrorMessage(error) {
  const serverMessage = error?.message && error.message !== 'Request failed' ? error.message : null
  switch (error?.status) {
    case 409:
      return { field: 'email', message: serverMessage ?? 'This email address is already registered.' }
    case 400: {
      // Backend format: "<field>: <reason>" for the first invalid field.
      const field = serverMessage?.split(':')[0]
      if (FIELDS.includes(field)) {
        return { field, message: 'Please check this field.' }
      }
      return { form: true, message: 'Please check your details and try again.' }
    }
    case 0:
      return { form: true, message: 'We could not reach the server. Check your connection and try again.' }
    default:
      return { form: true, message: 'Something went wrong. Please try again.' }
  }
}
