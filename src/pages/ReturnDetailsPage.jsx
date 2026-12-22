import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import { returnsApi } from '../api/returnsApi'

const RETURN_STEPS = ['Requested', 'Approved', 'Item\nReceived', 'Refund\nProcessing', 'Refunded']
const STATUS_STEP_MAP = {
  requested: 0,
  pending: 0,
  approved: 1,
  received: 2,
  refunding: 3,
  refunded: 4,
  completed: 4,
}

function Row({ label, value, className = '' }) {
  return (
    <div className={`flex items-center justify-between gap-4 ${className}`}>
      <p className="text-[13px] leading-[16px] text-black">{label}</p>
      <p className="text-right text-[11px] leading-[14px] text-black">{value}</p>
    </div>
  )
}

function ReturnProgress({ steps, current }) {
  return (
    <div className="mx-auto max-w-[690px] overflow-x-auto rounded-[8px] bg-white shadow-[0_2px_14px_rgba(40,50,100,0.14)] [scrollbar-width:none]">
      <div className="relative min-w-[520px] px-0 pb-[14px] pt-[16px]">
        <div className="absolute left-[33px] right-[33px] top-[25px] h-[6px] rounded-full bg-[#E4E8FB]" />
        <div
          className="absolute left-[33px] top-[25px] h-[6px] rounded-full bg-[#7ED321]"
          style={{ width: `calc((100% - 66px) * ${current * 0.25 + 0.05})` }}
        />
        <ol className="relative flex justify-between">
          {steps.map((label, i) => (
            <li key={label} className="flex w-[66px] flex-col items-center">
              <span className={`h-[18px] w-[18px] rounded-full ${i <= current ? 'bg-[#7ED321]' : 'bg-[#E4E8FB]'}`} />
              <span
                className={`mt-[12px] whitespace-pre-line text-center text-[9px] font-medium leading-[12px] ${
                  i === current ? 'text-[#7ED321]' : 'text-black'
                } ${label.includes('\n') ? '' : 'pt-[6px]'}`}
              >
                {label}
              </span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  )
}

export default function ReturnDetailsPage() {
  const { orderId } = useParams()
  const [ret, setRet] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    returnsApi
      .listReturns({ page: 1, page_size: 20 })
      .then((res) => {
        if (!active) return
        const found = (res.items || []).find((r) => String(r.order_id) === String(orderId)) || res.items?.[0] || null
        setRet(found)
      })
      .catch(() => { /* ignore */ })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [orderId])

  const currentStep = STATUS_STEP_MAP[ret?.status] ?? 0

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <div className="flex items-center justify-between">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Return Details</h2>
          <Link to={`/profile/orders/${orderId}`} className="text-[13px] text-[#585C73] hover:text-black">
            ← Back to Order
          </Link>
        </div>
        <hr className="mb-5 mt-[19px] border-[#ECEDF1]" />

        {loading ? (
          <div className="h-44 animate-pulse rounded-lg bg-black/5" />
        ) : !ret ? (
          <div className="py-10 text-center">
            <p className="text-sm text-[#868AA0]">No return request found for this order.</p>
            <Link
              to={`/profile/orders/${orderId}/return`}
              className="mt-4 inline-block rounded-full bg-[#8CC63E] px-6 py-2 text-xs font-semibold text-white"
            >
              Start a Return Request
            </Link>
          </div>
        ) : (
          <>
            <div className="sm:px-[8px]">
              <ReturnProgress steps={RETURN_STEPS} current={currentStep} />
            </div>

            <h3 className="mt-[22px] text-[16px] font-medium capitalize leading-[19px] text-black">
              Return #{ret.return_number} — {ret.status}
            </h3>

            <div className="mt-[20px] space-y-[22px]">
              <Row label="Refund Reason" value={ret.reason} />
              <Row label="Estimated Refund" value={`$${Number(ret.estimated_refund || 0).toFixed(2)}`} />
              <Row
                label="Submitted On"
                value={ret.created_at ? new Date(ret.created_at).toLocaleDateString() : '-'}
              />
            </div>
          </>
        )}
      </ProfileCard>
    </ProfileLayout>
  )
}
