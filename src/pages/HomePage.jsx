import Navbar from '../components/layout/Navbar'
import Footer from '../components/layout/Footer'
import Hero from '../components/home/Hero'
import BrandsStrip from '../components/home/BrandsStrip'
import ProductSection from '../components/home/ProductSection'
import DressStyle from '../components/home/DressStyle'
import Reviews from '../components/home/Reviews'
import { newArrivals, topSelling } from '../data/homeData'

export default function HomePage() {
  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar />
      <main>
        <Hero />
        <BrandsStrip />
        <ProductSection id="new-arrivals" title="New Arrivals" products={newArrivals} divider />
        <ProductSection id="top-selling" title="Top selling" products={topSelling} />
        <DressStyle />
        <Reviews />
      </main>
      <Footer />
    </div>
  )
}
