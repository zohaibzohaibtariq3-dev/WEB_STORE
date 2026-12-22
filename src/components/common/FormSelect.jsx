import { ChevronDown } from 'lucide-react'

/**
 * Reusable labeled select dropdown matching FormInput styling, with an optional right-side label action.
 */
export default function FormSelect({
  id,
  label,
  labelAction = null,
  value,
  onChange,
  options = [],
  placeholder = 'Select an option',
  error = '',
  required = false,
  className = '',
  ...props
}) {
  return (
    <div className={`w-full ${className}`}>
      {(label || labelAction) && (
        <div className="mb-2 flex items-center justify-between gap-2">
          {label ? (
            <label
              htmlFor={id}
              className="block text-[13.5px] font-semibold text-[#18181B]"
            >
              {label}
            </label>
          ) : (
            <span />
          )}
          {labelAction}
        </div>
      )}

      <div className="relative">
        <select
          id={id}
          value={value}
          onChange={onChange}
          required={required}
          aria-invalid={Boolean(error)}
          className={`h-[48px] w-full appearance-none rounded-[6px] border bg-white px-4 pr-10 text-[14px] transition-colors focus:outline-none cursor-pointer ${
            value ? 'text-[#111111]' : 'text-[#A8A8A8]'
          } ${
            error
              ? 'border-[#EF4444] focus:border-[#EF4444]'
              : 'border-[#EAEAEA] focus:border-[#8CC63E]'
          }`}
          {...props}
        >
          <option value="" disabled>
            {placeholder}
          </option>
          {options.map((opt) => (
            <option key={opt.value} value={opt.value} className="text-[#111111]">
              {opt.label}
            </option>
          ))}
        </select>

        <span className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3.5 text-[#3F3F46]">
          <ChevronDown size={17} strokeWidth={1.75} />
        </span>
      </div>

      {error && (
        <p className="mt-1.5 text-[12px] text-[#EF4444]" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
