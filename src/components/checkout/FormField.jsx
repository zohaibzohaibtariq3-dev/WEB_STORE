/** Label + grey input used on the checkout form. */
export default function FormField({ id, label, required = false, error, className = '', ...inputProps }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="text-[14px] text-black/40 sm:text-[16px]">
        {label}
        {required && <span className="text-[#FF3333]/60">*</span>}
      </label>
      <input
        id={id}
        name={id}
        required={required}
        aria-invalid={!!error}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`mt-2 h-[50px] w-full rounded-[4px] bg-[#F5F5F5] px-4 text-[16px] text-black outline-none transition focus:ring-2 ${
          error ? 'ring-2 ring-[#FF3333]/60 focus:ring-[#FF3333]/60' : 'focus:ring-[#8CC63E]/60'
        }`}
        {...inputProps}
      />
      {error && (
        <p id={`${id}-error`} className="mt-1.5 text-[13px] text-[#FF3333]">
          {error}
        </p>
      )}
    </div>
  )
}
