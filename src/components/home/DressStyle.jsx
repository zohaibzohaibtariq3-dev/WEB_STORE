import { Link } from 'react-router-dom'
import { dressStyles } from '../../data/homeData'

function StyleCard({ style }) {
  return (
    <Link
      to={`/category/${style.id}`}
      className={`group relative block overflow-hidden rounded-[20px] bg-white md:h-full ${style.flex} ${style.ratio}`}
    >
      <span className="absolute left-5 top-4 z-10 text-[22px] font-bold leading-none text-black lg:left-9 lg:top-6 lg:text-[36px]">
        {style.label}
      </span>
      <img
        src={style.image}
        alt={`${style.label} style`}
        loading="lazy"
        style={{
          '--w': style.img.width,
          '--l': style.img.left,
          '--t': style.img.top,
        }}
        className={`absolute max-w-none transition duration-300 group-hover:scale-105 max-md:-top-[26%] max-md:-right-[2%] max-md:h-[168%] max-md:w-[74%] max-md:object-cover max-md:[mask-image:linear-gradient(to_right,transparent,#000_22%)] ${style.mobilePos} md:left-[var(--l)] md:top-[var(--t)] md:h-auto md:w-[var(--w)]`}
      />
    </Link>
  )
}

export default function DressStyle() {
  const rows = [dressStyles.slice(0, 2), dressStyles.slice(2)]
  return (
    <section className="mx-auto max-w-[1240px] px-4 lg:px-6">
      <div className="rounded-[24px] bg-[#F0F0F0] px-4 py-8 lg:rounded-[40px] lg:px-16 lg:py-[70px]">
        <h2 className="text-center text-[32px] font-extrabold uppercase leading-none text-black lg:text-[48px]">
          Browse by <br className="md:hidden" />dress style
        </h2>
        <div className="mt-8 flex flex-col gap-4 lg:mt-14 lg:gap-5">
          {rows.map((row, i) => (
            <div key={i} className="flex flex-col gap-4 md:aspect-[3.85] md:flex-row lg:gap-5">
              {row.map((s) => (
                <StyleCard key={s.id} style={s} />
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
