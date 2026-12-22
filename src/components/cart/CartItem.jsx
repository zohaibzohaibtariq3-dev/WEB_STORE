import { Link } from 'react-router-dom'
import QuantityStepper from './QuantityStepper'

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 sm:h-6 sm:w-6" fill="currentColor" aria-hidden="true">
      <path d="M9 2.5a1 1 0 0 0-1 1V5H4.5a1 1 0 1 0 0 2H5v12a3 3 0 0 0 3 3h8a3 3 0 0 0 3-3V7h.5a1 1 0 1 0 0-2H16V3.5a1 1 0 0 0-1-1H9Zm1 2.5V4.5h4V5h-4Zm-.5 5a.75.75 0 0 1 .75.75v6.5a.75.75 0 0 1-1.5 0v-6.5A.75.75 0 0 1 9.5 10Zm5 0a.75.75 0 0 1 .75.75v6.5a.75.75 0 0 1-1.5 0v-6.5a.75.75 0 0 1 .75-.75Z" />
    </svg>
  )
}

export default function CartItem({ item, onQtyChange, onRemove }) {
  return (
    <article className="flex gap-3 sm:gap-4">
      <Link
        to={`/product/${item.productId}`}
        className="h-[92px] w-[92px] shrink-0 overflow-hidden rounded-lg bg-[#F0EEED] sm:h-[124px] sm:w-[124px]"
      >
        <img src={item.image} alt={item.name} className="h-full w-full object-cover" />
      </Link>

      <div className="flex min-w-0 flex-1 flex-col justify-between">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h3 className="truncate text-[16px] font-bold leading-tight text-black sm:text-[20px]">
              <Link to={`/product/${item.productId}`} className="hover:underline">{item.name}</Link>
            </h3>
            <p className="mt-1 text-[12px] text-black sm:mt-1.5 sm:text-[14px]">
              Size: <span className="text-black/60">{item.size}</span>
            </p>
            <p className="mt-0.5 text-[12px] text-black sm:text-[14px]">
              Color: <span className="text-black/60">{item.color}</span>
            </p>
          </div>
          <button
            type="button"
            onClick={onRemove}
            aria-label={`Remove ${item.name} from cart`}
            className="shrink-0 cursor-pointer text-[#FF3333] transition hover:opacity-70"
          >
            <TrashIcon />
          </button>
        </div>

        <div className="mt-2 flex items-end justify-between gap-2">
          <p className="text-[20px] font-bold leading-none text-black sm:text-[24px]">${item.price * item.qty}</p>
          <QuantityStepper value={item.qty} onChange={onQtyChange} />
        </div>
      </div>
    </article>
  )
}
