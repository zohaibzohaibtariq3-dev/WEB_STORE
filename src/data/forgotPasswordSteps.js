import { CircleCheck, Mail, RectangleEllipsis, User } from 'lucide-react'

/**
 * Steps shown in the sidebar of the Forgot password flow.
 */
export const FORGOT_PASSWORD_STEPS = [
  {
    title: 'Your details',
    description: 'Please provide your name and email.',
    icon: User,
  },
  {
    title: 'Check your email',
    description: 'Please check your email to get reset link.',
    icon: Mail,
  },
  {
    title: 'Choose a password',
    description: 'Choose a secure password.',
    icon: RectangleEllipsis,
  },
  {
    title: 'Successfully',
    description: 'Go back to log in into your account.',
    icon: CircleCheck,
  },
]
