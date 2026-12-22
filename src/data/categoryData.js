import skinnyJeans from '../assets/home/skinny-jeans.png'
import checkeredShirt from '../assets/home/checkered-shirt.png'
import sleeveStriped from '../assets/home/sleeve-striped.png'
import verticalStriped from '../assets/home/vertical-striped.png'
import courageTee from '../assets/home/courage-tee.png'
import bermudaShorts from '../assets/home/bermuda-shorts.png'
import gradientGraphicTee from '../assets/product/gradient-graphic-tee.jpg'
import poloTippingDetails from '../assets/product/polo-tipping-details.jpg'
import blackStripedTee from '../assets/product/black-striped-tee.jpg'

export const categories = ['T-shirts', 'Shorts', 'Shirts', 'Hoodie', 'Jeans']

export const filterColors = [
  { id: 'green', label: 'Green', hex: '#00C12B' },
  { id: 'red', label: 'Red', hex: '#F50606' },
  { id: 'yellow', label: 'Yellow', hex: '#F5DD06' },
  { id: 'orange', label: 'Orange', hex: '#F57906' },
  { id: 'cyan', label: 'Cyan', hex: '#06CAF5' },
  { id: 'blue', label: 'Blue', hex: '#063AF5' },
  { id: 'purple', label: 'Purple', hex: '#7D06F5' },
  { id: 'pink', label: 'Pink', hex: '#F506A4' },
  { id: 'white', label: 'White', hex: '#FFFFFF' },
  { id: 'black', label: 'Black', hex: '#000000' },
]

export const filterSizes = ['X-Small', 'Small', 'Medium', 'Large', 'X-Large', 'XX-Large']

export const dressStyleOptions = [
  { id: 'casual', label: 'Casual' },
  { id: 'formal', label: 'Formal' },
  { id: 'party', label: 'Party' },
  { id: 'gym', label: 'Gym' },
]

export const sortOptions = [
  { id: 'popular', label: 'Most Popular' },
  { id: 'newest', label: 'Newest' },
  { id: 'price-asc', label: 'Price: Low to High' },
  { id: 'price-desc', label: 'Price: High to Low' },
  { id: 'rating', label: 'Top Rated' },
]

export const PRICE_MIN = 0
export const PRICE_MAX = 250
export const PER_PAGE = 9 // tablet / desktop (3 columns)
export const PER_PAGE_MOBILE = 6 // phones (2 columns x 3 rows)

// The 9 products shown in the design (same order as the screenshot).
const baseProducts = [
  { name: 'Gradient Graphic T-shirt', image: gradientGraphicTee, rating: 3.5, price: 145, category: 'T-shirts', colors: ['white', 'pink'], sizes: ['Small', 'Medium', 'Large'], styles: ['casual'] },
  { name: 'Polo with Tipping Details', image: poloTippingDetails, rating: 4.5, price: 180, category: 'T-shirts', colors: ['red'], sizes: ['Medium', 'Large', 'X-Large'], styles: ['casual', 'formal'] },
  { name: 'Black Striped T-shirt', image: blackStripedTee, rating: 5.0, price: 120, category: 'T-shirts', colors: ['black', 'white'], sizes: ['Small', 'Large', 'XX-Large'], styles: ['casual', 'gym'] },
  { name: 'Skinny Fit Jeans', image: skinnyJeans, rating: 3.5, price: 240, category: 'Jeans', colors: ['blue'], sizes: ['Medium', 'Large'], styles: ['casual'] },
  { name: 'Checkered Shirt', image: checkeredShirt, rating: 4.5, price: 180, category: 'Shirts', colors: ['red', 'blue'], sizes: ['Small', 'Medium', 'Large', 'X-Large'], styles: ['casual', 'party'] },
  { name: 'Sleeve Striped T-shirt', image: sleeveStriped, rating: 4.5, price: 130, category: 'T-shirts', colors: ['orange', 'black'], sizes: ['X-Small', 'Small', 'Large'], styles: ['casual', 'gym'] },
  { name: 'Vertical Striped Shirt', image: verticalStriped, rating: 5.0, price: 212, category: 'Shirts', colors: ['green'], sizes: ['Medium', 'Large', 'X-Large'], styles: ['casual', 'formal'] },
  { name: 'Courage Graphic T-shirt', image: courageTee, rating: 4.0, price: 145, category: 'T-shirts', colors: ['orange'], sizes: ['Small', 'Medium', 'Large'], styles: ['casual', 'party'] },
  { name: 'Loose Fit Bermuda Shorts', image: bermudaShorts, rating: 3.0, price: 80, category: 'Shorts', colors: ['blue'], sizes: ['Medium', 'Large', 'X-Large'], styles: ['casual', 'gym'] },
]

// Demo catalog: the 9 design products repeated across 10 pages.
// Replace with an API call when the backend is ready.
export const categoryProducts = Array.from({ length: 90 }, (_, i) => {
  const base = baseProducts[i % baseProducts.length]
  return { ...base, id: `c${i + 1}`, addedOrder: 90 - i }
})
