import { PayPalMark } from './CardLogo'
import { formatMoney } from '../../data/paymentData'

export default function TransactionRow({ transaction }) {
  return (
    <div className="flex h-[56px] items-center gap-3 rounded-[8px] bg-white px-4 shadow-[0_1px_8px_rgba(20,21,31,0.08)]">
      <PayPalMark className="h-[26px] w-[26px] shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-[14px] leading-[18px] text-[#14151F]">{transaction.reference}</p>
        <p className="mt-0.5 text-[9px] leading-[12px] text-[#A5A8B8]">{transaction.date}</p>
      </div>
      <span className="shrink-0 text-[14px] font-semibold text-[#14151F]">{formatMoney(transaction.amount)}</span>
    </div>
  )
}
