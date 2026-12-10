import productTee from '../assets/notifications/product-tee.jpg'
import samWheeler from '../assets/notifications/sam-wheeler.jpg'

export const currentUser = {
  name: 'Sam Wheeler',
  avatar: samWheeler,
}

// type: 'review' -> highlighted "You've received your product" card with a Review action
// type: 'text'   -> plain notification with a View action on hover
export const initialNotifications = [
  {
    id: 1,
    type: 'review',
    title: "You’ve received your product 😍",
    subtitle: 'We’d love to get a review',
    meta: '2 Jan, 10:55am',
    image: productTee,
    seller: 'Noha Mohamed Abdelrahman',
    unread: true,
    reviewed: false,
  },
  { id: 2, type: 'text', title: 'Officiis magni et est odit in aperiam est.', meta: '2 mins ago', unread: true },
  { id: 3, type: 'text', title: 'Commodi vero ea.', meta: '2 mins ago', unread: true },
  {
    id: 4,
    type: 'text',
    title: 'Quae atque impedit ad reprehenderit velit voluptates quibusdam.',
    meta: '2 mins ago',
    unread: true,
  },
  { id: 5, type: 'text', title: 'Dolorem sit quia ut et voluptas.', meta: '2 mins ago', unread: true },
]
