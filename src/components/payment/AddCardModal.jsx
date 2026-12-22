import { useState } from 'react'
import { Check } from 'lucide-react'
import Modal from '../common/Modal'
import CardLogo from './CardLogo'
import {
  detectBrand,
  digitsOnly,
  formatCardNumber,
  formatExpiry,
  isExpiryValid,
  maxCardLength,
} from '../../utils/card'

const empty = { number: '', holder: '', expiry: '', cvv: '' }

const inputClass = (error) =>
  `h-[54px] w-full rounded-[8px] border bg-white px-4 text-[15px] font-medium text-[#14151F] outline-none transition placeholder:text-[#868AA0] sm:text-[16px] ${
    error ? 'border-[#E5252A]' : 'border-[#E3E5EA] focus:border-[#8CC63E]'
  }`

function Error({ children }) {
  return children ? (
    <p className="mt-1 text-[12px] text-[#E5252A]" role="alert">
      {children}
    </p>
  ) : null
}

// The form is mounted only while the popup is open, so it always starts empty and
// card data is dropped as soon as the popup closes.
function AddCardForm({ onAdd }) {
  const [form, setForm] = useState(empty)
  const [primary, setPrimary] = useState(true)
  const [errors, setErrors] = useState({})

  const brand = detectBrand(form.number)

  const set = (name, value) => {
    setForm((f) => ({ ...f, [name]: value }))
    if (errors[name]) setErrors((e) => ({ ...e, [name]: undefined }))
  }

  const submit = (e) => {
    e.preventDefault()
    const found = {}
    const digits = digitsOnly(form.number)
    if (!brand || digits.length !== maxCardLength(brand)) found.number = 'Please enter a valid card number.'
    if (!form.holder.trim()) found.holder = 'Card holder name is required.'
    if (!isExpiryValid(form.expiry)) found.expiry = 'Enter a valid date (MM/YY).'
    if (form.cvv.length !== (brand === 'amex' ? 4 : 3)) found.cvv = 'Enter a valid CVV.'
    setErrors(found)
    if (Object.keys(found).length) return

    // TODO: send the card to the payment gateway / backend (tokenize it there).
    // Only the last 4 digits + expiry are kept on the frontend; the CVV is never stored.
    onAdd({
      holder: form.holder.trim(),
      brand,
      last4: digits.slice(-4),
      expiry: form.expiry,
      primary,
    })
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4 pt-1 sm:space-y-5">
      <div>
        <div className="relative">
          <input
            type="text"
            inputMode="numeric"
            autoComplete="cc-number"
            autoFocus
            aria-label="Card number"
            placeholder="Card Number"
            value={form.number}
            onChange={(e) => set('number', formatCardNumber(e.target.value))}
            className={`${inputClass(errors.number)} pr-24`}
          />
          {brand && (
            <span className="pointer-events-none absolute inset-y-0 right-4 flex items-center">
              <CardLogo brand={brand} className="h-[30px] w-[64px] bg-transparent" />
            </span>
          )}
        </div>
        <Error>{errors.number}</Error>
      </div>

      <div>
        <input
          type="text"
          autoComplete="cc-name"
          aria-label="Card holder name"
          placeholder="Card Holder Name"
          value={form.holder}
          onChange={(e) => set('holder', e.target.value)}
          className={inputClass(errors.holder)}
        />
        <Error>{errors.holder}</Error>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <input
            type="text"
            inputMode="numeric"
            autoComplete="cc-exp"
            aria-label="Expiry date"
            placeholder="Expiry Date"
            value={form.expiry}
            onChange={(e) => set('expiry', formatExpiry(e.target.value))}
            className={inputClass(errors.expiry)}
          />
          <Error>{errors.expiry}</Error>
        </div>
        <div>
          <input
            type="password"
            inputMode="numeric"
            autoComplete="cc-csc"
            aria-label="CVV"
            placeholder="CVV"
            value={form.cvv}
            onChange={(e) => set('cvv', digitsOnly(e.target.value).slice(0, brand === 'amex' ? 4 : 3))}
            className={inputClass(errors.cvv)}
          />
          <Error>{errors.cvv}</Error>
        </div>
      </div>

      <button
        type="button"
        role="checkbox"
        aria-checked={primary}
        onClick={() => setPrimary((p) => !p)}
        className="flex cursor-pointer items-center gap-3 text-[14px] font-medium text-[#8CC63E]"
      >
        <span
          aria-hidden="true"
          className={`flex h-[22px] w-[22px] items-center justify-center rounded-full border-[1.5px] ${
            primary ? 'border-[#8CC63E] bg-[#8CC63E] text-white' : 'border-[#C9CCD6] bg-white text-transparent'
          }`}
        >
          <Check size={13} strokeWidth={3.4} />
        </span>
        Set as Primary Payment Method
      </button>

      <button
        type="submit"
        className="h-[52px] w-full cursor-pointer rounded-[8px] bg-[#8CC63E] text-[18px] font-semibold text-white transition hover:brightness-95"
      >
        Add
      </button>
    </form>
  )
}

export default function AddCardModal({ isOpen, onClose, onAdd }) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add New Card" maxWidthClass="max-w-[600px]">
      <AddCardForm onAdd={onAdd} />
    </Modal>
  )
}
