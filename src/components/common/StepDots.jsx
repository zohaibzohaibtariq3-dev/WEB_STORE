/**
 * Reusable progress dots. The current step is highlighted in brand green.
 */
export default function StepDots({ total = 4, current = 0, className = '' }) {
  return (
    <div
      className={`flex items-center justify-center gap-3.5 ${className}`}
      role="progressbar"
      aria-valuemin={1}
      aria-valuemax={total}
      aria-valuenow={current + 1}
      aria-label={`Step ${current + 1} of ${total}`}
    >
      {Array.from({ length: total }).map((_, index) => (
        <span
          key={index}
          className={`h-[7px] w-[7px] rounded-full ${
            index === current ? 'bg-[#8CC63E]' : 'bg-[#EDEDED]'
          }`}
        />
      ))}
    </div>
  )
}
