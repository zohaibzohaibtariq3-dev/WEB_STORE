import samWheeler from '../assets/notifications/sam-wheeler.jpg'

// Demo logged-in user. Replace with data from the backend / auth later.
export const initialProfile = {
  name: 'Sam Wheeler',
  email: 'iamzaibi33@gmail.com',
  phone: '+92 300 1234567',
  avatar: samWheeler,
}

/** "iamzaibi33@gmail.com" -> "iam******@gmail.com" */
export function maskEmail(email) {
  const [user, domain] = email.split('@')
  if (!domain) return email
  return `${user.slice(0, 3)}******@${domain}`
}
