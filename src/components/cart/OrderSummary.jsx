import { useState } from 'react'
import { ArrowRight, Tag } from 'lucide-react'

function Row({ label, value, valueClass = 'text-black' }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-[16px] text-black/60 sm:text-[20px]">{label}</span>
      <span className={`text-[16px] font-bold sm:text-[20px] ${valueClass}`}>{value}</span>
    </div>
  )
}

export default function OrderSummary({
  summary,
  onApplyPromo,
  onCheckout,
  ctaLabel = 'Go to Checkout',
  ctaType = 'button',
  ctaForm,
  ctaDisabled = false,
  children,
}) {
  const [code, setCode] = useState('')
  const [applying, setApplying] = useState(false)
  const [message, setMessage] = useState(null)

  const apply = async () => {
    const trimmed = code.trim().toUpperCase()
    if (!trimmed) return setMessage({ ok: false, text: 'Please enter a promo code.' })
    setApplying(true)
    try {
      const ok = await onApplyPromo(trimmed)
      if (ok) {
        setMessage({ ok: true, text: `Promo code ${trimmed} applied.` })
        setCode('')
      } else {
        setMessage({ ok: false, text: 'This promo code is not valid.' })
      }
    } catch (err) {
      setMessage({ ok: false, text: err.message || 'This promo code is not valid.' })
    } finally {
      setApplying(false)
    }
  }

  return (
    <aside className="rounded-[20px] border border-black/10 bg-white px-5 py-5 sm:px-6">
      <h2 className="text-[20px] font-bold text-black sm:text-[24px]">Order Summary</h2>

      <div className="mt-4 space-y-4 sm:mt-6 sm:space-y-5">
        <Row label="Subtotal" value={`$${Number(summary.subtotal || 0).toFixed(2).replace(/\.00$/, '')}`} />
        {Number(summary.discount || 0) > 0 && (
          <Row
            label={summary.discountRate ? `Discount (-${Math.round(summary.discountRate * 100)}%)` : 'Discount'}
            value={`-$${Number(summary.discount).toFixed(2).replace(/\.00$/, '')}`}
            valueClass="text-[#FF3333]"
          />
        )}
        {summary.promo && (
          <Row
            label={`Promo (${summary.promo})`}
            value={`-$${Number(summary.promoDiscount || 0).toFixed(2).replace(/\.00$/, '')}`}
            valueClass="text-[#FF3333]"
          />
        )}
        <Row label="Delivery Fee" value={`$${Number(summary.delivery || 0).toFixed(2).replace(/\.00$/, '')}`} />
      </div>

      <hr className="my-5 border-black/10" />

      <div className="flex items-center justify-between">
        <span className="text-[16px] text-black sm:text-[20px]">Total</span>
        <span className="text-[20px] font-bold text-black sm:text-[24px]">
          ${Number(summary.total || 0).toFixed(2).replace(/\.00$/, '')}
        </span>
      </div>

      {onApplyPromo && (
        <form
          onSubmit={(e) => {
            e.preventDefault()
            apply()
          }}
          className="mt-5 flex gap-3"
        >
          <label className="flex h-[48px] min-w-0 flex-1 items-center gap-3 rounded-full bg-[#F0F0F0] px-4">
            <Tag size={20} className="shrink-0 text-black/40" />
            <input
              type="text"
              value={code}
              onChange={(e) => {
                setCode(e.target.value)
                setMessage(null)
              }}
              placeholder="Add promo code"
              aria-label="Promo code"
              className="w-full min-w-0 bg-transparent text-[14px] text-black outline-none placeholder:text-black/40 sm:text-[16px]"
            />
          </label>
          <button
            type="submit"
            disabled={applying}
            className="h-[48px] w-[88px] shrink-0 cursor-pointer rounded-full bg-black text-[14px] font-medium text-white transition hover:bg-black/80 disabled:opacity-60 sm:w-[119px] sm:text-[16px]"
          >
            {applying ? '...' : 'Apply'}
          </button>
        </form>
      )}
      {message && (
        <p className={`mt-2 px-2 text-[13px] ${message.ok ? 'text-[#4E8A12]' : 'text-[#FF3333]'}`} role="status">
          {message.text}
        </p>
      )}

      {children}

      <button
        type={ctaType}
        form={ctaForm}
        onClick={onCheckout}
        disabled={ctaDisabled}
        className="mt-5 flex h-[54px] w-full cursor-pointer items-center justify-center gap-3 rounded-full bg-[#8CC63E] text-[14px] font-medium text-white transition hover:brightness-95 disabled:cursor-wait disabled:opacity-70 sm:h-[60px] sm:text-[16px]"
      >
        {ctaLabel}
        <ArrowRight size={22} />
      </button>
    </aside>
  )
}
