import { useEffect, useState } from 'react'
import Modal from '../common/Modal'

export default function DeleteAccountModal({ isOpen, onClose, onConfirm }) {
  const [password, setPassword] = useState('')

  // Start empty every time the popup opens.
  useEffect(() => {
    if (isOpen) setPassword('')
  }, [isOpen])

  const canDelete = password.trim().length > 0

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Delete Account" maxWidthClass="max-w-[640px]">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          if (canDelete) onConfirm(password)
        }}
      >
        <p className="text-center text-[16px] text-[#D32F2F] sm:text-[19px]">Your Account will be deleted permanently</p>
        <p className="mt-1.5 text-center text-[15px] text-[#868AA0] sm:text-[19px]">
          Are you sure you want to delete your account?
        </p>

        <label htmlFor="delete-password" className="sr-only">Current Password</label>
        <input
          id="delete-password"
          type="password"
          autoComplete="current-password"
          autoFocus
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Current Password"
          className="mt-8 h-[56px] w-full rounded-[8px] border border-[#E3E5EA] px-5 text-[16px] text-black outline-none transition placeholder:font-semibold placeholder:text-[#868AA0] focus:border-[#D32F2F]/60 sm:h-[60px]"
        />

        <button
          type="submit"
          disabled={!canDelete}
          className="mt-5 h-[56px] w-full cursor-pointer rounded-[8px] bg-[#D32F2F] text-[16px] text-white transition hover:bg-[#B71C1C] disabled:cursor-not-allowed disabled:bg-[#DADADA] sm:h-[60px] sm:text-[19px]"
        >
          Yes, Delete my Account
        </button>
      </form>
    </Modal>
  )
}
