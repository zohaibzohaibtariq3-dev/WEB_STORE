import { useRef } from 'react'

/**
 * Reusable circular OTP / verification code input group.
 * Supports digit entry, auto-advance, backspace navigation, arrow keys, and paste.
 */
export default function OtpInput({
  length = 4,
  value = '',
  onChange,
  placeholder = '0',
  error = '',
  ariaLabelPrefix = 'Verification digit',
}) {
  const inputRefs = useRef([])
  const digits = Array.from({ length }, (_, index) => value[index] || '')

  const updateAt = (index, nextChar) => {
    const nextDigits = [...digits]
    nextDigits[index] = nextChar
    onChange(nextDigits.join(''))
  }

  const focusIndex = (index) => {
    if (index >= 0 && index < length) {
      inputRefs.current[index]?.focus()
    }
  }

  const handleChange = (index, rawValue) => {
    const cleaned = rawValue.replace(/\D/g, '')
    if (!cleaned) {
      updateAt(index, '')
      return
    }

    if (cleaned.length > 1) {
      const nextDigits = [...digits]
      cleaned
        .slice(0, length - index)
        .split('')
        .forEach((char, offset) => {
          nextDigits[index + offset] = char
        })
      onChange(nextDigits.join(''))
      focusIndex(Math.min(index + cleaned.length, length - 1))
      return
    }

    updateAt(index, cleaned)
    if (index < length - 1) {
      focusIndex(index + 1)
    }
  }

  const handleKeyDown = (index, e) => {
    if (e.key === 'Backspace') {
      if (digits[index]) {
        updateAt(index, '')
      } else if (index > 0) {
        updateAt(index - 1, '')
        focusIndex(index - 1)
      }
      e.preventDefault()
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault()
      focusIndex(index - 1)
    } else if (e.key === 'ArrowRight') {
      e.preventDefault()
      focusIndex(index + 1)
    }
  }

  const handlePaste = (index, e) => {
    e.preventDefault()
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '')
    if (!pasted) return

    const nextDigits = [...digits]
    pasted
      .slice(0, length - index)
      .split('')
      .forEach((char, offset) => {
        nextDigits[index + offset] = char
      })
    onChange(nextDigits.join(''))
    focusIndex(Math.min(index + pasted.length, length - 1))
  }

  return (
    <div>
      <div className="flex items-center justify-center gap-3 sm:gap-5 md:gap-3 lg:gap-5 xl:gap-[44px]">
        {digits.map((digit, index) => (
          <input
            key={index}
            ref={(el) => {
              inputRefs.current[index] = el
            }}
            type="text"
            inputMode="numeric"
            autoComplete={index === 0 ? 'one-time-code' : 'off'}
            maxLength={1}
            value={digit}
            placeholder={placeholder}
            aria-label={`${ariaLabelPrefix} ${index + 1} of ${length}`}
            aria-invalid={Boolean(error)}
            onChange={(e) => handleChange(index, e.target.value)}
            onKeyDown={(e) => handleKeyDown(index, e)}
            onPaste={(e) => handlePaste(index, e)}
            className={`h-[60px] w-[60px] sm:h-[68px] sm:w-[68px] md:h-[60px] md:w-[60px] lg:h-[68px] lg:w-[68px] xl:h-[80px] xl:w-[80px] rounded-full border bg-white text-center text-[26px] sm:text-[30px] md:text-[26px] lg:text-[30px] xl:text-[34px] font-normal text-[#111111] placeholder:text-[#C4C7CE] transition-colors focus:outline-none ${
              error
                ? 'border-[#EF4444] focus:border-[#EF4444]'
                : 'border-[#EAEAEA] focus:border-[#8CC63E]'
            }`}
          />
        ))}
      </div>

      {error && (
        <p className="mt-2.5 text-center text-[12px] text-[#EF4444]" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
