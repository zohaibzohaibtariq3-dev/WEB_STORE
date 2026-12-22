import { apiRequest } from './client'

export const returnsApi = {
  getPolicy() {
    return apiRequest('/returns/policy', { auth: false })
  },
  getEligibility(orderId) {
    return apiRequest(`/returns/eligibility/${orderId}`)
  },
  listReturns(params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/returns${str ? `?${str}` : ''}`)
  },
  getReturn(returnId) {
    return apiRequest(`/returns/${returnId}`)
  },
  createReturn(payload) {
    return apiRequest('/returns', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  cancelReturn(returnId) {
    return apiRequest(`/returns/${returnId}/cancel`, {
      method: 'POST',
    })
  },
  uploadReturnImages(returnId, files) {
    const formData = new FormData()
    files.forEach((f) => formData.append('files', f))
    return apiRequest(`/returns/${returnId}/images`, {
      method: 'POST',
      body: formData,
    })
  },
  getRefundHistory() {
    return apiRequest('/returns/refunds/history')
  },
  requestRefund(orderId, payload) {
    return apiRequest(`/returns/orders/${orderId}/refund-request`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
}
