import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import { legalPages } from '../data/legalData'
import { engagementApi } from '../api/engagementApi'
import { returnsApi } from '../api/returnsApi'

const SLUG_MAP = {
  'terms-and-conditions': 'terms',
  terms: 'terms',
  'privacy-policy': 'privacy',
  privacy: 'privacy',
  faq: 'faqs',
  faqs: 'faqs',
  about: 'about',
  'return-policy': 'returns',
  returns: 'returns',
}

const CONTENT_SLUGS = {
  terms: ['terms', 'terms-and-conditions'],
  privacy: ['privacy', 'privacy-policy'],
  about: ['about'],
  returns: ['returns', 'return-policy'],
}

function todayLabel() {
  return new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })
}

export default function LegalPage({ page, slugOverride }) {
  const { slug } = useParams()
  const rawKey = slugOverride || page || slug || 'terms'
  const mappedKey = SLUG_MAP[rawKey] || 'terms'
  const fallback = legalPages[mappedKey] || legalPages.terms
  const fallbackKey = `${rawKey}|${mappedKey}`

  const [content, setContent] = useState(fallback)
  const [active, setActive] = useState(null)

  useEffect(() => {
    let mounted = true
    setContent(fallback)
    setActive(null)

    if (mappedKey === 'faqs') {
      engagementApi
        .getFaqs()
        .then((res) => {
          if (mounted && res?.items?.length) {
            setContent({
              title: 'Frequently Asked Questions',
              updated: todayLabel(),
              toc: res.items.map((f) => f.question),
              paragraphs: res.items.map((f) => `${f.question}\n${f.answer}`),
            })
          }
        })
        .catch(() => { /* keep fallback */ })
      return () => { mounted = false }
    }

    if (mappedKey === 'returns') {
      returnsApi
        .getPolicy()
        .then((pol) => {
          if (mounted && pol?.window_days) {
            const paragraphs = [
              `Returns are accepted within ${pol.window_days} days of delivery for eligible items in unworn, original condition with tags attached.`,
              ...(pol.instructions ? [pol.instructions] : []),
            ]
            setContent({
              title: 'Return Policy',
              updated: todayLabel(),
              toc: ['Returns Window', 'Return Instructions'],
              paragraphs,
            })
          }
        })
        .catch(() => { /* keep fallback */ })
      return () => { mounted = false }
    }

    const candidates = CONTENT_SLUGS[mappedKey]
    if (candidates?.length) {
      ;(async () => {
        for (const candidate of candidates) {
          try {
            const res = await engagementApi.getContentPage(candidate)
            if (mounted && res?.title && res?.body) {
              setContent({
                title: res.title,
                updated: res.updated_at ? new Date(res.updated_at).toLocaleDateString('en-US') : fallback.updated,
                toc: [res.title],
                paragraphs: res.body.split('\n\n').filter(Boolean),
              })
              return
            }
          } catch {
            // try the next known slug for this page
          }
        }
      })()
    }
    return () => { mounted = false }
  }, [fallbackKey])

  const hasToc = content.toc.length > 0
  const hasBody = content.paragraphs.length > 0

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main className="mx-auto max-w-[1240px] px-4 pb-12 pt-6 lg:px-6 lg:pb-7 lg:pt-10">
        <h1 className="text-[32px] font-bold leading-none text-black lg:text-[40px]">{content.title}</h1>

        {hasToc && (
          <h2 className="mt-8 text-[22px] font-semibold uppercase leading-none text-black lg:mt-[55px] lg:text-[28px]">
            Table of Contents
          </h2>
        )}

        <div className="mt-5 flex flex-col gap-6 lg:mt-[26px] lg:grid lg:grid-cols-[390px_1fr] lg:items-start lg:gap-0">
          {hasToc && (
            <nav aria-label="Table of contents" className="border-l-[3px] border-[#8E8E93] pl-5 lg:pl-8">
              <ul>
                {content.toc.map((item, i) => (
                  <li key={item}>
                    <button
                      type="button"
                      onClick={() => setActive(i)}
                      aria-current={active === i ? 'true' : undefined}
                      className={`cursor-pointer whitespace-pre-line text-left text-[15px] font-medium leading-[40px] tracking-[0.03em] transition hover:text-black lg:text-[18px] lg:leading-[56px] ${
                        active === i ? 'text-black' : 'text-[#45475B]'
                      }`}
                    >
                      {item}
                    </button>
                  </li>
                ))}
              </ul>
            </nav>
          )}

          <section
            className={`rounded-[20px] bg-[#F4F3FD] px-5 pb-6 pt-5 lg:rounded-[30px] lg:px-[43px] lg:pb-[30px] lg:pt-[22px] ${
              hasToc ? '' : 'lg:col-span-2'
            }`}
          >
            <p className="text-[15px] font-semibold leading-[28px] text-black lg:text-[18px] lg:leading-[35px]">
              Last updated on: {content.updated}
            </p>
            <div className="mt-5 space-y-5 text-[14px] leading-[26px] tracking-[0.01em] text-[#45475B] lg:mt-[35px] lg:space-y-[35px] lg:text-[18px] lg:leading-[35px]">
              {hasBody ? (
                content.paragraphs.map((p, idx) => (
                  <p key={idx} className="whitespace-pre-line">{p}</p>
                ))
              ) : (
                <p>Nothing has been published here yet. Please check back soon or contact customer support for help.</p>
              )}
            </div>
          </section>
        </div>
      </main>
      <Footer />
    </div>
  )
}
