import loginHero from '../assets/login-hero.jpg'
import signupHero from '../assets/signup-hero.jpg'
import successHero from '../assets/success-hero.jpg'

/**
 * Shared showcase slides displayed across Afriva authentication pages.
 */
export const AUTH_SHOWCASE_SLIDES = [
  {
    src: loginHero,
    alt: 'Curated clothing rack on wooden hangers',
  },
  {
    src: signupHero,
    alt: 'Collection of colorful handbags on glass display shelves',
    objectPosition: 'object-[15%_center]',
  },
  {
    src: successHero,
    alt: 'Clothing store with shirts on a rack and a red mannequin',
    objectPosition: 'object-right',
  },
]
