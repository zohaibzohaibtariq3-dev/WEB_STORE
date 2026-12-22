import { useEffect, useRef, useState } from 'react'
import { Pencil, User } from 'lucide-react'

const MAX_FILE_SIZE_MB = 2

/**
 * Reusable circular avatar with a green edit badge.
 * Click the badge (or the avatar) to pick an image; shows a live preview.
 * Calls onChange(file) with the selected File (or null) and onError(message) on invalid files.
 */
export default function AvatarUpload({
  file = null,
  defaultSrc = '',
  onChange,
  onError,
  sizeClass = 'h-[128px] w-[128px]',
  className = '',
}) {
  const inputRef = useRef(null)
  const [previewUrl, setPreviewUrl] = useState('')

  useEffect(() => {
    if (!file) {
      setPreviewUrl('')
      return undefined
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const imageSrc = previewUrl || defaultSrc

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0]
    e.target.value = ''
    if (!selected) return

    if (!selected.type.startsWith('image/')) {
      if (onError) onError('Please choose an image file.')
      return
    }
    if (selected.size > MAX_FILE_SIZE_MB * 1024 * 1024) {
      if (onError) onError(`Image must be smaller than ${MAX_FILE_SIZE_MB}MB.`)
      return
    }

    if (onError) onError('')
    if (onChange) onChange(selected)
  }

  return (
    <div className={`relative inline-block ${className}`}>
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        aria-label="Change profile photo"
        className={`flex ${sizeClass} items-center justify-center overflow-hidden rounded-full bg-[#BFE3F8] shadow-[0_0_0_8px_rgba(191,227,248,0.35)] cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#8CC63E]/60`}
      >
        {imageSrc ? (
          <img
            src={imageSrc}
            alt="Profile"
            className="h-full w-full object-cover"
          />
        ) : (
          <User size={56} strokeWidth={1.4} className="text-white" />
        )}
      </button>

      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        aria-label="Edit profile photo"
        className="absolute bottom-1 right-1 flex h-[30px] w-[30px] items-center justify-center rounded-full bg-[#8CC63E] text-white shadow-[0_4px_10px_rgba(140,198,62,0.5)] hover:bg-[#7FB734] transition-colors cursor-pointer"
      >
        <Pencil size={13} strokeWidth={2.2} />
      </button>

      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        onChange={handleFileChange}
        className="hidden"
        tabIndex={-1}
        aria-hidden="true"
      />
    </div>
  )
}
