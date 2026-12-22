import { useMemo, useState } from 'react'
import { AVAILABLE_COUNTRIES } from '../../data/verificationData'
import Modal from '../common/Modal'
import SearchBar from '../common/SearchBar'

function CountryFlag({ stripes, orientation }) {
  const isVertical = orientation === 'vertical'
  return (
    <span
      aria-hidden="true"
      className={`inline-flex h-[20px] w-[28px] shrink-0 overflow-hidden rounded-[4px] border border-[#E5E7EB]/70 ${
        isVertical ? 'flex-row' : 'flex-col'
      }`}
    >
      {stripes.map((color, idx) => (
        <span
          key={idx}
          className="flex-1"
          style={{ backgroundColor: color }}
        />
      ))}
    </span>
  )
}

/**
 * Searchable modal listing countries supported for Afriva identity verification.
 */
export default function AvailableCountriesModal({
  isOpen,
  onClose,
  selectedCountryCode = '',
  onSelectCountry,
  countries = AVAILABLE_COUNTRIES,
}) {
  const [query, setQuery] = useState('')

  const filteredCountries = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    if (!normalized) return countries
    return countries.filter((country) =>
      country.name.toLowerCase().includes(normalized),
    )
  }, [countries, query])

  const handleClose = () => {
    setQuery('')
    onClose()
  }

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Available Countries">
      <SearchBar
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search Country"
        ariaLabel="Search Country"
      />

      <ul className="mt-4 max-h-[340px] space-y-1 overflow-y-auto pr-1">
        {filteredCountries.length > 0 ? (
          filteredCountries.map((country) => {
            const isSelected = country.code === selectedCountryCode
            return (
              <li key={country.code}>
                <button
                  type="button"
                  onClick={() => {
                    if (onSelectCountry) onSelectCountry(country.code)
                    handleClose()
                  }}
                  className={`flex w-full items-center gap-3.5 rounded-[8px] px-2 py-2.5 text-left transition-colors cursor-pointer ${
                    isSelected
                      ? 'bg-[#F4F9EC] text-[#111111] font-medium'
                      : 'text-[#27272A] hover:bg-[#F9FAFB]'
                  }`}
                >
                  <CountryFlag
                    stripes={country.stripes}
                    orientation={country.orientation}
                  />
                  <span className="text-[15px] leading-snug">{country.name}</span>
                </button>
              </li>
            )
          })
        ) : (
          <li className="py-6 text-center text-[14px] text-[#71717A]">
            No matching countries found.
          </li>
        )}
      </ul>
    </Modal>
  )
}
