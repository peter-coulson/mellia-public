import { useState, type CSSProperties, type ReactNode, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { PaperBackground } from '@/components/background/PaperBackground'
import { useAuthStore } from '@/stores/authStore'
import 'wired-elements'

/* ========================================
   CONTAINER STYLES
   ======================================== */

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '100dvh',
  padding: '24px',
  backgroundColor: 'var(--color-background)',
  position: 'relative',
}

const contentStyles: CSSProperties = {
  width: '100%',
  maxWidth: '380px',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  position: 'relative',
  zIndex: 1,
}

/* ========================================
   TITLE STYLES
   ======================================== */

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '2.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  marginBottom: '2rem',
  textAlign: 'center',
}

/* ========================================
   CARD STYLES
   ======================================== */

const cardInnerStyles: CSSProperties = {
  padding: '24px',
  display: 'flex',
  flexDirection: 'column',
  gap: '20px',
}

const cardTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

/* ========================================
   INPUT STYLES
   ======================================== */

const inputGroupStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '6px',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
}

const inputInnerStyles: CSSProperties = {
  padding: '12px 14px',
}

const inputStyles: CSSProperties = {
  width: '100%',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.25rem',
  color: 'var(--color-ink)',
  background: 'transparent',
  border: 'none',
  outline: 'none',
}

/* ========================================
   BUTTON STYLES
   ======================================== */

const buttonInnerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '12px',
  padding: '14px 20px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.3rem',
  fontWeight: 700,
  color: 'var(--color-accent)',
}

/* ========================================
   TEXT STYLES
   ======================================== */

const footerTextStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 500,
  color: 'var(--color-ink)',
  textAlign: 'center',
  marginTop: '20px',
}

const linkStyles: CSSProperties = {
  color: 'var(--color-accent)',
  fontWeight: 700,
  textDecoration: 'none',
}

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-error)',
  textAlign: 'center',
  padding: '12px',
  background: 'rgba(194, 93, 75, 0.08)',
  borderRadius: 'var(--radius-md)',
}

/* ========================================
   VALIDATION
   ======================================== */

interface FormErrors {
  email?: string
  password?: string
  confirmPassword?: string
}

function validateEmail(email: string): string | undefined {
  if (!email) {
    return 'Email is required'
  }
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailRegex.test(email)) {
    return 'Please enter a valid email address'
  }
  return undefined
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

export default function SignupPage(): ReactNode {
  const navigate = useNavigate()
  const { signUp, isLoading, error, clearError, setPendingEmail } = useAuthStore()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [formErrors, setFormErrors] = useState<FormErrors>({})
  const [touched, setTouched] = useState<Record<string, boolean>>({})

  const validateForm = (): boolean => {
    const errors: FormErrors = {
      email: validateEmail(email),
      password: validatePassword(password),
      confirmPassword: validateConfirmPassword(password, confirmPassword),
    }
    setFormErrors(errors)
    return !errors.email && !errors.password && !errors.confirmPassword
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()
    setTouched({ email: true, password: true, confirmPassword: true })

    if (!validateForm()) {
      return
    }

    try {
      await signUp(email, password)
      setPendingEmail(email)
      void navigate('/signup/verify')
    } catch {
      // Error is handled in store
    }
  }

  const handleEmailChange = (value: string) => {
    setEmail(value)
    if (touched.email) {
      setFormErrors((prev) => ({ ...prev, email: validateEmail(value) }))
    }
  }

  const handlePasswordChange = (value: string) => {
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
  }

  const handleConfirmPasswordChange = (value: string) => {
    setConfirmPassword(value)
    if (touched.confirmPassword) {
      setFormErrors((prev) => ({
        ...prev,
        confirmPassword: validateConfirmPassword(password, value),
      }))
    }
  }

  return (
    <div style={containerStyles}>
      <PaperBackground />

      <div style={contentStyles}>
        <h1 style={titleStyles}>Mellia</h1>

        <div style={{ width: '100%' }}>
          <wired-card elevation="2">
            <div style={cardInnerStyles}>
              <h2 style={cardTitleStyles}>create account</h2>

              {error && <p style={errorStyles}>{error}</p>}

              <form
                onSubmit={(e) => void handleSubmit(e)}
                noValidate
                style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}
              >
                {/* Email */}
                <div style={inputGroupStyles}>
                  <label style={labelStyles}>email</label>
                  <wired-card elevation="1">
                    <div style={inputInnerStyles}>
                      <input
                        type="email"
                        value={email}
                        onChange={(e) => handleEmailChange(e.target.value)}
                        placeholder="you@example.com"
                        autoComplete="email"
                        disabled={isLoading}
                        style={{
                          ...inputStyles,
                          opacity: isLoading ? 0.6 : 1,
                        }}
                      />
                    </div>
                  </wired-card>
                  {touched.email && formErrors.email && (
                    <span
                      style={{
                        fontFamily: 'var(--font-handwritten)',
                        fontSize: '1rem',
                        color: 'var(--color-error)',
                      }}
                    >
                      {formErrors.email}
                    </span>
                  )}
                </div>

                {/* Password */}
                <div style={inputGroupStyles}>
                  <label style={labelStyles}>password</label>
                  <wired-card elevation="1">
                    <div style={inputInnerStyles}>
                      <input
                        type="password"
                        value={password}
                        onChange={(e) => handlePasswordChange(e.target.value)}
                        placeholder="min. 8 characters"
                        autoComplete="new-password"
                        disabled={isLoading}
                        style={{
                          ...inputStyles,
                          opacity: isLoading ? 0.6 : 1,
                        }}
                      />
                    </div>
                  </wired-card>
                  {touched.password && formErrors.password && (
                    <span
                      style={{
                        fontFamily: 'var(--font-handwritten)',
                        fontSize: '1rem',
                        color: 'var(--color-error)',
                      }}
                    >
                      {formErrors.password}
                    </span>
                  )}
                </div>

                {/* Confirm Password */}
                <div style={inputGroupStyles}>
                  <label style={labelStyles}>confirm password</label>
                  <wired-card elevation="1">
                    <div style={inputInnerStyles}>
                      <input
                        type="password"
                        value={confirmPassword}
                        onChange={(e) => handleConfirmPasswordChange(e.target.value)}
                        placeholder="re-enter your password"
                        autoComplete="new-password"
                        disabled={isLoading}
                        style={{
                          ...inputStyles,
                          opacity: isLoading ? 0.6 : 1,
                        }}
                      />
                    </div>
                  </wired-card>
                  {touched.confirmPassword && formErrors.confirmPassword && (
                    <span
                      style={{
                        fontFamily: 'var(--font-handwritten)',
                        fontSize: '1rem',
                        color: 'var(--color-error)',
                      }}
                    >
                      {formErrors.confirmPassword}
                    </span>
                  )}
                </div>

                {/* Submit button */}
                <button
                  type="submit"
                  disabled={isLoading}
                  style={{
                    border: 'none',
                    background: 'none',
                    padding: 0,
                    cursor: isLoading ? 'not-allowed' : 'pointer',
                    opacity: isLoading ? 0.6 : 1,
                    width: '100%',
                  }}
                >
                  <wired-card elevation="1">
                    <div style={buttonInnerStyles}>
                      {isLoading ? 'creating account...' : 'create account'}
                    </div>
                  </wired-card>
                </button>
              </form>
            </div>
          </wired-card>
        </div>

        <p style={footerTextStyles}>
          already have an account?{' '}
          <Link to="/login" style={linkStyles}>
            sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
