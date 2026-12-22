import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'

/**
 * Reusable labeled input field with optional password visibility toggle and validation error.
 */
export default function FormInput({
  id,
  label,
  type = 'text',
  value,
  onChange,
  placeholder = '',
  autoComplete,
  error = '',
  required = false,
  className = '',
  ...props
}) {
  const [showPassword, setShowPassword] = useState(false)
  const isPasswordField = type === 'password'
  const resolvedType = isPasswordField && showPassword ? 'text' : type

  return (
    <div className={`w-full ${className}`}>
      {label && (
        <label
          htmlFor={id}
          className="mb-2 block text-[13.5px] font-semibold text-[#18181B]"
        >
          {label}
        </label>
      )}

      <div className="relative">
        <input
          id={id}
          type={resolvedType}
          value={value}
          onChange={onChange}
          placeholder={placeholder}
          autoComplete={autoComplete}
          required={required}
          aria-invalid={Boolean(error)}
          className={`h-[48px] w-full rounded-[6px] border bg-white px-4 text-[14px] text-[#111111] placeholder:text-[#A8A8A8] transition-colors focus:outline-none ${
            isPasswordField ? 'pr-11' : ''
          } ${
            error
              ? 'border-[#EF4444] focus:border-[#EF4444]'
              : 'border-[#EAEAEA] focus:border-[#8CC63E]'
          }`}
          {...props}
        />

        {isPasswordField && (
          <button
            type="button"
            onClick={() => setShowPassword((prev) => !prev)}
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            className="absolute inset-y-0 right-0 flex items-center pr-3.5 text-[#A1A1AA] hover:text-[#71717A] transition-colors cursor-pointer"
          >
            {showPassword ? (
              <Eye size={17} strokeWidth={1.75} />
            ) : (
              <EyeOff size={17} strokeWidth={1.75} />
            )}
          </button>
        )}
      </div>

      {error && (
        <p className="mt-1.5 text-[12px] text-[#EF4444]" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
