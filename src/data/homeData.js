import heroCouple from '../assets/home/hero-couple.png'
import tshirtTape from '../assets/home/tshirt-tape.png'
import skinnyJeans from '../assets/home/skinny-jeans.png'
import checkeredShirt from '../assets/home/checkered-shirt.png'
import sleeveStriped from '../assets/home/sleeve-striped.png'
import verticalStriped from '../assets/home/vertical-striped.png'
import courageTee from '../assets/home/courage-tee.png'
import bermudaShorts from '../assets/home/bermuda-shorts.png'
import fadedJeans from '../assets/home/faded-jeans.png'
import styleCasual from '../assets/home/style-casual.png'
import styleFormal from '../assets/home/style-formal.png'
import styleParty from '../assets/home/style-party.png'
import styleGym from '../assets/home/style-gym.png'

export { heroCouple, styleCasual, styleFormal, styleParty, styleGym }

export const stats = [
  { value: '200+', label: 'International Brands' },
  { value: '2,000+', label: 'High-Quality Products' },
  { value: '30,000+', label: 'Happy Customers' },
]

export const brands = [
  { name: 'VERSACE', className: 'font-serif font-semibold tracking-wide' },
  { name: 'ZARA', className: 'font-serif font-medium tracking-[0.12em]' },
  { name: 'GUCCI', className: 'font-serif font-light tracking-[0.08em]' },
  { name: 'PRADA', className: 'font-serif font-bold tracking-wide' },
  { name: 'Calvin Klein', className: 'font-sans font-light tracking-tight' },
]

export const newArrivals = [
  { id: 1, name: 'T-shirt with Tape Details', image: tshirtTape, rating: 4.5, price: 120 },
  { id: 2, name: 'Skinny Fit Jeans', image: skinnyJeans, rating: 3.5, price: 240 },
  { id: 3, name: 'Checkered Shirt', image: checkeredShirt, rating: 4.5, price: 180 },
  { id: 4, name: 'Sleeve Striped T-shirt', image: sleeveStriped, rating: 4.5, price: 130 },
]

export const topSelling = [
  { id: 5, name: 'Vertical Striped Shirt', image: verticalStriped, rating: 5.0, price: 212 },
  { id: 6, name: 'Courage Graphic T-shirt', image: courageTee, rating: 4.0, price: 145 },
  { id: 7, name: 'Loose Fit Bermuda Shorts', image: bermudaShorts, rating: 3.0, price: 80 },
  { id: 8, name: 'Faded Skinny Jeans', image: fadedJeans, rating: 4.5, price: 210 },
]

// Image placement is expressed in % of the card so the crop matches the design at any width.
export const dressStyles = [
  { id: 'casual', label: 'Casual', image: styleCasual, flex: 'md:flex-[0.6]', ratio: 'max-md:aspect-[1.9]', mobilePos: 'max-md:object-[50%_28%]', img: { width: '135%', left: '30%', top: '-38%' } },
  { id: 'formal', label: 'Formal', image: styleFormal, flex: 'md:flex-1', ratio: 'max-md:aspect-[1.9]', mobilePos: 'max-md:object-[50%_12%]', img: { width: '120%', left: '34%', top: '-52%' } },
  { id: 'party', label: 'Party', image: styleParty, flex: 'md:flex-1', ratio: 'max-md:aspect-[1.9]', mobilePos: 'max-md:object-[50%_22%]', img: { width: '105%', left: '5%', top: '-33%' } },
  { id: 'gym', label: 'Gym', image: styleGym, flex: 'md:flex-[0.6]', ratio: 'max-md:aspect-[1.9]', mobilePos: 'max-md:object-[50%_8%]', img: { width: '105%', left: '16%', top: '-50%' } },
]

export const reviews = [
  {
    id: 1,
    name: 'Sarah M.',
    text: "I'm blown away by the quality and style of the clothes I received from Shop.co. From casual wear to elegant dresses, every piece I've bought has exceeded my expectations.",
  },
  {
    id: 2,
    name: 'Alex K.',
    text: 'Finding clothes that align with my personal style used to be a challenge until I discovered Shop.co. The range of options they offer is truly remarkable, catering to a variety of tastes and occasions.',
  },
  {
    id: 3,
    name: 'James L.',
    text: "As someone who's always on the lookout for unique fashion pieces, I'm thrilled to have stumbled upon Shop.co. The selection of clothes is not only diverse but also on-point with the latest trends.",
  },
  {
    id: 4,
    name: 'Moona S.',
    text: "As someone who's always on the lookout for unique fashion pieces, I'm thrilled to have found this store. The selection is diverse and always on-trend.",
  },
]

export const footerColumns = [
  { title: 'COMPANY', links: ['About', 'Features', 'Works', 'Career'] },
  { title: 'HELP', links: ['Customer Support', 'Delivery Details', 'Terms & Conditions', 'Privacy Policy'] },
  { title: 'FAQ', links: ['Account', 'Manage Deliveries', 'Orders', 'Payments'] },
]
