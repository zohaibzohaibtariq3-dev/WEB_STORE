import { Link } from 'react-router-dom'

/** Back (outline) + Next (green) pill buttons used at the bottom of the return steps. */
export default function ReturnActions({ backTo, onNext, nextTo, nextLabel = 'Next', disabled = false, className = '' }) {
  const next =
    'inline-flex h-[48px] w-[156px] cursor-pointer items-center justify-center rounded-full bg-gradient-to-r from-[#8DE51B] to-[#6BC40E] text-[15px] font-medium text-white transition hover:brightness-95'
  return (
    <div className={`flex justify-end gap-4 ${className}`}>
      <Link
        to={backTo}
        className="inline-flex h-[48px] w-[156px] items-center justify-center rounded-full border border-[#6E7391] bg-white text-[15px] text-[#6E7391] transition hover:bg-[#F6F7FB]"
      >
        Back
      </Link>
      {nextTo ? (
        <Link to={nextTo} className={next}>
          {nextLabel}
        </Link>
      ) : (
        <button type="button" onClick={onNext} disabled={disabled} className={`${next} disabled:cursor-not-allowed disabled:opacity-60`}>
          {nextLabel}
        </button>
      )}
    </div>
  )
}
