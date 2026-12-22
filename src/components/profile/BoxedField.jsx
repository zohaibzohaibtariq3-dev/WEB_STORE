/** Small bordered input with the label inside the box (Your Full Name / Phone Number). */
export default function BoxedField({ id, label, error, ...inputProps }) {
  return (
    <div>
      <label
        htmlFor={id}
        className={`block rounded-[4px] border bg-white px-3.5 pb-1.5 pt-2 transition focus-within:border-[#8CC63E] ${
          error ? 'border-[#E5252A]' : 'border-[#E3E5EA]'
        }`}
      >
        <span className="block text-[10px] leading-tight text-[#868AA0]">{label}</span>
        <input
          id={id}
          name={id}
          aria-invalid={!!error}
          className="mt-0.5 w-full bg-transparent text-[14px] font-medium text-[#14151F] outline-none placeholder:text-[#14151F]/40"
          {...inputProps}
        />
      </label>
      {error && <p className="mt-1 text-[12px] text-[#E5252A]">{error}</p>}
    </div>
  )
}
