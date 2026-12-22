import gradientGraphicTee from '../assets/product/gradient-graphic-tee.jpg'
import checkeredShirt from '../assets/home/checkered-shirt.png'
import skinnyJeans from '../assets/home/skinny-jeans.png'

// Demo cart (same items as the design). Replace with real cart state / API later.
export const initialCartItems = [
  { id: 'cart-1', productId: 'c1', name: 'Gradient Graphic T-shirt', image: gradientGraphicTee, size: 'Large', color: 'White', price: 145, qty: 1 },
  { id: 'cart-2', productId: 'c5', name: 'Checkered Shirt', image: checkeredShirt, size: 'Medium', color: 'Red', price: 180, qty: 1 },
  { id: 'cart-3', productId: 'c4', name: 'Skinny Fit Jeans', image: skinnyJeans, size: 'Large', color: 'Blue', price: 240, qty: 1 },
]

export const DISCOUNT_RATE = 0.2 // 20% shown in the design
export const DELIVERY_FEE = 15

// Promo codes accepted by the "Apply" button (extra % off the subtotal).
export const promoCodes = {
  AFRIVA10: 0.1,
  WELCOME5: 0.05,
}
