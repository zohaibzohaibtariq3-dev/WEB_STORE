import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import TransactionRow from '../components/payment/TransactionRow'
import { accountApi } from '../api/accountApi'

export default function TransactionHistoryPage() {
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    accountApi
      .listMyPayments({ page: 1, page_size: 25 })
      .then((res) => {
        if (!active) return
        const items = (res.items || []).map((p) => ({
          id: p.id,
          title: `Payment #${p.reference || p.id} (${p.method_code})`,
          date: new Date(p.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
          amount: `$${Number(p.amount).toFixed(2)}`,
          status: p.status,
        }))
        setTransactions(items)
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load transaction history.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [])

  return (
    <ProfileLayout>
      <ProfileCard className="pb-10 sm:pt-[26px]">
        <div className="flex items-center justify-between">
          <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Transaction History</h2>
          <Link to="/profile/payment-methods" className="text-[13px] text-[#585C73] hover:text-black">
            ← Back
          </Link>
        </div>
        <hr className="mb-5 mt-[19px] border-[#ECEDF1]" />

        {error && (
          <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </p>
        )}

        {loading ? (
          <div className="space-y-3">
            {[0, 1, 2].map((i) => (
              <div key={i} className="h-14 animate-pulse rounded-lg bg-black/5" />
            ))}
          </div>
        ) : transactions.length === 0 ? (
          <p className="py-12 text-center text-[15px] text-[#868AA0]">No payment transactions yet.</p>
        ) : (
          <ul className="space-y-4">
            {transactions.map((t) => (
              <li key={t.id}>
                <TransactionRow transaction={t} />
              </li>
            ))}
          </ul>
        )}
      </ProfileCard>
    </ProfileLayout>
  )
}
