const DEFAULT_RINGS = [
  { size: 104, border: 'border-[#E4E4E4]' },
  { size: 176, border: 'border-[#EBEBEB]' },
  { size: 256, border: 'border-[#F1F1F1]' },
  { size: 344, border: 'border-[#F5F5F5]' },
  { size: 440, border: 'border-[#F9F9F9]' },
]

// Larger, softer preset used on the Forgot password flow (key / mail icons).
export const LARGE_RINGS = [
  { size: 112, border: 'border-[#E8E8E8]' },
  { size: 184, border: 'border-[#EEEEEE]' },
  { size: 264, border: 'border-[#F3F3F3]' },
  { size: 368, border: 'border-[#F7F7F7]' },
  { size: 480, border: 'border-[#FAFAFA]' },
]
export const LARGE_INNER_CLASS =
  'border border-[#EDEDED] bg-white text-[#1F2937] shadow-[0_2px_10px_rgba(16,24,40,0.06)]'

/**
 * Reusable icon inside a small circle surrounded by faint concentric rings.
 * Used on success / forgot-password style screens.
 */
export default function RingedIcon({
  children,
  rings = DEFAULT_RINGS,
  innerSize = 36,
  innerClassName = 'border border-[#1A1A1A] bg-white text-[#1A1A1A]',
  className = '',
}) {
  return (
    <div
      className={`relative mx-auto flex items-center justify-center ${className}`}
      style={{ width: innerSize, height: innerSize }}
    >
      {rings.map((ring) => (
        <span
          key={ring.size}
          aria-hidden="true"
          style={{ width: ring.size, height: ring.size }}
          className={`pointer-events-none absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border ${ring.border}`}
        />
      ))}

      <span
        style={{ width: innerSize, height: innerSize }}
        className={`relative flex items-center justify-center rounded-full ${innerClassName}`}
      >
        {children}
      </span>
    </div>
  )
}