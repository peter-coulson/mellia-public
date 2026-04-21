import { useState, type CSSProperties, type ReactNode, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { AuthLayout } from '@/components/auth/AuthLayout'
import { Button } from '@/components/base/Button'
import { PasswordInput } from '@/components/base/PasswordInput'
import { useAuthStore } from '@/stores/authStore'

const contentStyles: CSSProperties = {
  width: '100%',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.75rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  marginBottom: '24px',
  textAlign: 'center',
}

const formStyles: CSSProperties = {
  width: '100%',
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
  marginBottom: '16px',
  width: '100%',
}

// Success state styles
const successContentStyles: CSSProperties = {
  width: '100%',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  textAlign: 'center',
}

const iconContainerStyles: CSSProperties = {
  width: '80px',
  height: '80px',
  borderRadius: '50%',
  backgroundColor: 'rgba(107, 143, 113, 0.15)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  marginBottom: '24px',
}

const successTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.75rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  marginBottom: '12px',
}

const successDescriptionStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  color: 'var(--color-ink-tertiary)',
  lineHeight: 1.5,
  margin: 0,
  marginBottom: '32px',
}

const buttonContainerStyles: CSSProperties = {
  width: '100%',
}

function CheckmarkIcon() {
  return (
    <svg width="40" height="40" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path
        d="M33.33 12L15 30.33L6.67 22"
        stroke="var(--color-success)"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

interface FormErrors {
  password?: string
  confirmPassword?: string
}

function validatePassword(password: string): string | undefined {
  if (!password) {
    return 'Password is required'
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

export default function ResetPasswordPage(): ReactNode {
  const navigate = useNavigate()
  const { updatePassword, isLoading, error, clearError } = useAuthStore()

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [formErrors, setFormErrors] = useState<FormErrors>({})
  const [touched, setTouched] = useState<Record<string, boolean>>({})
  const [success, setSuccess] = useState(false)

  const validateForm = (): boolean => {
    const errors: FormErrors = {
      password: validatePassword(password),
      confirmPassword: validateConfirmPassword(password, confirmPassword),
    }
    setFormErrors(errors)
    return !errors.password && !errors.confirmPassword
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()
    setTouched({ password: true, confirmPassword: true })

    if (!validateForm()) {
      return
    }

    try {
      await updatePassword(password)
      setSuccess(true)
    } catch {
      // Error is handled in store
    }
  }

  const handleContinue = () => {
    navigate('/login')
  }

  // Success state
  if (success) {
    return (
      <AuthLayout>
        <div style={successContentStyles}>
          <div style={iconContainerStyles}>
            <CheckmarkIcon />
          </div>

          <h1 style={successTitleStyles}>Password Updated!</h1>
          <p style={successDescriptionStyles}>
            Your password has been successfully updated. You can now sign in with your new password.
          </p>

          <div style={buttonContainerStyles}>
            <Button variant="primary" size="lg" onClick={handleContinue}>
              Continue
            </Button>
          </div>
        </div>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout>
      <div style={contentStyles}>
        <h1 style={titleStyles}>Reset Password</h1>

        {error && <p style={errorStyles}>{error}</p>}

        <form style={formStyles} onSubmit={handleSubmit} noValidate>
          <PasswordInput
            label="New Password"
            value={password}
            onChange={(value) => {
              setPassword(value)
              if (touched.password) {
                setFormErrors((prev) => ({
                  ...prev,
                  password: validatePassword(value),
                  ...(touched.confirmPassword
                    ? { confirmPassword: validateConfirmPassword(value, confirmPassword) }
                    : {}),
                }))
              }
            }}
            placeholder="Min. 8 characters"
            error={touched.password ? formErrors.password : undefined}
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
                  confirmPassword: validateConfirmPassword(password, value),
                }))
              }
            }}
            placeholder="Re-enter your password"
            error={touched.confirmPassword ? formErrors.confirmPassword : undefined}
            disabled={isLoading}
          />

          <Button variant="primary" size="lg" type="submit" loading={isLoading}>
            Update Password
          </Button>
        </form>
      </div>
    </AuthLayout>
  )
}
