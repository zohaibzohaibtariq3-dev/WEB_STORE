import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import OrderSummaryRow from '../components/orders/OrderSummaryRow'
import ShippingCard from '../components/orders/ShippingCard'
import OrderTimeline from '../components/orders/OrderTimeline'
import ReviewModal from '../components/notifications/ReviewModal'
import { ordersApi } from '../api/ordersApi'
import { engagementApi } from '../api/engagementApi'
import { resolveMediaUrl } from '../api/client'
import { useToast } from '../context/ToastContext'
import defaultAvatar from '../assets/default-avatar.png'

const STAGES = [
  { key: 'confirmed', label: 'Order Confirmed', text: 'Your order has been confirmed and is being prepared.' },
  { key: 'processing', label: 'Processing', text: 'Our team is packing your items for shipment.' },
  { key: 'shipped', label: 'Shipped', text: 'Your order is on its way to you.' },
  { key: 'delivered', label: 'Delivered', text: 'Your order has been delivered.' },
]
const STATUS_TO_STAGE = {
  pending: 0,
  confirmed: 0,
  processing: 1,
  shipped: 2,
  delivered: 3,
}
const STATUS_TO_STAGE_KEY = {
  pending: 'confirmed',
  confirmed: 'confirmed',
  processing: 'processing',
  shipped: 'shipped',
  delivered: 'delivered',
}

export default function OrdersPage() {
  const { orderId } = useParams()
  const navigate = useNavigate()
  const toast = useToast()

  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [cancelling, setCancelling] = useState(false)
  const [reviewOpen, setReviewOpen] = useState(false)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    ordersApi
      .getOrder(orderId)
      .then((data) => {
        if (active) setOrder(data)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load order details.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [orderId])

  const handleCancel = async () => {
    if (!order || cancelling) return
    setCancelling(true)
    try {
      const updated = await ordersApi.cancelOrder(order.id, 'Cancelled by customer')
      setOrder(updated)
      toast.success('Order cancelled')
    } catch (err) {
      toast.error(err.message || 'Could not cancel order')
    } finally {
      setCancelling(false)
    }
  }

  const handleReviewSubmit = async ({ rating, text }) => {
    const firstProductId = order?.items?.[0]?.product_id
    if (!firstProductId) {
      toast.error('No product found on this order to review.')
      return
    }
    try {
      await engagementApi.createReview({
        product_id: firstProductId,
        rating,
        body: text || 'Great order!',
      })
      setReviewOpen(false)
      toast.success('Review submitted!')
    } catch (err) {
      toast.error(err.message || 'Could not submit review')
    }
  }

  const addr = order?.shipping_address || {}
  const firstItem = order?.items?.[0]

  const stageDates = {}
  if (order) {
    const created = order.created_at ? new Date(order.created_at).toLocaleDateString('en-US') : null
    if (created) stageDates.confirmed = created
    for (const h of order.status_history || []) {
      const key = STATUS_TO_STAGE_KEY[h.to_status]
      if (key && h.created_at) stageDates[key] = new Date(h.created_at).toLocaleDateString('en-US')
    }
  }
  const stages = STAGES.map((s) => ({ ...s, date: stageDates[s.key] || null }))

  const mappedOrder = order
    ? {
        id: order.order_number || order.id,
        title: firstItem?.product_name || `Order ${order.order_number}`,
        image: resolveMediaUrl(firstItem?.image_url || ''),
        itemsText: (order.items || [])
          .map((it) => {
            const variant = [it.color, it.size].filter(Boolean).join(' / ')
            return `${it.product_name}${variant ? ` (${variant})` : ''} × ${it.quantity}`
          })
          .join(', '),
        color: firstItem?.color || 'Default',
        size: firstItem?.size || 'One Size',
        qty: firstItem?.quantity || order.item_count,
        price: Number(order.total),
        status: order.status,
        customer: {
          name: [addr.first_name, addr.last_name].filter(Boolean).join(' ') || 'Customer',
          phone: addr.phone || '',
          country: addr.country_name || '',
          city: addr.city || '',
          avatar: defaultAvatar,
          address: [addr.street_address, addr.apartment, addr.city, addr.postal_code].filter(Boolean).join(', '),
        },
        stages,
        currentStage: STATUS_TO_STAGE[order.status] ?? 0,
      }
    : null

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <div className="flex items-center justify-between">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Order Details</h2>
          <Link to="/profile/orders" className="text-[13px] text-[#585C73] hover:text-black">
            ← Back to Orders
          </Link>
        </div>
        <hr className="mb-6 mt-[19px] border-[#ECEDF1]" />

        {loading ? (
          <div className="h-48 animate-pulse rounded-lg bg-black/5" />
        ) : error || !mappedOrder ? (
          <div className="py-10 text-center">
            <p className="text-sm text-red-600">{error || 'Order not found.'}</p>
            <button
              type="button"
              onClick={() => navigate('/profile/orders')}
              className="mt-4 rounded-full bg-black px-5 py-2 text-xs font-medium text-white"
            >
              View All Orders
            </button>
          </div>
        ) : (
          <>
            <OrderSummaryRow order={mappedOrder} />

            <div className="mt-[26px] sm:px-[55px]">
              <ShippingCard customer={mappedOrder.customer} />
              <div className="mt-[18px]">
                <OrderTimeline stages={mappedOrder.stages} currentStage={mappedOrder.currentStage} />
              </div>
            </div>

            <div className="mt-6 flex flex-wrap justify-end gap-4">
              {order.can_cancel && (
                <button
                  type="button"
                  disabled={cancelling}
                  onClick={handleCancel}
                  className="inline-flex h-[44px] w-[148px] cursor-pointer items-center justify-center rounded-full border border-[#E0343B] bg-white text-[15px] text-[#E0343B] transition hover:bg-[#FFF3F3] disabled:opacity-50"
                >
                  {cancelling ? 'Cancelling...' : 'Cancel Order'}
                </button>
              )}
              <Link
                to={`/profile/orders/${order.id}/return`}
                className="inline-flex h-[44px] w-[148px] items-center justify-center rounded-full border border-[#E0343B] bg-white text-[15px] text-[#E0343B] transition hover:bg-[#FFF3F3]"
              >
                Return
              </Link>
              <button
                type="button"
                onClick={() => setReviewOpen(true)}
                className="h-[44px] w-[148px] cursor-pointer rounded-full bg-gradient-to-r from-[#8DE51B] to-[#6BC40E] text-[15px] font-medium text-white transition hover:brightness-95"
              >
                Review
              </button>
            </div>
          </>
        )}
      </ProfileCard>

      <ReviewModal
        isOpen={reviewOpen}
        onClose={() => setReviewOpen(false)}
        sellerName={mappedOrder?.title || 'Product'}
        onSubmit={handleReviewSubmit}
      />
    </ProfileLayout>
  )
}
