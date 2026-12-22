import { apiRequest } from './client'
import { normalizeProduct } from './catalogApi'

export const wishlistApi = {
  async getWishlist() {
    const data = await apiRequest('/wishlist')
    return {
      ...data,
      items: (data.items || []).map((item) => ({
        ...item,
        product: normalizeProduct(item.product),
      })),
    }
  },
  addItem(product_id) {
    return apiRequest('/wishlist/items', {
      method: 'POST',
      body: JSON.stringify({ product_id }),
    })
  },
  removeItem(productId) {
    return apiRequest(`/wishlist/items/${productId}`, {
      method: 'DELETE',
    })
  },
  clearWishlist() {
    return apiRequest('/wishlist', {
      method: 'DELETE',
    })
  },
  moveToCart(productId, payload = { quantity: 1 }) {
    return apiRequest(`/wishlist/items/${productId}/move-to-cart`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  check(productId) {
    return apiRequest(`/wishlist/check/${productId}`)
  },
}
