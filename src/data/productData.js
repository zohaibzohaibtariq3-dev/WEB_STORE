import onelifeFront from '../assets/product/onelife-front.jpg'
import onelifeModel from '../assets/product/onelife-model.jpg'
import reviewNavyShirt from '../assets/product/review-navy-shirt.jpg'
import reviewBluePolo from '../assets/product/review-blue-polo.jpg'
import reviewWhiteShirt from '../assets/product/review-white-shirt.jpg'
import poloContrastTrims from '../assets/product/polo-contrast-trims.jpg'
import gradientGraphicTee from '../assets/product/gradient-graphic-tee.jpg'
import poloTippingDetails from '../assets/product/polo-tipping-details.jpg'
import blackStripedTee from '../assets/product/black-striped-tee.jpg'

export const product = {
  id: 'one-life-graphic-tshirt',
  name: 'One Life Graphic T-shirt',
  brand: 'ZARA',
  rating: 4.5,
  price: 260,
  badge: 'Top Seller',
  description:
    'This graphic t-shirt which is perfect for any occasion. Crafted from a soft and breathable fabric, it offers superior comfort and style.',
  // NOTE: the 2nd image is the "back view" slot - swap in a real back photo when you have one.
  images: [onelifeFront, onelifeFront, onelifeModel],
  colors: [
    { id: 'olive', label: 'Olive', hex: '#4F4A2B' },
    { id: 'green', label: 'Green', hex: '#2F5A4B' },
    { id: 'navy', label: 'Navy', hex: '#32325D' },
  ],
  sizes: ['Small', 'Medium', 'Large', 'X-Large'],
  defaultSize: 'Large',
  reviewCount: 451,
}

// Order matters: cards are dealt left / right alternately (masonry look from the design).
export const productReviews = [
  {
    id: 1,
    name: 'Samantha D.',
    rating: 4.5,
    date: 'August 14, 2023',
    text: 'I absolutely love this t-shirt! The design is unique and the fabric feels so comfortable. As a fellow designer, I appreciate the attention to detail. It\u2019s become my favorite go-to shirt.',
  },
  {
    id: 2,
    name: 'Alex M.',
    rating: 4,
    date: 'August 15, 2023',
    text: 'The t-shirt exceeded my expectations! The colors are vibrant and the print quality is top-notch. Being a UI/UX designer myself, I\u2019m quite picky about aesthetics, and this t-shirt definitely gets a thumbs up from me.',
    images: [reviewNavyShirt, reviewBluePolo, reviewWhiteShirt],
  },
  {
    id: 3,
    name: 'Ethan R.',
    rating: 3.5,
    date: 'August 16, 2023',
    text: 'This t-shirt is a must-have for anyone who appreciates good design. The minimalistic yet stylish pattern caught my eye, and the fit is perfect. I can see the designer\u2019s touch in every aspect of this shirt.',
  },
  {
    id: 4,
    name: 'Liam K.',
    rating: 4,
    date: 'August 18, 2023',
    text: 'This t-shirt is a fusion of comfort and creativity. The fabric is soft, and the design speaks volumes about the designer\u2019s skill. It\u2019s like wearing a piece of art that reflects my passion for both design and fashion.',
  },
  {
    id: 5,
    name: 'Liam K.',
    rating: 4,
    date: 'August 18, 2023',
    text: 'This t-shirt is a fusion of comfort and creativity. The fabric is soft, and the design speaks volumes about the designer\u2019s skill. It\u2019s like wearing a piece of art that reflects my passion for both design and fashion.',
  },
]

// Shown after "Load More Reviews" is clicked.
export const moreProductReviews = [
  {
    id: 6,
    name: 'Olivia P.',
    rating: 5,
    date: 'August 19, 2023',
    text: 'Great quality for the price. The print has not faded after multiple washes and the oversized fit looks exactly like the photos.',
  },
  {
    id: 7,
    name: 'Noah T.',
    rating: 4,
    date: 'August 20, 2023',
    text: 'Soft fabric and a clean design. I went one size up for a looser fit and it is just right. Delivery was quick too.',
  },
  {
    id: 8,
    name: 'Emma W.',
    rating: 4.5,
    date: 'August 21, 2023',
    text: 'The olive colour is even nicer in person. Goes with everything in my wardrobe and the stitching feels solid.',
  },
  {
    id: 9,
    name: 'Mason B.',
    rating: 3.5,
    date: 'August 22, 2023',
    text: 'Nice t-shirt overall. The fabric is a little thinner than I expected, but the graphic looks great.',
  },
]

export const relatedProducts = [
  { id: 'r1', name: 'Polo with Contrast Trims', image: poloContrastTrims, rating: 4.0, price: 212 },
  { id: 'r2', name: 'Gradient Graphic T-shirt', image: gradientGraphicTee, rating: 3.5, price: 145 },
  { id: 'r3', name: 'Polo with Tipping Details', image: poloTippingDetails, rating: 4.5, price: 180 },
  { id: 'r4', name: 'Black Striped T-shirt', image: blackStripedTee, rating: 5.0, price: 120 },
]

// Copy for the "Product Details" and "Return Policy" tabs (one string per paragraph).
export const productDetails = [
  'The One Life Graphic T-shirt is not just an article of clothing; it\u2019s a powerful expression of your personal ethos and lifestyle. Made from high-quality, 100% breathable cotton, this t-shirt guarantees unmatched comfort and durability, making it ideal for any occasion\u2014be it a casual outing with friends, a day at the park, or a cozy evening at home. The fabric is designed to keep you feeling fresh and relaxed, allowing you to move freely without any constraints. The thoughtful design and craftsmanship ensure that the shirt maintains its shape and vibrancy wash after wash, so you can wear it time and time again.',
  'The centerpiece of the One Life Graphic T-shirt is its captivating graphic, which symbolizes the idea of living life to the fullest. This striking artwork is not just visually appealing; it conveys a profound message that resonates with those who dare to dream big and embrace life\u2019s challenges. Each element of the design is meticulously crafted to inspire conversations and ignite motivation. Whether you\u2019re wearing it during a casual hangout or at a fitness event, the shirt serves as a reminder to seize every opportunity and live authentically.',
  'Versatility is key, and the One Life Graphic T-shirt adapts effortlessly to various styles. Pair it with your favorite jeans for a classic look, or team it up with joggers for a more athletic vibe. You can even layer it under a stylish jacket for a chic, urban outfit. This t-shirt transcends the boundaries of gender and age, making it a great choice for anyone who believes in the power of living with intention and purpose.',
  'Not only does this t-shirt serve as a wardrobe staple, but it also embodies a lifestyle choice\u2014one that encourages you to embrace your uniqueness and express your individuality. Each time you wear the One Life Graphic T-shirt, you\u2019re not just making a fashion statement; you\u2019re sharing a philosophy that celebrates the journey of life. Make it a part of your collection and let it remind you and those around you that every moment counts, and it\u2019s up to you to make the most of it.',
]

export const returnPolicy = [
  'Returns are accepted within 14 days of delivery for eligible items in unworn, original condition with tags attached.',
  'To start a return, open the order in your account and submit a return request with the reason and any photos requested. Approved returns are refunded after the item is received and inspected.',
]
