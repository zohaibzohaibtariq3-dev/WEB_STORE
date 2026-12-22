import { apiRequest, resolveMediaUrl } from './client'

function toQuery(params = {}) {
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '' && !(Array.isArray(val) && val.length === 0)) {
      if (Array.isArray(val)) {
        val.forEach((v) => qs.append(key, String(v)))
      } else {
        qs.set(key, String(val))
      }
    }
  })
  const str = qs.toString()
  return str ? `?${str}` : ''
}

export function normalizeProduct(p) {
  if (!p) return null
  const price = Number(p.final_price ?? p.discounted_price ?? p.price ?? 0)
  const originalPrice = p.discounted_price != null && Number(p.discounted_price) < Number(p.price)
    ? Number(p.price)
    : null
  const primaryImage = resolveMediaUrl(
    p.primary_image_url || p.image_url || p.image || p.images?.[0]?.url || '',
  )
  return {
    ...p,
    id: p.id,
    name: p.name,
    slug: p.slug,
    price,
    originalPrice,
    discount: p.discount_percent ? Number(p.discount_percent) : (originalPrice ? Math.round(((originalPrice - price) / originalPrice) * 100) : 0),
    image: primaryImage,
    primary_image_url: primaryImage,
    rating: Number(p.average_rating ?? p.rating ?? 0),
    reviewsCount: Number(p.total_reviews ?? 0),
  }
}

export const catalogApi = {
  async getHome(limit = 8) {
    const data = await apiRequest(`/home${toQuery({ limit })}`, { auth: false })
    return {
      ...data,
      new_arrivals: (data.new_arrivals || []).map(normalizeProduct),
      top_sellers: (data.top_sellers || []).map(normalizeProduct),
      featured_products: (data.featured_products || []).map(normalizeProduct),
    }
  },
  async listProducts(params = {}) {
    const data = await apiRequest(`/products${toQuery(params)}`, { auth: false })
    return {
      ...data,
      items: (data.items || []).map(normalizeProduct),
    }
  },
  async getProduct(idOrSlug) {
    const isNumeric = /^\d+$/.test(String(idOrSlug))
    const path = isNumeric ? `/products/${idOrSlug}` : `/products/slug/${encodeURIComponent(idOrSlug)}`
    const p = await apiRequest(path, { auth: false })
    return {
      ...normalizeProduct(p),
      images: (p.images || []).map((img) => ({
        ...img,
        url: resolveMediaUrl(img.url || img.image_url),
      })),
    }
  },
  async getRelatedProducts(productId, limit = 4) {
    const items = await apiRequest(`/products/${productId}/related${toQuery({ limit })}`, { auth: false })
    return (items || []).map(normalizeProduct)
  },
  async getNewArrivals(limit = 12) {
    const items = await apiRequest(`/products/new-arrivals${toQuery({ limit })}`, { auth: false })
    return (items || []).map(normalizeProduct)
  },
  async getTopSellers(limit = 12) {
    const items = await apiRequest(`/products/top-sellers${toQuery({ limit })}`, { auth: false })
    return (items || []).map(normalizeProduct)
  },
  async getFeatured(limit = 12) {
    const items = await apiRequest(`/products/featured${toQuery({ limit })}`, { auth: false })
    return (items || []).map(normalizeProduct)
  },
  getDressStyles() {
    return apiRequest('/products/dress-styles', { auth: false })
  },
  getColors() {
    return apiRequest('/products/colors', { auth: false })
  },
  getSizes() {
    return apiRequest('/products/sizes', { auth: false })
  },
  listCategories(params = {}) {
    return apiRequest(`/categories${toQuery(params)}`, { auth: false })
  },
  getCategoryTree() {
    return apiRequest('/categories/tree', { auth: false })
  },
  listBrands(params = {}) {
    return apiRequest(`/brands${toQuery(params)}`, { auth: false })
  },
}
