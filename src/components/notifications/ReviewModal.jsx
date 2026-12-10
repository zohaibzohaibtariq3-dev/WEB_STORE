import { useEffect, useMemo, useRef, useState } from 'react'
import { Star, Upload, X } from 'lucide-react'
import Modal from '../common/Modal'

/**
 * "Write a review" modal: star rating, review text and product image upload.
 */
export default function ReviewModal({ isOpen, onClose, sellerName, onSubmit }) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Write a review" maxWidthClass="max-w-[400px]">
      <ReviewForm onClose={onClose} sellerName={sellerName} onSubmit={onSubmit} />
    </Modal>
  )
}

// Rendered only while the modal is open, so its state resets on every open.
function ReviewForm({ onClose, sellerName, onSubmit }) {
  const [rating, setRating] = useState(5)
  const [hover, setHover] = useState(0)
  const [text, setText] = useState('')
  const [files, setFiles] = useState([])
  const inputRef = useRef(null)

  const previews = useMemo(
    () => files.map((file) => ({ file, url: URL.createObjectURL(file) })),
    [files],
  )
  useEffect(() => () => previews.forEach((p) => URL.revokeObjectURL(p.url)), [previews])

  const shown = hover || rating

  const handleFiles = (e) => {
    const picked = Array.from(e.target.files || []).filter((f) => f.type.startsWith('image/'))
    setFiles((prev) => [...prev, ...picked].slice(0, 5))
    e.target.value = ''
  }

  const handleSubmit = () => {
    if (!rating) return
    onSubmit({ rating, text: text.trim(), images: files })
  }

  return (
    <>
      <div className="text-center">
        <p className="mx-auto max-w-[260px] text-[15px] leading-[1.35] text-black">
          How would you rate {sellerName}?
        </p>
        <div className="mt-2 flex justify-center gap-2" onMouseLeave={() => setHover(0)}>
          {[1, 2, 3, 4, 5].map((n) => (
            <button
              key={n}
              type="button"
              aria-label={`${n} star${n > 1 ? 's' : ''}`}
              onMouseEnter={() => setHover(n)}
              onClick={() => setRating(n)}
              className="cursor-pointer transition-transform hover:scale-110"
            >
              <Star
                size={26}
                strokeWidth={1.5}
                className={n <= shown ? 'fill-[#FFC72C] text-[#FFC72C]' : 'fill-[#E5E7EB] text-[#E5E7EB]'}
              />
            </button>
          ))}
        </div>
      </div>

      <label htmlFor="review-text" className="mt-5 block px-1 text-[14px] text-[#27272A]">
        Review
      </label>
      <textarea
        id="review-text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={3}
        className="mt-1.5 h-[76px] w-full resize-none rounded-[12px] border border-[#E5E7EB] px-3.5 py-2.5 text-[13px] text-black outline-none transition focus:border-[#8CC63E]"
      />

      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className="mt-5 flex h-[110px] w-full flex-col items-center justify-center gap-1.5 rounded-[12px] bg-[#F6F8F9] text-[13px] text-[#4D6A94] transition hover:bg-[#EFF2F4] cursor-pointer"
      >
        <Upload size={20} strokeWidth={1.8} />
        Upload Product Images
      </button>
      <input ref={inputRef} type="file" accept="image/*" multiple hidden onChange={handleFiles} />

      {previews.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-2">
          {previews.map((p, i) => (
            <li key={p.url} className="relative h-14 w-14 overflow-hidden rounded-[8px] border border-[#E5E7EB]">
              <img src={p.url} alt="" className="h-full w-full object-cover" />
              <button
                type="button"
                aria-label="Remove image"
                onClick={() => setFiles((prev) => prev.filter((_, idx) => idx !== i))}
                className="absolute right-0.5 top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-black/60 text-white cursor-pointer"
              >
                <X size={10} strokeWidth={2.5} />
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-6 flex gap-4">
        <button
          type="button"
          onClick={onClose}
          className="h-[44px] flex-1 rounded-full border border-[#D9D9D9] bg-white text-[14px] font-semibold text-[#7E8299] transition hover:bg-[#F9FAFB] cursor-pointer"
        >
          Cancel
        </button>
        <button
          type="button"
          onClick={handleSubmit}
          disabled={!rating}
          className="h-[44px] flex-1 rounded-full bg-gradient-to-r from-[#88DE16] to-[#77CC06] text-[14px] font-semibold text-white transition hover:brightness-95 disabled:opacity-60 cursor-pointer"
        >
          Submit
        </button>
      </div>
    </>
  )
}
