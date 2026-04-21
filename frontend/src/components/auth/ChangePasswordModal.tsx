import { useState, type CSSProperties, type FormEvent } from 'react'
import { Modal } from '@/components/overlay/Modal'
import { Button } from '@/components/base/Button'
import { PasswordInput } from '@/components/base/PasswordInput'
import { supabase } from '@/lib/supabase'

interface ChangePasswordModalProps {
  isOpen: boolean
  onClose: () => void
}

const formStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '20px',
}

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  color: 'var(--color-error)',
  textAlign: 'center',
  padding: '12px',
  backgroundColor: 'rgba(194, 93, 75, 0.1)',
  borderRadius: 'var(--radius-md)',
  margin: 0,
}

const successStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  color: 'var(--color-success)',
  textAlign: 'center',
  padding: '12px',
  backgroundColor: 'rgba(107, 143, 113, 0.1)',
  borderRadius: 'var(--radius-md)',
  margin: 0,
}

interface FormErrors {
  currentPassword?: string
  newPassword?: string
  confirmPassword?: string
}

function validateCurrentPassword(password: string): string | undefined {
  if (!password) {
    return 'Current password is required'
  }
  return undefined
}

function validateNewPassword(password: string): string | undefined {
  if (!password) {
    return 'New password is required'
  }
  if (password.length < 8) {
    return 'Password must be at least 8 characters'
  }
  return undefined
}

function validateConfirmPassword(password: string, confirmPassword: string): string | undefined {
  if (!confirmPassword) {
    return 'Please confirm your password'
  }
  if (password !== confirmPassword) {
    return 'Passwords do not match'
  }
  return undefined
}

export function ChangePasswordModal({ isOpen, onClose }: ChangePasswordModalProps) {
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [formErrors, setFormErrors] = useState<FormErrors>({})
  const [touched, setTouched] = useState<Record<string, boolean>>({})
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const resetForm = () => {
    setCurrentPassword('')
    setNewPassword('')
    setConfirmPassword('')
    setFormErrors({})
    setTouched({})
    setError(null)
    setSuccess(false)
  }

  const handleClose = () => {
    resetForm()
    onClose()
  }

  const validateForm = (): boolean => {
    const errors: FormErrors = {
      currentPassword: validateCurrentPassword(currentPassword),
      newPassword: validateNewPassword(newPassword),
      confirmPassword: validateConfirmPassword(newPassword, confirmPassword),
    }
    setFormErrors(errors)
    return !errors.currentPassword && !errors.newPassword && !errors.confirmPassword
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(false)
    setTouched({ currentPassword: true, newPassword: true, confirmPassword: true })

    if (!validateForm()) {
      return
    }

    setIsLoading(true)

    try {
      // First, verify the current password by attempting to re-authenticate
      const {
        data: { user },
      } = await supabase.auth.getUser()

      if (!user?.email) {
        throw new Error('Unable to verify user')
      }

      // Try to sign in with current password to verify it
      const { error: signInError } = await supabase.auth.signInWithPassword({
        email: user.email,
        password: currentPassword,
      })

      if (signInError) {
        throw new Error('Current password is incorrect')
      }

      // Update to new password
      const { error: updateError } = await supabase.auth.updateUser({
        password: newPassword,
      })

      if (updateError) {
        throw updateError
      }

      setSuccess(true)
      // Close modal after a short delay
      setTimeout(() => {
        handleClose()
      }, 1500)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to update password'
      setError(message)
    } finally {
      setIsLoading(false)
    }
  }

  const footer = (
    <>
      <Button variant="ghost" size="md" onClick={handleClose} disabled={isLoading}>
        Cancel
      </Button>
      <Button
        variant="primary"
        size="md"
        type="submit"
        loading={isLoading}
        onClick={() => {
          const form = document.getElementById('change-password-form') as HTMLFormElement
          if (form) {
            form.requestSubmit()
          }
        }}
      >
        Update Password
      </Button>
    </>
  )

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Change Password" footer={footer}>
      {success && <p style={successStyles}>Password updated successfully!</p>}
      {error && <p style={errorStyles}>{error}</p>}

      <form id="change-password-form" style={formStyles} onSubmit={handleSubmit} noValidate>
        <PasswordInput
          label="Current Password"
          value={currentPassword}
          onChange={(value) => {
            setCurrentPassword(value)
            if (touched.currentPassword) {
              setFormErrors((prev) => ({
                ...prev,
                currentPassword: validateCurrentPassword(value),
              }))
            }
          }}
          placeholder="Enter current password"
          error={touched.currentPassword ? formErrors.currentPassword : undefined}
          disabled={isLoading}
        />

        <PasswordInput
          label="New Password"
          value={newPassword}
          onChange={(value) => {
            setNewPassword(value)
            if (touched.newPassword) {
              setFormErrors((prev) => ({
                ...prev,
                newPassword: validateNewPassword(value),
                ...(touched.confirmPassword
                  ? { confirmPassword: validateConfirmPassword(value, confirmPassword) }
                  : {}),
              }))
            }
          }}
          placeholder="Min. 8 characters"
          error={touched.newPassword ? formErrors.newPassword : undefined}
          disabled={isLoading}
        />

        <PasswordInput
          label="Confirm New Password"
          value={confirmPassword}
          onChange={(value) => {
            setConfirmPassword(value)
            if (touched.confirmPassword) {
              setFormErrors((prev) => ({
                ...prev,
                confirmPassword: validateConfirmPassword(newPassword, value),
              }))
            }
          }}
          placeholder="Re-enter new password"
          error={touched.confirmPassword ? formErrors.confirmPassword : undefined}
          disabled={isLoading}
        />
      </form>
    </Modal>
  )
}
