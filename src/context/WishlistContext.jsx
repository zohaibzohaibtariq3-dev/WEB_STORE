import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { wishlistApi } from '../api/wishlistApi'
import { useAuth } from './AuthContext'

const WishlistContext = createContext(null)
const STORAGE_KEY = 'afriva-guest-wishlist'

function loadGuestWishlist() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    if (Array.isArray(saved)) return saved
  } catch {
    /* ignore broken storage */
  }
  return []
}

export function WishlistProvider({ children }) {
  const { isAuthenticated } = useAuth()
  const [guestItems, setGuestItems] = useState(loadGuestWishlist)
  const [serverItems, setServerItems] = useState([])
  const [loading, setLoading] = useState(false)

  const refreshWishlist = useCallback(async () => {
    if (!isAuthenticated) {
      setServerItems([])
      return []
    }
    setLoading(true)
    try {
      const data = await wishlistApi.getWishlist()
      const mapped = (data?.items || []).map((entry) => ({
        ...entry.product,
        id: entry.product.id,
        added_at: entry.added_at,
      }))
      setServerItems(mapped)
      return mapped
    } catch {
      return []
    } finally {
      setLoading(false)
    }
  }, [isAuthenticated])

  useEffect(() => {
    if (isAuthenticated) {
      refreshWishlist()
    } else {
      setServerItems([])
    }
  }, [isAuthenticated, refreshWishlist])

  useEffect(() => {
    if (!isAuthenticated) {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(guestItems))
      } catch {
        /* ignore */
      }
    }
  }, [guestItems, isAuthenticated])

  const items = isAuthenticated ? serverItems : guestItems

  const isInWishlist = useCallback(
    (productId) => items.some((i) => Number(i.id) === Number(productId)),
    [items],
  )

  const addItem = useCallback(async (product) => {
    const productId = product.id ?? product.productId
    if (isAuthenticated) {
      await wishlistApi.addItem(productId)
      await refreshWishlist()
      return
    }
    setGuestItems((list) => (list.some((i) => i.id === productId) ? list : [...list, { ...product, id: productId }]))
  }, [isAuthenticated, refreshWishlist])

  const removeItem = useCallback(async (productId) => {
    if (isAuthenticated) {
      await wishlistApi.removeItem(productId)
      setServerItems((list) => list.filter((i) => Number(i.id) !== Number(productId)))
      return
    }
    setGuestItems((list) => list.filter((i) => Number(i.id) !== Number(productId)))
  }, [isAuthenticated])

  const toggleItem = useCallback(async (product) => {
    const productId = product.id ?? product.productId
    if (isInWishlist(productId)) {
      await removeItem(productId)
      return false
    }
    await addItem(product)
    return true
  }, [isInWishlist, removeItem, addItem])

  const clearWishlist = useCallback(async () => {
    if (isAuthenticated) {
      await wishlistApi.clearWishlist()
      setServerItems([])
      return
    }
    setGuestItems([])
  }, [isAuthenticated])

  const value = useMemo(
    () => ({
      items,
      loading,
      count: items.length,
      isInWishlist,
      addItem,
      removeItem,
      toggleItem,
      clearWishlist,
      refreshWishlist,
    }),
    [items, loading, isInWishlist, addItem, removeItem, toggleItem, clearWishlist, refreshWishlist],
  )

  return <WishlistContext.Provider value={value}>{children}</WishlistContext.Provider>
}

export function useWishlist() {
  const ctx = useContext(WishlistContext)
  if (!ctx) throw new Error('useWishlist must be used inside <WishlistProvider>')
  return ctx
}
