const ENV_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')

export const API_BASE_URL =
  ENV_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000/api/v1' : '/api/v1')

export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, '')

const ACCESS_TOKEN_KEY = 'afriva_access_token'
const REFRESH_TOKEN_KEY = 'afriva_refresh_token'

export class ApiError extends Error {
  constructor(message, status = 0, code = 'unknown_error', details = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setTokens({ access_token, refresh_token }) {
  if (access_token) localStorage.setItem(ACCESS_TOKEN_KEY, access_token)
  if (refresh_token) localStorage.setItem(REFRESH_TOKEN_KEY, refresh_token)
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
  localStorage.removeItem('afriva_token')
  localStorage.removeItem('afriva_user')
}

export function resolveMediaUrl(url) {
  if (!url) return ''
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('data:') || url.startsWith('blob:')) {
    return url
  }
  if (url.startsWith('/')) {
    return `${API_ORIGIN}${url}`
  }
  return `${API_ORIGIN}/${url}`
}

let refreshPromise = null

async function refreshAccessToken() {
  const refreshToken = getRefreshToken()
  if (!refreshToken) return null

  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        })
        if (!res.ok) {
          clearTokens()
          window.dispatchEvent(new CustomEvent('afriva:auth-expired'))
          return null
        }
        const tokens = await res.json()
        setTokens(tokens)
        return tokens.access_token
      } catch {
        return null
      } finally {
        refreshPromise = null
      }
    })()
  }

  return refreshPromise
}

function buildError(data, status) {
  const errObj = data?.error
  const detailMsg = Array.isArray(errObj?.details) && errObj.details.length > 0
    ? errObj.details.map((d) => d.message || d.msg).filter(Boolean).join(' ')
    : Array.isArray(data?.detail) && data.detail.length > 0
      ? data.detail.map((d) => d.msg || d.message).filter(Boolean).join(' ')
      : null
  const message =
    detailMsg ||
    errObj?.message ||
    (typeof data?.detail === 'string' ? data.detail : null) ||
    data?.message ||
    `Request failed with status ${status}`

  return new ApiError(
    message,
    status,
    errObj?.code || 'request_failed',
    errObj?.details || null,
  )
}

export async function apiRequest(path, options = {}) {
  const { auth = true, retryOn401 = true, headers = {}, body, ...rest } = options
  const url = `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData

  const finalHeaders = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...headers,
  }

  if (auth) {
    const token = getAccessToken()
    if (token && !finalHeaders.Authorization) {
      finalHeaders.Authorization = `Bearer ${token}`
    }
  }

  let response
  try {
    response = await fetch(url, {
      ...rest,
      headers: finalHeaders,
      body,
    })
  } catch {
    throw new ApiError(
      'Unable to reach the server. Please check your connection and ensure the backend is running.',
      0,
      'network_error',
    )
  }

  if (response.status === 401 && auth && retryOn401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/refresh')) {
    const newToken = await refreshAccessToken()
    if (newToken) {
      return apiRequest(path, {
        ...options,
        retryOn401: false,
        headers: {
          ...headers,
          Authorization: `Bearer ${newToken}`,
        },
      })
    }
    clearTokens()
    window.dispatchEvent(new CustomEvent('afriva:auth-expired'))
  }

  let data = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      data = await response.json()
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    throw buildError(data, response.status)
  }

  return data
}
