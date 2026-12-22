import { apiRequest } from './client'

export const accountApi = {
  getMe() {
    return apiRequest('/users/me')
  },
  updateMe(payload) {
    return apiRequest('/users/me', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteMe(password) {
    return apiRequest('/users/me', {
      method: 'DELETE',
      body: JSON.stringify({ password }),
    })
  },
  changePassword(payload) {
    return apiRequest('/users/me/change-password', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  uploadProfilePicture(file) {
    const formData = new FormData()
    formData.append('file', file)
    return apiRequest('/users/me/profile-picture', {
      method: 'POST',
      body: formData,
    })
  },
  deleteProfilePicture() {
    return apiRequest('/users/me/profile-picture', {
      method: 'DELETE',
    })
  },
  listSessions() {
    return apiRequest('/users/me/sessions')
  },
  listAddresses() {
    return apiRequest('/addresses')
  },
  createAddress(payload) {
    return apiRequest('/addresses', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateAddress(addressId, payload) {
    return apiRequest(`/addresses/${addressId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteAddress(addressId) {
    return apiRequest(`/addresses/${addressId}`, {
      method: 'DELETE',
    })
  },
  setDefaultAddress(addressId) {
    return apiRequest(`/addresses/${addressId}/default`, {
      method: 'POST',
    })
  },
  listCountries() {
    return apiRequest('/countries', { auth: false })
  },
  listMyPayments(params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/payments${str ? `?${str}` : ''}`)
  },
}
