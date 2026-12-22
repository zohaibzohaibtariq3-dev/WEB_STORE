import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import OrderSummaryRow from '../components/orders/OrderSummaryRow'
import ReturnActions from '../components/orders/ReturnActions'
import { ordersApi } from '../api/ordersApi'
import { resolveMediaUrl } from '../api/client'

function BagCheckIcon() {
  return (
    <svg viewBox="0 0 28 32" className="h-[32px] w-[28px] shrink-0" aria-hidden="true">
      <path d="M9 9V7.5a5 5 0 0 1 10 0V9" fill="none" stroke="#1B2250" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M2.2 10.4A2 2 0 0 1 4.2 9h19.6a2 2 0 0 1 2 1.4l1.4 16.4A3.4 3.4 0 0 1 23.8 30.4H4.2a3.4 3.4 0 0 1-3.4-3.6L2.2 10.4Z" fill="#1B2250" />
      <path d="m9.4 19.6 3.6 3.6 6-6.4" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

/** Return step 1: pick a service. */
export default function ReturnServicePage() {
  const { orderId } = useParams()
  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    if (!orderId) {
      setLoading(false)
      return () => { active = false }
    }
    ordersApi
      .getOrder(orderId)
      .then((data) => {
        if (active) setOrder(data)
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [orderId])

  const firstItem = order?.items?.[0]
  const summaryOrder = order
    ? {
        id: order.order_number || order.id,
        title: firstItem?.product_name || `Order ${order.order_number}`,
        image: resolveMediaUrl(firstItem?.image_url || ''),
        color: firstItem?.color || 'Default',
        size: firstItem?.size || 'One Size',
        qty: firstItem?.quantity || 1,
        price: Number(order.total || 0),
      }
    : null

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Return &amp; Refund</h2>
        <hr className="mb-6 mt-[19px] border-[#ECEDF1]" />

        {loading ? (
          <div className="h-20 animate-pulse rounded-lg bg-black/5" />
        ) : summaryOrder ? (
          <OrderSummaryRow order={summaryOrder} />
        ) : (
          <p className="text-sm text-black/60">Order #{orderId}</p>
        )}

        <p className="mt-[22px] text-[16px] font-medium leading-[19px] text-black sm:text-[18px]">Select a service:</p>

        <button
          type="button"
          aria-pressed="true"
          className="mt-[18px] block w-full rounded-[6px] border border-[#8CD21B] bg-white px-4 pb-4 pt-[26px] text-left sm:px-[25px]"
        >
          <div className="flex items-center gap-4">
            <BagCheckIcon />
            <p className="max-w-[260px] text-[16px] font-medium leading-[20px] text-[#1B2250]">
              I have a problem with the item received
            </p>
          </div>
          <span className="mt-[10px] inline-block rounded-[3px] bg-[#F1FADF] px-[6px] py-[2px] text-[14px] leading-[18px] text-[#7ACB0F]">
            Free shipping fee
          </span>
          <p className="mt-[12px] text-[10px] leading-[15px] text-[#2B2E42]">
            Select this if you received a damaged/defective item, wrong item, an item not as advertised, missing
            accessories/freebies, counterfeit item or a change of mind (if applicable).
          </p>
        </button>

        <ReturnActions
          className="mt-5"
          backTo={`/profile/orders/${orderId}`}
          nextTo={`/profile/orders/${orderId}/return`}
        />
      </ProfileCard>
    </ProfileLayout>
  )
}

