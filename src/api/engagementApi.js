import { apiRequest } from './client'

export const engagementApi = {
  getNotifications(params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/notifications${str ? `?${str}` : ''}`)
  },
  getUnreadCount() {
    return apiRequest('/notifications/unread-count')
  },
  markNotificationRead(notificationId) {
    return apiRequest(`/notifications/${notificationId}/read`, { method: 'POST' })
  },
  markAllNotificationsRead() {
    return apiRequest('/notifications/read-all', { method: 'POST' })
  },
  deleteNotification(notificationId) {
    return apiRequest(`/notifications/${notificationId}`, { method: 'DELETE' })
  },
  listReviews(params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/reviews${str ? `?${str}` : ''}`, { auth: false })
  },
  getProductReviews(productId, params = {}) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    const str = qs.toString()
    return apiRequest(`/reviews/product/${productId}${str ? `?${str}` : ''}`, { auth: false })
  },
  getProductReviewSummary(productId) {
    return apiRequest(`/reviews/product/${productId}/summary`, { auth: false })
  },
  getReviewEligibility(productId) {
    return apiRequest(`/reviews/eligibility/${productId}`)
  },
  getMyReviews() {
    return apiRequest('/reviews/mine')
  },
  createReview(payload) {
    return apiRequest('/reviews', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateReview(reviewId, payload) {
    return apiRequest(`/reviews/${reviewId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteReview(reviewId) {
    return apiRequest(`/reviews/${reviewId}`, {
      method: 'DELETE',
    })
  },
  subscribeNewsletter(email, source = 'footer') {
    return apiRequest('/newsletter/subscribe', {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ email, source }),
    })
  },
  getFaqs() {
    return apiRequest('/content/faqs', { auth: false })
  },
  getContentPage(slug) {
    return apiRequest(`/content/pages/${encodeURIComponent(slug)}`, { auth: false })
  },
}
