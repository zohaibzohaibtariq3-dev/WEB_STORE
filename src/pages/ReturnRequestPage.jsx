import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ChevronRight, Minus, Plus } from 'lucide-react'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import OrderSummaryRow from '../components/orders/OrderSummaryRow'
import ReturnActions from '../components/orders/ReturnActions'
import { ordersApi } from '../api/ordersApi'
import { resolveMediaUrl } from '../api/client'
import { useToast } from '../context/ToastContext'

const REASONS = [
  { code: 'defective', label: 'Damaged / defective item' },
  { code: 'wrong_item', label: 'Wrong item received' },
  { code: 'not_as_described', label: 'Item not as advertised' },
  { code: 'size_issue', label: 'Size issue' },
  { code: 'changed_mind', label: 'Change of mind' },
  { code: 'other', label: 'Other' },
]

function Row({ label, required, children }) {
  return (
    <div className="flex min-h-[21px] items-center justify-between gap-4">
      <p className="text-[13px] leading-[16px] text-black">
        {label}
        {required && <span className="text-[#E00]">*</span>}
      </p>
      {children}
    </div>
  )
}

export default function ReturnRequestPage() {
  const { orderId } = useParams()
  const navigate = useNavigate()
  const toast = useToast()

  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)
  const [qty, setQty] = useState(1)
  const [reason, setReason] = useState(REASONS[0])
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    const onDown = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false)
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [])

  useEffect(() => {
    let active = true
    ordersApi
      .getOrder(orderId)
      .then((data) => {
        if (active) setOrder(data)
      })
      .catch((err) => {
        if (active) toast.error(err.message || 'Unable to load order')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [orderId, toast])

  const firstItem = order?.items?.[0]
  const maxQty = Math.max(1, firstItem?.quantity || 1)
  const unitPrice = Number(firstItem?.unit_price || order?.total || 0)

  const summaryOrder = order
    ? {
        id: order.order_number || order.id,
        title: firstItem?.product_name || `Order ${order.order_number}`,
        image: resolveMediaUrl(firstItem?.image_url || ''),
        color: firstItem?.color || 'Default',
        size: firstItem?.size || 'One Size',
        qty: firstItem?.quantity || 1,
        price: Number(order.total),
      }
    : null

  const handleNext = () => {
    if (!firstItem) {
      toast.error('No returnable item found on this order.')
      return
    }
    sessionStorage.setItem(
      `afriva_return_draft_${orderId}`,
      JSON.stringify({
        order_id: Number(orderId),
        order_item_id: firstItem.id,
        quantity: qty,
        reason: reason.code,
        description: reason.label,
      }),
    )
    navigate(`/profile/orders/${orderId}/return/package`)
  }

  const stepBtn = 'flex h-full w-[22px] cursor-pointer items-center justify-center text-black disabled:cursor-not-allowed disabled:opacity-40'

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Return &amp; Refund</h2>
        <hr className="mb-6 mt-[19px] border-[#ECEDF1]" />

        {loading ? (
          <div className="h-36 animate-pulse rounded-lg bg-black/5" />
        ) : summaryOrder ? (
          <OrderSummaryRow order={summaryOrder} />
        ) : (
          <p className="text-sm text-red-600">Order not found.</p>
        )}

        <div className="mt-[22px] space-y-[20px]">
          <Row label="Adjust Quantity" required>
            <div className="flex h-[21px] w-[71px] items-center justify-between rounded-[3px] border border-[#6E7391] text-[10px]">
              <button type="button" aria-label="Decrease" disabled={qty <= 1} onClick={() => setQty(qty - 1)} className={stepBtn}>
                <Minus size={9} />
              </button>
              <span>{qty}</span>
              <button type="button" aria-label="Increase" disabled={qty >= maxQty} onClick={() => setQty(qty + 1)} className={stepBtn}>
                <Plus size={9} />
              </button>
            </div>
          </Row>

          <Row label="Refund Reason" required>
            <div ref={ref} className="relative">
              <button
                type="button"
                onClick={() => setOpen((v) => !v)}
                aria-haspopup="listbox"
                aria-expanded={open}
                className="flex cursor-pointer items-center gap-1 text-[11px] text-black"
              >
                {reason.label}
                <ChevronRight size={13} className="text-black" />
              </button>
              {open && (
                <ul role="listbox" className="absolute right-0 top-[calc(100%+8px)] z-10 w-[220px] overflow-hidden rounded-[6px] bg-white py-1 shadow-[0_4px_18px_rgba(0,0,0,0.12)]">
                  {REASONS.map((r) => (
                    <li key={r.code}>
                      <button
                        type="button"
                        role="option"
                        aria-selected={r.code === reason.code}
                        onClick={() => {
                          setReason(r)
                          setOpen(false)
                        }}
                        className="block w-full cursor-pointer px-4 py-2 text-left text-[12px] hover:bg-[#F4FCE8]"
                      >
                        {r.label}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </Row>

          <Row label="Refund to" required>
            <span className="text-[11px] text-black">Original Payment Method</span>
          </Row>

          <div className="flex items-center justify-between gap-4">
            <p className="text-[13px] font-medium leading-[16px] text-black">Estimated Refund</p>
            <p className="text-[18px] font-medium leading-[22px] text-black">${(unitPrice * qty).toFixed(2)}</p>
          </div>
        </div>

        <ReturnActions
          className="mt-10"
          backTo={`/profile/orders/${orderId}`}
          nextLabel="Next"
          onNext={handleNext}
        />
      </ProfileCard>
    </ProfileLayout>
  )
}
