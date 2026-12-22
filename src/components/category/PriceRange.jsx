/** Two-thumb price slider. value = [min, max]. */
export default function PriceRange({ min, max, value, onChange, step = 5 }) {
  const [low, high] = value
  const pct = (v) => ((v - min) / (max - min)) * 100

  const thumb =
    'pointer-events-none absolute inset-0 h-5 w-full appearance-none bg-transparent outline-none ' +
    '[&::-webkit-slider-thumb]:pointer-events-auto [&::-webkit-slider-thumb]:h-5 [&::-webkit-slider-thumb]:w-5 ' +
    '[&::-webkit-slider-thumb]:cursor-pointer [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:rounded-full ' +
    '[&::-webkit-slider-thumb]:bg-black [&::-moz-range-thumb]:pointer-events-auto [&::-moz-range-thumb]:h-5 ' +
    '[&::-moz-range-thumb]:w-5 [&::-moz-range-thumb]:cursor-pointer [&::-moz-range-thumb]:rounded-full ' +
    '[&::-moz-range-thumb]:border-0 [&::-moz-range-thumb]:bg-black focus-visible:[&::-webkit-slider-thumb]:ring-4 ' +
    'focus-visible:[&::-webkit-slider-thumb]:ring-black/20'

  return (
    <div className="px-2.5">
      <div className="relative h-5">
        {/* track */}
        <div className="absolute left-0 right-0 top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-[#F0F0F0]" />
        <div
          className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-black"
          style={{ left: `${pct(low)}%`, right: `${100 - pct(high)}%` }}
        />
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={low}
          aria-label="Minimum price"
          onChange={(e) => onChange([Math.min(Number(e.target.value), high - step), high])}
          className={thumb}
        />
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={high}
          aria-label="Maximum price"
          onChange={(e) => onChange([low, Math.max(Number(e.target.value), low + step)])}
          className={thumb}
        />
      </div>
      <div className="relative mt-1.5 h-5 text-[14px] font-medium text-black">
        <span className="absolute -translate-x-1/2" style={{ left: `${pct(low)}%` }}>${low}</span>
        <span className="absolute -translate-x-1/2" style={{ left: `${pct(high)}%` }}>${high}</span>
      </div>
    </div>
  )
}
