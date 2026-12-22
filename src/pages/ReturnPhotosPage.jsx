import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Plus } from 'lucide-react'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import ReturnActions from '../components/orders/ReturnActions'
import { returnsApi } from '../api/returnsApi'
import { useToast } from '../context/ToastContext'

function PhotoIcon() {
  return (
    <svg viewBox="0 0 56 56" className="h-[56px] w-[56px]" aria-hidden="true">
      <defs>
        <linearGradient id="ph-a" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#8DE51B" />
          <stop offset="1" stopColor="#4DAF0C" />
        </linearGradient>
      </defs>
      <rect x="2" y="4" width="38" height="38" rx="10" fill="url(#ph-a)" transform="rotate(-8 21 23)" />
      <rect x="14" y="12" width="40" height="40" rx="11" fill="#CFF3A6" opacity="0.9" />
      <circle cx="34" cy="28" r="6" fill="#6BC40E" />
      <path d="M18 46c3-7 9-10 16-10s14 3 16 10v1H18v-1Z" fill="#6BC40E" opacity="0.85" />
    </svg>
  )
}

export default function ReturnPhotosPage() {
  const { orderId } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const inputRef = useRef(null)
  const [photos, setPhotos] = useState([])
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => () => photos.forEach((p) => URL.revokeObjectURL(p.url)), []) // eslint-disable-line

  const onPick = (e) => {
    const added = Array.from(e.target.files || []).map((f) => ({
      key: `${f.name}-${f.lastModified}-${Math.random()}`,
      url: URL.createObjectURL(f),
      file: f,
    }))
    setPhotos((prev) => [...prev, ...added])
    e.target.value = ''
  }

  const open = () => inputRef.current?.click()
  const hasPhotos = photos.length > 0

  async function handleSubmit() {
    if (submitting) return
    const rawDraft = sessionStorage.getItem(`afriva_return_draft_${orderId}`)
    if (!rawDraft) {
      toast.error('Please complete the return request details first.')
      navigate(`/profile/orders/${orderId}/return`)
      return
    }
    const draft = JSON.parse(rawDraft)
    setSubmitting(true)
    try {
      const created = await returnsApi.createReturn({
        order_id: draft.order_id,
        reason: draft.reason,
        description: draft.description,
        items: [{ order_item_id: draft.order_item_id, quantity: draft.quantity }],
      })
      if (photos.length > 0 && created?.id) {
        await returnsApi.uploadReturnImages(
          created.id,
          photos.map((p) => p.file),
        )
      }
      sessionStorage.removeItem(`afriva_return_draft_${orderId}`)
      toast.success('Return request submitted!')
      navigate(`/profile/orders/${orderId}/return/details`)
    } catch (err) {
      toast.error(err.message || 'Could not submit return request.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ProfileLayout>
      <ProfileCard className="pb-8 sm:px-6 sm:pt-[26px]">
        <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Return &amp; Refund</h2>
        <hr className="mb-5 mt-[19px] border-[#ECEDF1]" />

        <input ref={inputRef} type="file" accept="image/*" multiple className="hidden" onChange={onPick} />

        {hasPhotos ? (
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={open}
              aria-label="Add photo"
              className="flex h-[40px] w-[40px] cursor-pointer items-center justify-center rounded-full border-2 border-[#7ED321] text-[#7ED321] transition hover:bg-[#F4FCE8]"
            >
              <Plus size={26} strokeWidth={1.6} />
            </button>
            {photos.map((p) => (
              <img key={p.key} src={p.url} alt="Uploaded" className="h-[60px] w-[60px] rounded-[8px] bg-[#D9DBE6] object-cover" />
            ))}
          </div>
        ) : (
          <button
            type="button"
            onClick={open}
            className="mx-auto flex h-[230px] w-full cursor-pointer flex-col items-center justify-center rounded-[12px] bg-[#F3F3F3] transition hover:bg-[#EEEEEE] sm:w-[calc(100%-22px)]"
          >
            <PhotoIcon />
            <span className="mt-1 text-[13px] text-black">Upload Photo (optional)</span>
          </button>
        )}

        <ReturnActions
          className={hasPhotos ? 'mt-12' : 'mt-14'}
          backTo={`/profile/orders/${orderId}/return/package`}
          nextLabel={submitting ? 'Submitting...' : 'Submit Return'}
          onNext={handleSubmit}
        />
      </ProfileCard>
    </ProfileLayout>
  )
}
