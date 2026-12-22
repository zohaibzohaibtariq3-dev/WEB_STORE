import { ArrowLeft, Check } from 'lucide-react'
import { Link } from 'react-router-dom'
import RingedIcon from '../common/RingedIcon'

/**
 * Reusable success state: ringed check icon, title, message and a back link.
 */
export default function SuccessMessage({
  title = 'Successfully',
  message,
  linkTo = '/',
  linkLabel = 'Go to Homepage',
}) {
  return (
    <div className="overflow-x-clip text-center">
      <div className="py-[14px]">
        <RingedIcon innerSize={36}>
          <Check size={17} strokeWidth={2} />
        </RingedIcon>
      </div>

      <h2 className="relative mt-9 text-[30px] font-bold tracking-[-0.02em] text-[#0D0D0D] leading-[1.2]">
        {title}
      </h2>

      {message && (
        <p className="relative mx-auto mt-3 max-w-[330px] text-[14.5px] leading-[1.45] text-[#6B7280]">
          {message}
        </p>
      )}

      <Link
        to={linkTo}
        className="relative mt-[72px] inline-flex items-center gap-2 text-[13.5px] font-medium text-[#1F2937] hover:text-[#000000] transition-colors"
      >
        <ArrowLeft size={15} strokeWidth={1.85} />
        <span>{linkLabel}</span>
      </Link>
    </div>
  )
}
