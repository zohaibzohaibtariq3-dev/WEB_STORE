import { apiRequest } from './client'

export const cartApi = {
  getCart() {
    return apiRequest('/cart')
  },
  addItem(payload) {
    return apiRequest('/cart/items', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateItem(itemId, quantity) {
    return apiRequest(`/cart/items/${itemId}`, {
      method: 'PATCH',
      body: JSON.stringify({ quantity }),
    })
  },
  removeItem(itemId) {
    return apiRequest(`/cart/items/${itemId}`, {
      method: 'DELETE',
    })
  },
  clearCart() {
    return apiRequest('/cart', {
      method: 'DELETE',
    })
  },
  applyPromo(code) {
    return apiRequest('/cart/promo', {
      method: 'POST',
      body: JSON.stringify({ code }),
    })
  },
  removePromo() {
    return apiRequest('/cart/promo', {
      method: 'DELETE',
    })
  },
  validatePromo(code) {
    return apiRequest('/promo-codes/validate', {
      method: 'POST',
      body: JSON.stringify({ code }),
    })
  },
}
