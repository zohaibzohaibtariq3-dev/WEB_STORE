import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import StatusFilter from '../components/orders/StatusFilter'
import OrderListRow from '../components/orders/OrderListRow'
import { orderStatusFilters } from '../data/ordersData'
import { ordersApi } from '../api/ordersApi'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'

const ACTIVE_STATUSES = new Set(['pending', 'confirmed', 'processing', 'shipped'])

export default function OrdersListPage() {
  const [status, setStatus] = useState('active')
  const [orders, setOrders] = useState([])
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const { refreshCart } = useCart()
  const toast = useToast()
  const navigate = useNavigate()

  const loadOrders = async (pageNum = 1, append = false) => {
    setLoading(true)
    setError('')
    try {
      const res = await ordersApi.getOrders({ page: pageNum, page_size: 10 })
      const mapped = (res.items || []).map((o) => ({
        key: o.id,
        id: o.id,
        orderNumber: o.order_number,
        items: `Total: $${Number(o.total).toFixed(2)} • ${o.payment_method.toUpperCase()} (${o.payment_status})`,
        status: o.status,
        count: o.item_count,
        image: null,
      }))
      setOrders((prev) => (append ? [...prev, ...mapped] : mapped))
      setPage(pageNum)
      setPages(Number(res.pages || 1))
    } catch (err) {
      setError(err.message || 'Unable to load orders.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadOrders(1, false)
  }, [])

  const isActive = status === 'active'
  const filtered = orders.filter((o) => (isActive ? ACTIVE_STATUSES.has(o.status) : !ACTIVE_STATUSES.has(o.status)))

  const handleBuyAgain = async (orderId) => {
    try {
      const res = await ordersApi.reorder(orderId)
      await refreshCart()
      toast.success(`Added ${res.added || 0} item(s) to your cart`)
      navigate('/cart')
    } catch (err) {
      toast.error(err.message || 'Could not reorder items.')
    }
  }

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">My Orders</h2>
          <StatusFilter value={status} options={orderStatusFilters} onChange={setStatus} />
        </div>
        <hr className="mb-6 mt-[19px] border-[#ECEDF1]" />

        {error && (
          <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {loading && orders.length === 0 ? (
          <div className="space-y-4">
            {[0, 1].map((i) => (
              <div key={i} className="h-20 animate-pulse rounded-lg bg-black/5" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-12 text-center">
            <p className="text-[15px] text-[#868AA0]">No {isActive ? 'active' : 'completed'} orders found.</p>
            <Link
              to="/category"
              className="mt-4 inline-flex h-[42px] items-center rounded-full bg-[#8CC63E] px-6 text-[13px] font-semibold text-white"
            >
              Start Shopping
            </Link>
          </div>
        ) : (
          <ul className="space-y-8">
            {filtered.map((o) => (
              <li key={o.key}>
                <OrderListRow
                  order={o}
                  variant={isActive ? 'active' : 'complete'}
                  onBuyAgain={handleBuyAgain}
                />
              </li>
            ))}
          </ul>
        )}
      </ProfileCard>

      {page < pages && (
        <div className="flex justify-center pt-10">
          <button
            type="button"
            disabled={loading}
            onClick={() => loadOrders(page + 1, true)}
            className="h-[48px] w-[216px] cursor-pointer rounded-full border border-[#E5E5EA] bg-white text-[14px] font-medium text-black transition hover:bg-[#F9FAFB] disabled:opacity-50"
          >
            {loading ? 'Loading...' : 'Load More'}
          </button>
        </div>
      )}
    </ProfileLayout>
  )
}
