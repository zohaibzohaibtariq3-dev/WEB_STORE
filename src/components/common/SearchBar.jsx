import { Search } from 'lucide-react'

/**
 * Reusable search input with leading search icon.
 */
export default function SearchBar({
  value,
  onChange,
  placeholder = 'Search...',
  ariaLabel = 'Search',
  className = '',
  ...props
}) {
  return (
    <div className={`relative w-full ${className}`}>
      <span className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5 text-[#A1A1AA]">
        <Search size={16} strokeWidth={1.85} />
      </span>
      <input
        type="search"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        aria-label={ariaLabel}
        className="h-[44px] w-full rounded-[8px] border border-[#EAEAEA] bg-white pl-10 pr-4 text-[14px] text-[#111111] placeholder:text-[#A1A1AA] transition-colors focus:border-[#8CC63E] focus:outline-none"
        {...props}
      />
    </div>
  )
}
