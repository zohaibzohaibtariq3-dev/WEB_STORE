import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { cartApi } from '../api/cartApi'
import { resolveMediaUrl } from '../api/client'
import { useAuth } from './AuthContext'

const CartContext = createContext(null)
const STORAGE_KEY = 'afriva-guest-cart'
const DELIVERY_FEE = 15

function loadGuestCart() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    if (saved && Array.isArray(saved.items)) {
      return { items: saved.items, promo: saved.promo ?? null }
    }
  } catch {
    /* ignore broken storage */
  }
  return { items: [], promo: null }
}

function mapBackendCart(data) {
  const items = (data?.items || []).map((i) => ({
    id: i.id,
    productId: i.product_id,
    variantId: i.variant_id,
    name: i.product_name,
    slug: i.slug,
    image: resolveMediaUrl(i.image_url || ''),
    color: i.color || 'Default',
    size: i.size || 'One Size',
    qty: i.quantity,
    price: Number(i.unit_price),
    originalPrice: Number(i.original_price),
    lineTotal: Number(i.line_total),
    availableStock: i.available_stock,
    inStock: i.in_stock,
    issue: i.issue,
  }))
  return {
    items,
    promo: data?.promo || null,
    summary: {
      subtotal: Number(data?.subtotal ?? 0),
      discount: Number(data?.product_discount ?? 0),
      discountRate: 0,
      promo: data?.promo?.code || null,
      promoDiscount: Number(data?.promo_discount ?? 0),
      discountTotal: Number(data?.discount_total ?? 0),
      delivery: Number(data?.delivery_fee ?? 0),
      total: Number(data?.total ?? 0),
      hasIssues: Boolean(data?.has_issues),
    },
  }
}

export function CartProvider({ children }) {
  const { isAuthenticated } = useAuth()
  const [guestState, setGuestState] = useState(loadGuestCart)
  const [serverState, setServerState] = useState(null)
  const [loading, setLoading] = useState(false)

  const fetchServerCart = useCallback(async () => {
    if (!isAuthenticated) {
      setServerState(null)
      return null
    }
    setLoading(true)
    try {
      const data = await cartApi.getCart()
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return mapped
    } catch {
      return null
    } finally {
      setLoading(false)
    }
  }, [isAuthenticated])

  useEffect(() => {
    if (isAuthenticated) {
      fetchServerCart()
    } else {
      setServerState(null)
    }
  }, [isAuthenticated, fetchServerCart])

  useEffect(() => {
    if (!isAuthenticated) {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(guestState))
      } catch {
        /* ignore storage error */
      }
    }
  }, [guestState, isAuthenticated])

  const guestSummary = useMemo(() => {
    const subtotal = guestState.items.reduce((sum, i) => sum + Number(i.price) * i.qty, 0)
    const delivery = guestState.items.length ? DELIVERY_FEE : 0
    return {
      subtotal,
      discount: 0,
      discountRate: 0,
      promo: guestState.promo?.code || null,
      promoDiscount: 0,
      discountTotal: 0,
      delivery,
      total: subtotal + delivery,
      hasIssues: false,
    }
  }, [guestState])

  const items = isAuthenticated ? (serverState?.items ?? []) : guestState.items
  const summary = isAuthenticated ? (serverState?.summary ?? guestSummary) : guestSummary

  const addItem = useCallback(async (product, qty = 1) => {
    if (isAuthenticated) {
      const data = await cartApi.addItem({
        product_id: product.productId ?? product.id,
        quantity: qty,
        color_id: product.colorId ?? undefined,
        size_id: product.sizeId ?? undefined,
      })
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return mapped
    }

    setGuestState((s) => {
      const pid = product.productId ?? product.id
      const match = s.items.find(
        (i) => i.productId === pid && i.size === product.size && i.color === product.color,
      )
      if (match) {
        return { ...s, items: s.items.map((i) => (i === match ? { ...i, qty: i.qty + qty } : i)) }
      }
      const id = `cart-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
      return {
        ...s,
        items: [
          ...s.items,
          {
            ...product,
            id,
            productId: pid,
            qty,
            price: Number(product.price),
          },
        ],
      }
    })
    return null
  }, [isAuthenticated])

  const updateQty = useCallback(async (id, qty) => {
    if (isAuthenticated) {
      const data = await cartApi.updateItem(id, qty)
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return mapped
    }
    setGuestState((s) => ({
      ...s,
      items: s.items.map((i) => (i.id === id ? { ...i, qty } : i)),
    }))
    return null
  }, [isAuthenticated])

  const removeItem = useCallback(async (id) => {
    if (isAuthenticated) {
      const data = await cartApi.removeItem(id)
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return mapped
    }
    setGuestState((s) => ({
      ...s,
      items: s.items.filter((i) => i.id !== id),
    }))
    return null
  }, [isAuthenticated])

  const applyPromo = useCallback(async (code) => {
    if (isAuthenticated) {
      const data = await cartApi.applyPromo(code)
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return true
    }
    const res = await cartApi.validatePromo(code)
    setGuestState((s) => ({ ...s, promo: { code: res.code, ...res } }))
    return true
  }, [isAuthenticated])

  const removePromo = useCallback(async () => {
    if (isAuthenticated) {
      const data = await cartApi.removePromo()
      const mapped = mapBackendCart(data)
      setServerState(mapped)
      return
    }
    setGuestState((s) => ({ ...s, promo: null }))
  }, [isAuthenticated])

  const clearCart = useCallback(async () => {
    if (isAuthenticated) {
      await cartApi.clearCart()
      setServerState((s) => (s ? { ...s, items: [], promo: null, summary: { ...s.summary, subtotal: 0, discount: 0, promoDiscount: 0, delivery: 0, total: 0 } } : null))
      return
    }
    setGuestState({ items: [], promo: null })
  }, [isAuthenticated])

  const value = useMemo(
    () => ({
      items,
      summary,
      loading,
      count: items.reduce((n, i) => n + i.qty, 0),
      refreshCart: fetchServerCart,
      addItem,
      updateQty,
      removeItem,
      applyPromo,
      removePromo,
      clearCart,
    }),
    [items, summary, loading, fetchServerCart, addItem, updateQty, removeItem, applyPromo, removePromo, clearCart],
  )

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart must be used inside <CartProvider>')
  return ctx
}
