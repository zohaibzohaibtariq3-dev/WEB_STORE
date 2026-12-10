import { useState } from 'react'

export default function ProductGallery({ images, name, badge }) {
  const [active, setActive] = useState(0)

  return (
    <div className="flex w-full flex-col-reverse gap-3 lg:grid lg:w-[48%] lg:shrink-0 lg:self-start lg:grid-cols-[25%_1fr] lg:gap-4">
      {/* Thumbnails: row under the image on mobile, column on the left on desktop */}
      <div className="flex gap-3 lg:relative">
        <div className="flex w-full gap-3 lg:absolute lg:inset-0 lg:flex-col lg:gap-4">
        {images.map((src, i) => (
          <button
            key={i}
            type="button"
            onClick={() => setActive(i)}
            aria-label={`View image ${i + 1}`}
            aria-pressed={active === i}
            className={`aspect-square flex-1 cursor-pointer overflow-hidden rounded-[16px] bg-[#F0EEED] lg:aspect-auto lg:min-h-0 ${
              active === i ? 'ring-1 ring-black' : ''
            }`}
          >
            <img src={src} alt="" className="h-full w-full object-cover" />
          </button>
        ))}
        </div>
      </div>

      <div className="relative aspect-[5/6] w-full overflow-hidden rounded-[20px] bg-[#F0EEED]">
        <img src={images[active]} alt={name} className="h-full w-full object-cover" />
        {badge && (
          <span className="absolute left-3 top-3 hidden rounded-[4px] md:block bg-[#8CC63E] px-2.5 py-1 text-[11px] font-medium text-white lg:left-4 lg:top-4">
            {badge}
          </span>
        )}
      </div>
    </div>
  )
}
