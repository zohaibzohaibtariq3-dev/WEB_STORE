import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import PaymentCardRow from '../components/payment/PaymentCardRow'
import TransactionRow from '../components/payment/TransactionRow'
import AddCardModal from '../components/payment/AddCardModal'
import RemoveCardModal from '../components/payment/RemoveCardModal'
import { accountApi } from '../api/accountApi'
import { ordersApi } from '../api/ordersApi'
import { useToast } from '../context/ToastContext'

const CARDS_KEY = 'afriva_saved_cards'

export default function PaymentMethodsPage() {
  const toast = useToast()
  const [cards, setCards] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(CARDS_KEY))
      return Array.isArray(saved) ? saved : []
    } catch {
      return []
    }
  })
  const [supportedMethods, setSupportedMethods] = useState([])
  const [transactions, setTransactions] = useState([])
  const [addOpen, setAddOpen] = useState(false)
  const [removing, setRemoving] = useState(null)

  const closeAdd = useCallback(() => setAddOpen(false), [])
  const closeRemove = useCallback(() => setRemoving(null), [])

  useEffect(() => {
    try {
      localStorage.setItem(CARDS_KEY, JSON.stringify(cards))
    } catch {
      /* ignore */
    }
  }, [cards])

  useEffect(() => {
    let active = true
    Promise.all([
      ordersApi.getPaymentMethods().catch(() => []),
      accountApi.listMyPayments({ page: 1, page_size: 4 }).catch(() => ({ items: [] })),
    ]).then(([methods, payRes]) => {
      if (!active) return
      setSupportedMethods(methods || [])
      setTransactions(
        (payRes?.items || []).map((p) => ({
          id: p.id,
          title: `Payment #${p.reference || p.id} (${p.method_code})`,
          date: new Date(p.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
          amount: `$${Number(p.amount).toFixed(2)}`,
          status: p.status,
        })),
      )
    })
    return () => { active = false }
  }, [])

  const addCard = (card) => {
    setCards((list) => {
      const base = card.primary ? list.map((c) => ({ ...c, primary: false, badge: undefined })) : list
      return [...base, { ...card, id: `c${Date.now()}` }]
    })
    setAddOpen(false)
    toast.success('Payment method saved locally')
  }

  const removeCard = (card) => {
    setCards((list) => {
      const rest = list.filter((c) => c.id !== card.id)
      if (card.primary && rest.length) rest[0] = { ...rest[0], primary: true, badge: undefined }
      return rest
    })
    setRemoving(null)
    toast.success('Payment method removed')
  }

  return (
    <ProfileLayout>
      <ProfileCard className="pb-10 sm:pt-[26px]">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Payment Methods</h2>
          <button
            type="button"
            onClick={() => setAddOpen(true)}
            className="h-[44px] shrink-0 cursor-pointer rounded-full bg-[#8CC63E] px-5 text-[13px] font-semibold text-white transition hover:brightness-95 sm:w-[175px] sm:px-0"
          >
            New Payment Method
          </button>
        </div>
        <hr className="mt-[19px] border-[#ECEDF1]" />

        {supportedMethods.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {supportedMethods.map((m) => (
              <span key={m.code} className="rounded-full border border-black/10 bg-[#F9FAFB] px-3 py-1 text-[12px] text-[#4B5068]">
                {m.name}
              </span>
            ))}
          </div>
        )}

        {cards.length ? (
          <ul className="space-y-8 py-8 sm:space-y-10 sm:px-[15px] sm:py-10">
            {cards.map((card) => (
              <li key={card.id}>
                <PaymentCardRow card={card} onRemove={setRemoving} />
              </li>
            ))}
          </ul>
        ) : (
          <p className="py-12 text-center text-[15px] text-[#868AA0]">No saved cards yet.</p>
        )}

        <hr className="border-[#ECEDF1]" />

        <div className="mt-5 flex items-center justify-between">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Transaction History</h2>
          <Link
            to="/profile/payment-methods/transactions"
            className="text-[14px] font-medium text-[#868AA0] transition hover:text-black sm:pr-[15px]"
          >
            View All
          </Link>
        </div>

        {transactions.length === 0 ? (
          <p className="py-8 text-center text-[14px] text-[#868AA0]">No transactions recorded yet.</p>
        ) : (
          <ul className="mt-5 space-y-4 pb-6">
            {transactions.map((t) => (
              <li key={t.id}>
                <TransactionRow transaction={t} />
              </li>
            ))}
          </ul>
        )}
      </ProfileCard>

      <AddCardModal isOpen={addOpen} onClose={closeAdd} onAdd={addCard} />
      <RemoveCardModal card={removing} onClose={closeRemove} onConfirm={removeCard} />
    </ProfileLayout>
  )
}
