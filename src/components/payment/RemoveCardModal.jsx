import { X } from 'lucide-react'
import Modal from '../common/Modal'
import CardLogo from './CardLogo'
import { brandNames } from '../../data/paymentData'

export default function RemoveCardModal({ card, onClose, onConfirm }) {
  return (
    <Modal isOpen={!!card} onClose={onClose} title="Remove Payment Method" maxWidthClass="max-w-[440px]">
      {card && (
        <div>
          <span
            aria-hidden="true"
            className="mx-auto mt-6 flex h-[112px] w-[112px] items-center justify-center rounded-full bg-[#EF4136] text-white"
          >
            <X size={60} strokeWidth={3.2} />
          </span>

          <p className="mt-8 text-center text-[14px] font-medium text-[#868AA0] sm:text-[16px]">
            Are you sure you want to remove this card?
          </p>

          <div className="mx-auto mt-5 flex w-fit items-center gap-3">
            <CardLogo brand={card.logo || card.brand} />
            <div className="text-[14px] font-medium leading-[20px]">
              <p className="text-[#14151F]">
                {brandNames[card.brand]} **** **** **** {card.last4}
              </p>
              <p className="text-[#868AA0]">{card.holder}</p>
            </div>
          </div>

          <div className="mt-8 grid grid-cols-2 gap-4">
            <button
              type="button"
              onClick={onClose}
              className="h-[48px] cursor-pointer rounded-[6px] bg-[#F0F0F3] text-[15px] font-medium text-[#868AA0] transition hover:bg-[#E5E5EA]"
            >
              No
            </button>
            <button
              type="button"
              onClick={() => onConfirm(card)}
              className="h-[48px] cursor-pointer rounded-[6px] bg-[#EF4136] text-[15px] font-medium text-white transition hover:bg-[#D9362C]"
            >
              Yes
            </button>
          </div>
        </div>
      )}
    </Modal>
  )
}
