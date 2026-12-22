import { apiRequest } from './client'

export const ordersApi = {
  getCheckoutSummary(params = {}) {
    const qs = new URLSearchParams()
    if (params.shipping_method) qs.set('shipping_method', params.shipping_method)
    const str = qs.toString()
    return apiRequest(`/checkout/summary${str ? `?${str}` : ''}`)
  },
  placeOrder(payload) {
    return apiRequest('/checkout/place-order', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  getOrders(params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/orders${str ? `?${str}` : ''}`)
  },
  getOrder(orderId) {
    return apiRequest(`/orders/${orderId}`)
  },
  getOrderByNumber(orderNumber) {
    return apiRequest(`/orders/number/${encodeURIComponent(orderNumber)}`)
  },
  cancelOrder(orderId, reason) {
    return apiRequest(`/orders/${orderId}/cancel`, {
      method: 'POST',
      body: JSON.stringify({ reason: reason || 'Cancelled by customer' }),
    })
  },
  reorder(orderId) {
    return apiRequest(`/orders/${orderId}/reorder`, {
      method: 'POST',
    })
  },
  trackOrder(orderId) {
    return apiRequest(`/orders/${orderId}/tracking`)
  },
  getShippingMethods() {
    return apiRequest('/shipments/methods', { auth: false })
  },
  getPaymentMethods() {
    return apiRequest('/payments/methods', { auth: false })
  },
  retryPayment(orderId) {
    return apiRequest(`/payments/orders/${orderId}/retry`, {
      method: 'POST',
    })
  },
  submitBankReference(paymentId, transfer_reference) {
    return apiRequest(`/payments/${paymentId}/bank-reference`, {
      method: 'POST',
      body: JSON.stringify({ transfer_reference }),
    })
  },
}
