function Radio({ checked }) {
  return (
    <span
      aria-hidden="true"
      className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-[1.5px] border-black"
    >
      {checked && <span className="h-3.5 w-3.5 rounded-full bg-black" />}
    </span>
  )
}

// Simple text badges for the local + card payment options shown in the design.
function PaymentBadges() {
  return (
    <span className="ml-auto mr-0 flex items-center gap-2.5 sm:mr-6 text-[11px] sm:gap-3" aria-label="bKash, Visa, Mastercard, Nagad">
      <span className="flex items-center gap-0.5 font-semibold text-[#E2136E]">
        <span className="text-[8px]">bKash</span>
        <span className="h-3.5 w-3.5 rounded-[2px] bg-[#E2136E]" />
      </span>
      <span className="text-[14px] font-extrabold italic text-[#1A1F71]">VISA</span>
      <span className="flex">
        <span className="h-5 w-5 rounded-full bg-[#EB001B]" />
        <span className="-ml-2 h-5 w-5 rounded-full bg-[#F79E1B]/90" />
      </span>
      <span className="font-bold text-[#EC1C24]">Nagad</span>
    </span>
  )
}

const methods = [
  { id: 'bank_transfer', label: 'Bank Transfer', badges: true },
  { id: 'cod', label: 'Cash on delivery' },
]

export default function PaymentMethods({ value, onChange }) {
  return (
    <fieldset className="mt-6">
      <legend className="text-[14px] text-black sm:text-[16px]">Choose Payment Method</legend>
      <div className="mt-4 space-y-5 sm:mt-5 sm:space-y-6">
        {methods.map((m) => (
          <label key={m.id} className="flex cursor-pointer items-center gap-4">
            <input
              type="radio"
              name="payment"
              value={m.id}
              checked={value === m.id}
              onChange={() => onChange(m.id)}
              className="peer sr-only"
            />
            <span className="rounded-full peer-focus-visible:ring-2 peer-focus-visible:ring-black/30">
              <Radio checked={value === m.id} />
            </span>
            <span className="text-[14px] text-black sm:text-[16px]">{m.label}</span>
            {m.badges && <PaymentBadges />}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
