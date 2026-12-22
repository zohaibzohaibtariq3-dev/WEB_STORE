import { useEffect, useState } from 'react'
import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import Hero from '../components/home/Hero'
import BrandsStrip from '../components/home/BrandsStrip'
import ProductSection from '../components/home/ProductSection'
import DressStyle from '../components/home/DressStyle'
import Reviews from '../components/home/Reviews'
import { catalogApi } from '../api/catalogApi'
import { engagementApi } from '../api/engagementApi'

export default function HomePage() {
  const [newArrivals, setNewArrivals] = useState([])
  const [topSelling, setTopSelling] = useState([])
  const [featuredBrands, setFeaturedBrands] = useState([])
  const [reviews, setReviews] = useState([])
  const [loading, setLoading] = useState(true)
  const [apiError, setApiError] = useState('')

  useEffect(() => {
    let active = true
    async function loadHome() {
      setLoading(true)
      setApiError('')
      try {
        const [homeRes, productsRes, reviewsRes] = await Promise.all([
          catalogApi.getHome(8),
          catalogApi.listProducts({ page: 1, page_size: 8 }),
          engagementApi.listReviews({ page: 1, page_size: 8 }).catch(() => ({ items: [] })),
        ])
        if (!active) return

        const allProducts = productsRes?.items || []
        const homeNew = homeRes?.new_arrivals || []
        const homeTop = homeRes?.top_sellers || []

        setNewArrivals(homeNew.length > 0 ? homeNew : allProducts)
        setTopSelling(homeTop.length > 0 ? homeTop : allProducts)
        setFeaturedBrands(homeRes?.featured_brands || [])
        setReviews(reviewsRes?.items || [])
      } catch (err) {
        if (active) setApiError(err.message || 'Unable to load storefront data.')
      } finally {
        if (active) setLoading(false)
      }
    }
    loadHome()
    return () => { active = false }
  }, [])

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main>
        <Hero />
        <BrandsStrip brands={featuredBrands} />
        {apiError && (
          <div className="mx-auto max-w-[1240px] px-4 pt-6 lg:px-6">
            <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {apiError}
            </p>
          </div>
        )}
        <ProductSection
          id="new-arrivals"
          title="New Arrivals"
          products={newArrivals}
          loading={loading}
          viewAllTo="/new-arrivals"
          divider
        />
        <ProductSection
          id="top-selling"
          title="Top selling"
          products={topSelling}
          loading={loading}
          viewAllTo="/category?sort=popular"
        />
        <DressStyle />
        <Reviews reviews={reviews} />
      </main>
      <Footer />
    </div>
  )
}
