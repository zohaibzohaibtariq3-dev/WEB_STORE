import { useState } from 'react'

/**
 * Reusable rounded showcase card with pagination indicators used on auth screens.
 */
export default function AuthShowcaseSlider({
  slides = [],
  initialIndex = 0,
  totalDots = 4,
  alt = 'Afriva collection',
}) {
  const [activeIndex, setActiveIndex] = useState(initialIndex)

  const dotCount = Math.max(slides.length, totalDots)
  const currentSlide = slides[activeIndex] || slides[0]

  return (
    <div className="relative h-full w-full overflow-hidden rounded-[22px] bg-[#1F1F1F]">
      {currentSlide && (
        <img
          src={currentSlide.src}
          alt={currentSlide.alt || alt}
          className={`h-full w-full object-cover ${
            currentSlide.objectPosition || 'object-center'
          }`}
        />
      )}

      {/* Carousel pagination dots */}
      <div
        className="absolute bottom-8 left-1/2 flex -translate-x-1/2 items-center gap-3"
        role="tablist"
        aria-label="Showcase slides"
      >
        {Array.from({ length: dotCount }).map((_, index) => {
          const isActive = index === activeIndex
          return (
            <button
              key={index}
              type="button"
              role="tab"
              aria-selected={isActive}
              aria-label={`Slide ${index + 1}`}
              onClick={() => {
                if (index < slides.length) {
                  setActiveIndex(index)
                }
              }}
              className={`h-[10px] w-[10px] rounded-full transition-opacity cursor-pointer ${
                isActive ? 'bg-white' : 'bg-white/55 hover:bg-white/80'
              }`}
            />
          )
        })}
      </div>
    </div>
  )
}
