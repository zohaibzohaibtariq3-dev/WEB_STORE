import CardLogo from './CardLogo'
import { brandNames } from '../../data/paymentData'

export default function PaymentCardRow({ card, onRemove }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <div className="min-w-0">
        <div className="flex items-center gap-3">
          <h3 className="truncate text-[16px] font-medium text-[#14151F] sm:text-[18px]">{card.holder}</h3>
          {card.primary ? (
            <span className="rounded-[3px] bg-[#E6F7EC] px-2 py-[3px] text-[9px] font-medium leading-none text-[#23AD28]">
              Primary
            </span>
          ) : card.badge ? (
            <span className="rounded-[3px] bg-[#F0F0F3] px-2 py-[3px] text-[9px] font-medium leading-none text-[#A5A8B8]">
              {card.badge}
            </span>
          ) : null}
        </div>

        <div className="mt-2 flex items-center gap-3">
          <CardLogo brand={card.logo || card.brand} />
          <div className="min-w-0 text-[14px] font-medium leading-[22px] sm:text-[16px]">
            <p className="truncate text-[#14151F]">
              {brandNames[card.brand]} **** {card.last4}
            </p>
            <p className="text-[#868AA0]">Card expires at {card.expiry}</p>
          </div>
        </div>
      </div>

      <button
        type="button"
        onClick={() => onRemove(card)}
        className="h-[30px] w-[72px] shrink-0 cursor-pointer rounded-[4px] bg-[#F0F0F3] text-[12px] font-semibold text-[#868AA0] transition hover:bg-[#E5E5EA] hover:text-[#4B5068]"
      >
        Remove
      </button>
    </div>
  )
}
