const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

/**
 * Validates an email string and returns an error message or empty string.
 */
export function validateEmail(email) {
  const trimmed = email.trim()
  if (!trimmed) return 'Email is required'
  if (!EMAIL_REGEX.test(trimmed)) return 'Please enter a valid email address'
  return ''
}

const PHONE_REGEX = /^\+?[0-9\s-]{7,16}$/

/**
 * Validates a user / brand name and returns an error message or empty string.
 */
export function validateUsername(username) {
  const trimmed = username.trim()
  if (!trimmed) return 'User name is required'
  if (trimmed.length < 3) return 'User name must be at least 3 characters'
  if (trimmed.length > 30) return 'User name must be 30 characters or less'
  return ''
}

/**
 * Validates a phone number and returns an error message or empty string.
 */
export function validatePhone(phone) {
  const trimmed = phone.trim()
  if (!trimmed) return 'Phone number is required'
  if (!PHONE_REGEX.test(trimmed)) return 'Please enter a valid phone number'
  return ''
}

const SPECIAL_CHAR_REGEX = /[^A-Za-z0-9\s]/

/**
 * Password rules shared by the UI checklist and the validator.
 */
export const PASSWORD_RULES = [
  {
    id: 'length',
    label: 'Must be at least 8 characters',
    test: (value) => value.length >= 8,
  },
  {
    id: 'special',
    label: 'Must contain one special character',
    test: (value) => SPECIAL_CHAR_REGEX.test(value),
  },
]

/**
 * Validates a new password and returns an error message or empty string.
 */
export function validateNewPassword(password) {
  if (!password) return 'Password is required'
  const failedRule = PASSWORD_RULES.find((rule) => !rule.test(password))
  return failedRule ? failedRule.label : ''
}

/**
 * Validates that confirm password matches and returns an error message or empty string.
 */
export function validateConfirmPassword(password, confirmPassword) {
  if (!confirmPassword) return 'Please confirm your password'
  if (password !== confirmPassword) return 'Passwords do not match'
  return ''
}