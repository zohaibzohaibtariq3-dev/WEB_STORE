import { Minus, Plus } from 'lucide-react'

export default function QuantityStepper({ value, onChange, min = 1, max = 99 }) {
  return (
    <div className="flex h-[32px] w-[105px] shrink-0 items-center justify-between rounded-full bg-[#F0F0F0] px-3.5 sm:h-[44px] sm:w-[126px] sm:px-5">
      <button
        type="button"
        aria-label="Decrease quantity"
        disabled={value <= min}
        onClick={() => onChange(value - 1)}
        className="cursor-pointer text-black disabled:cursor-not-allowed"
      >
        <Minus size={18} />
      </button>
      <span className="text-[14px] font-medium text-black" aria-live="polite">{value}</span>
      <button
        type="button"
        aria-label="Increase quantity"
        disabled={value >= max}
        onClick={() => onChange(value + 1)}
        className="cursor-pointer text-black disabled:cursor-not-allowed"
      >
        <Plus size={18} />
      </button>
    </div>
  )
}
