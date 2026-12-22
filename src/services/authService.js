/**
 * Authentication API service boundary.
 * Currently uses mock responses for frontend-only testing.
 * Replace mock implementations with real HTTP requests when backend endpoints are ready.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

const TOKEN_KEY = 'afriva_token'
const USER_KEY = 'afriva_user'

/** Pulls a readable error message out of whatever shape the backend returns. */
async function getErrorMessage(response, fallback) {
  try {
    const data = await response.json()
    const detail = data?.message || data?.detail || data?.error
    if (typeof detail === 'string') return detail
    // FastAPI-style validation errors: detail is an array of { msg }
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg
  } catch {
    // response had no JSON body
  }
  return fallback
}

export function saveSession({ token, user }) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

/**
 * Authenticates a user with email and password.
 * @param {{ email: string, password: string }} credentials
 * @returns {Promise<{ success: boolean, user: { email: string }, token: string }>}
 */
export async function loginUser({ email, password }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.trim(), password }),
    })
    if (!response.ok) {
      throw new Error(await getErrorMessage(response, 'Invalid email or password'))
    }

    const data = await response.json()
    // Backend response shape can vary, so check the common places for token / user
    const payload = data?.data ?? data
    const token = payload?.access_token ?? payload?.token ?? data?.access_token ?? data?.token
    const user = payload?.user ?? data?.user ?? { email: email.trim() }

    if (!token) {
      throw new Error('Login succeeded but no token was returned by the server.')
    }

    saveSession({ token, user })
    return { success: true, user, token }
  }

  // Mock frontend response for testing
  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!email.trim() || !password) {
    throw new Error('Please enter both email and password.')
  }

  return {
    success: true,
    user: { email: email.trim() },
    token: 'mock-afriva-session-token',
  }
}

/**
 * Registers a new user account with email and password.
 * @param {{ email: string, password: string }} payload
 * @returns {Promise<{ success: boolean, user: { email: string }, token: string }>}
 */
export async function registerUser({ email, password }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    })
    if (!response.ok) {
      throw new Error('Unable to create account')
    }
    return response.json()
  }

  // Mock frontend response for testing
  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!email.trim() || !password) {
    throw new Error('Please enter email and password.')
  }

  return {
    success: true,
    user: { email: email.trim() },
    token: 'mock-afriva-registration-token',
  }
}

/**
 * Verifies a 4-digit email verification code.
 * @param {{ email: string, code: string }} payload
 * @returns {Promise<{ success: boolean, verified: boolean }>}
 */
export async function verifyEmailCode({ email, code }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/verify-email`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, code }),
    })
    if (!response.ok) {
      throw new Error('Invalid verification code')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 350))

  if (code.length !== 4) {
    throw new Error('Please enter the 4-digit verification code.')
  }

  return {
    success: true,
    verified: true,
  }
}

/**
 * Resends the email verification code.
 * @param {{ email: string }} payload
 * @returns {Promise<{ success: boolean }>}
 */
export async function resendVerificationCode({ email }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/resend-verification`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    })
    if (!response.ok) {
      throw new Error('Unable to resend verification code')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 250))

  return { success: true }
}

/**
 * Submits identity verification details (account type, country, and country ID).
 * @param {{ accountType: string, country: string, countryId: string }} payload
 * @returns {Promise<{ success: boolean, verified: boolean }>}
 */
export async function verifyIdentity({ accountType, country, countryId }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/verify-identity`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accountType, country, countryId }),
    })
    if (!response.ok) {
      throw new Error('Identity verification failed')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!accountType || !country || !countryId.trim()) {
    throw new Error('Please complete all verification fields.')
  }

  return {
    success: true,
    verified: true,
  }
}

/**
 * Completes the user profile (user name, phone number and optional avatar).
 * @param {{ username: string, phone: string, avatar: File | null }} payload
 * @returns {Promise<{ success: boolean }>}
 */
export async function setupProfile({ username, phone, avatar }) {
  if (API_BASE_URL) {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('phone', phone)
    if (avatar) formData.append('avatar', avatar)

    const response = await fetch(`${API_BASE_URL}/auth/setup-profile`, {
      method: 'POST',
      body: formData,
    })
    if (!response.ok) {
      throw new Error('Unable to complete profile')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!username.trim() || !phone.trim()) {
    throw new Error('Please fill in all required fields.')
  }

  return { success: true }
}

/**
 * Requests a password reset link for the given email.
 * @param {{ email: string }} payload
 * @returns {Promise<{ success: boolean }>}
 */
export async function requestPasswordReset({ email }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/forgot-password`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email }),
    })
    if (!response.ok) {
      throw new Error('Unable to send reset instructions')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!email.trim()) {
    throw new Error('Please enter your email.')
  }

  return { success: true }
}

/**
 * Sets a new password using the token from the reset link.
 * @param {{ token: string, password: string }} payload
 * @returns {Promise<{ success: boolean }>}
 */
export async function resetPassword({ token, password }) {
  if (API_BASE_URL) {
    const response = await fetch(`${API_BASE_URL}/auth/reset-password`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token, password }),
    })
    if (!response.ok) {
      throw new Error('Unable to reset password. The link may have expired.')
    }
    return response.json()
  }

  await new Promise((resolve) => setTimeout(resolve, 350))

  if (!password) {
    throw new Error('Please enter a new password.')
  }

  return { success: true }
}