import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Pencil } from 'lucide-react'
import ProfileLayout from '../components/profile/ProfileLayout'
import ProfileCard from '../components/profile/ProfileCard'
import BoxedField from '../components/profile/BoxedField'
import DeleteAccountModal from '../components/profile/DeleteAccountModal'
import defaultAvatar from '../assets/default-avatar.png'
import { maskEmail } from '../data/profileData'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { accountApi } from '../api/accountApi'
import { authApi } from '../api/authApi'
import { clearTokens, resolveMediaUrl } from '../api/client'

export default function ProfilePage() {
  const navigate = useNavigate()
  const { user, refreshUser, logout } = useAuth()
  const toast = useToast()
  const fileRef = useRef(null)

  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [avatar, setAvatar] = useState(defaultAvatar)
  const [saving, setSaving] = useState(false)
  const [uploadingAvatar, setUploadingAvatar] = useState(false)
  const [errors, setErrors] = useState({})
  const [oldPassword, setOldPassword] = useState('')
  const [passwordError, setPasswordError] = useState('')
  const [sendingCode, setSendingCode] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)

  const closeDelete = useCallback(() => setDeleteOpen(false), [])

  useEffect(() => {
    if (user) {
      const full = [user.first_name, user.last_name].filter(Boolean).join(' ') || user.username || ''
      setName(full)
      setPhone(user.phone_number || '')
      setAvatar(resolveMediaUrl(user.profile_picture_url) || defaultAvatar)
    }
  }, [user])

  const onPhoto = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    if (!file.type.startsWith('image/')) {
      toast.error('Please choose an image file')
      return
    }
    setUploadingAvatar(true)
    try {
      await accountApi.uploadProfilePicture(file)
      await refreshUser()
      toast.success('Profile picture updated')
    } catch (err) {
      toast.error(err.message || 'Could not upload profile picture')
    } finally {
      setUploadingAvatar(false)
    }
  }

  const saveChanges = async () => {
    const found = {}
    if (!name.trim()) found.name = 'Full name is required.'
    if (phone.trim() && !/^[+\d][\d\s()-]{6,}$/.test(phone.trim())) {
      found.phone = 'Please enter a valid phone number.'
    }
    setErrors(found)
    if (Object.keys(found).length) return

    const parts = name.trim().split(/\s+/)
    const first_name = parts[0] || ''
    const last_name = parts.slice(1).join(' ') || null

    setSaving(true)
    try {
      await accountApi.updateMe({
        first_name,
        last_name,
        phone_number: phone.trim() || null,
      })
      await refreshUser()
      toast.success('Profile updated successfully')
    } catch (err) {
      toast.error(err.message || 'Unable to update profile')
    } finally {
      setSaving(false)
    }
  }

  const sendCode = async (e) => {
    e.preventDefault()
    if (!oldPassword.trim()) return setPasswordError('Please enter your current password.')
    setPasswordError('')
    setSendingCode(true)
    try {
      await authApi.forgotPassword({ email: user?.email })
      setOldPassword('')
      toast.success(`Password reset code sent to ${maskEmail(user?.email || '')}`)
    } catch (err) {
      setPasswordError(err.message || 'Unable to send reset code.')
    } finally {
      setSendingCode(false)
    }
  }

  const deleteAccount = async (password) => {
    try {
      await accountApi.deleteMe(password)
      setDeleteOpen(false)
      clearTokens()
      await logout()
      toast.success('Your account has been deleted.')
      navigate('/login')
    } catch (err) {
      toast.error(err.message || 'Could not delete account. Check your password.')
    }
  }

  return (
    <ProfileLayout>
      <ProfileCard className="sm:pt-10">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <h2 className="text-[20px] font-medium text-[#14151F] sm:text-[24px]">Profile Settings</h2>
            <p className="mt-1 truncate text-[15px] text-[#585C73] sm:text-[18px]">{user?.email}</p>
          </div>
          <button
            type="button"
            disabled={saving}
            onClick={saveChanges}
            className="h-[44px] shrink-0 cursor-pointer rounded-full bg-[#8CC63E] px-8 text-[13px] font-semibold text-white transition hover:brightness-95 disabled:opacity-60 sm:w-[175px] sm:px-0"
          >
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>

        <hr className="my-5 border-[#ECEDF1]" />

        <div className="flex flex-col gap-4 pb-2 sm:flex-row sm:items-start sm:gap-6 sm:pl-3">
          <div className="relative h-[94px] w-[94px] shrink-0">
            <img src={avatar} alt="Profile" className="h-full w-full rounded-[6px] object-cover" />
            <button
              type="button"
              disabled={uploadingAvatar}
              onClick={() => fileRef.current?.click()}
              aria-label="Change profile photo"
              className="absolute -bottom-1.5 -right-1.5 flex h-6 w-6 cursor-pointer items-center justify-center rounded-[4px] bg-white text-[#868AA0] shadow-[0_1px_4px_rgba(0,0,0,0.15)] transition hover:text-black disabled:opacity-50"
            >
              <Pencil size={11} />
            </button>
            <input ref={fileRef} type="file" accept="image/*" onChange={onPhoto} className="hidden" />
          </div>

          <div className="w-full max-w-[405px] space-y-3">
            <BoxedField
              id="name"
              label="Your Full Name"
              value={name}
              onChange={(e) => {
                setName(e.target.value)
                if (errors.name) setErrors((er) => ({ ...er, name: undefined }))
              }}
              autoComplete="name"
              placeholder="Full name"
              error={errors.name}
            />
            <BoxedField
              id="phone"
              label="Phone Number"
              type="tel"
              inputMode="tel"
              value={phone}
              onChange={(e) => {
                setPhone(e.target.value)
                if (errors.phone) setErrors((er) => ({ ...er, phone: undefined }))
              }}
              autoComplete="tel"
              placeholder="Phone number"
              error={errors.phone}
            />
          </div>
        </div>
      </ProfileCard>

      <ProfileCard>
        <h2 className="text-[18px] font-medium text-[#14151F] sm:text-[20px]">Update Password</h2>
        <p className="mt-4 text-[14px] font-medium text-[#868AA0] sm:text-[16px]">
          Please Enter Your Old Password. You’ll receive a reset code on {maskEmail(user?.email || '')}
        </p>
        <form onSubmit={sendCode} className="mt-4 max-w-[416px]">
          <label
            className={`flex h-[48px] items-center gap-3 rounded-[4px] border bg-white px-4 transition focus-within:border-[#8CC63E] ${
              passwordError ? 'border-[#E5252A]' : 'border-[#E3E5EA]'
            }`}
          >
            <span className="sr-only">Old password</span>
            <input
              type="password"
              autoComplete="current-password"
              value={oldPassword}
              onChange={(e) => {
                setOldPassword(e.target.value)
                setPasswordError('')
              }}
              placeholder="Old password"
              className="min-w-0 flex-1 bg-transparent text-[14px] text-[#14151F] outline-none placeholder:text-[#868AA0]"
            />
            <button
              type="submit"
              disabled={sendingCode}
              className="shrink-0 cursor-pointer text-[14px] font-medium text-[#3C4A7A] underline underline-offset-2 transition hover:text-black disabled:opacity-60"
            >
              {sendingCode ? 'Sending...' : 'Send Code'}
            </button>
          </label>
          {passwordError && <p className="mt-1 text-[12px] text-[#E5252A]">{passwordError}</p>}
        </form>
      </ProfileCard>

      <ProfileCard>
        <h2 className="text-[18px] font-medium text-[#14151F] sm:text-[20px]">Delete Account</h2>
        <div className="mt-4 flex flex-col gap-4 sm:mt-5 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-[14px] text-[#868AA0] sm:text-[16px]">It’ll permanently delete your account from Afriva.</p>
          <button
            type="button"
            onClick={() => setDeleteOpen(true)}
            className="h-[48px] shrink-0 cursor-pointer rounded-[4px] border border-[#E5252A] bg-white text-[16px] text-[#E5252A] transition hover:bg-[#E5252A] hover:text-white sm:w-[175px]"
          >
            Delete
          </button>
        </div>
      </ProfileCard>

      <DeleteAccountModal isOpen={deleteOpen} onClose={closeDelete} onConfirm={deleteAccount} />
    </ProfileLayout>
  )
}
