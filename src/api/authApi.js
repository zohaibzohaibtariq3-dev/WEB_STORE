import { ApiError, apiRequest } from './client'

export { ApiError }

export const authApi = {
  login(payload) {
    return apiRequest('/auth/login', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  register(payload) {
    return apiRequest('/auth/register', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  verifyEmail(payload) {
    return apiRequest('/auth/verify-email', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  resendVerification(payload) {
    return apiRequest('/auth/resend-verification', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  forgotPassword(payload) {
    return apiRequest('/auth/forgot-password', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  verifyResetOtp(payload) {
    return apiRequest('/auth/verify-reset-otp', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  resetPassword(payload) {
    return apiRequest('/auth/reset-password', {
      method: 'POST',
      auth: false,
      body: JSON.stringify(payload),
    })
  },
  refresh(refresh_token) {
    return apiRequest('/auth/refresh', {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ refresh_token }),
    })
  },
  logout(refresh_token) {
    return apiRequest('/auth/logout', {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ refresh_token }),
    })
  },
  logoutAll() {
    return apiRequest('/auth/logout-all', { method: 'POST' })
  },
  me() {
    return apiRequest('/auth/me')
  },
}
