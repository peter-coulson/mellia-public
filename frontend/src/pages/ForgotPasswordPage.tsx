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

const descriptionStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  fontWeight: 500,
  color: 'var(--color-ink)',
  lineHeight: 1.5,
  margin: 0,
  textAlign: 'center',
}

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
   SUCCESS STATE STYLES
   ======================================== */

const successCardInnerStyles: CSSProperties = {
  padding: '32px 24px',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '16px',
  textAlign: 'center',
}

const iconContainerStyles: CSSProperties = {
  width: '80px',
  height: '80px',
  borderRadius: '50%',
  backgroundColor: 'var(--color-accent-light)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}

const successTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const emailStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
}

/* ========================================
   ICONS
   ======================================== */

function EmailIcon() {
  return (
    <svg width="40" height="40" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path
        d="M6.67 10H33.33C35.17 10 36.67 11.5 36.67 13.33V26.67C36.67 28.5 35.17 30 33.33 30H6.67C4.83 30 3.33 28.5 3.33 26.67V13.33C3.33 11.5 4.83 10 6.67 10Z"
        stroke="var(--color-accent)"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M36.67 13.33L20 21.67L3.33 13.33"
        stroke="var(--color-accent)"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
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

export default function ForgotPasswordPage(): ReactNode {
  const navigate = useNavigate()
  const { resetPassword, isLoading, error, clearError } = useAuthStore()

  const [email, setEmail] = useState('')
  const [emailError, setEmailError] = useState<string>()
  const [touched, setTouched] = useState(false)
  const [success, setSuccess] = useState(false)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()
    setTouched(true)

    const validationError = validateEmail(email)
    setEmailError(validationError)

    if (validationError) {
      return
    }

    try {
      await resetPassword(email)
      setSuccess(true)
    } catch {
      // Error is handled in store
    }
  }

  // Success state
  if (success) {
    return (
      <div style={containerStyles}>
        <PaperBackground />
        <div style={contentStyles}>
          <h1 style={titleStyles}>Mellia</h1>

          <div style={{ width: '100%' }}>
            <wired-card elevation="2">
              <div style={successCardInnerStyles}>
                <div style={iconContainerStyles}>
                  <EmailIcon />
                </div>
                <h2 style={successTitleStyles}>check your email</h2>
                <p style={descriptionStyles}>we sent a password reset link to</p>
                <p style={emailStyles}>{email}</p>

                <button
                  type="button"
                  onClick={() => void navigate('/login')}
                  style={{
                    border: 'none',
                    background: 'none',
                    padding: 0,
                    cursor: 'pointer',
                    width: '100%',
                  }}
                >
                  <wired-card elevation="1">
                    <div style={buttonInnerStyles}>back to sign in</div>
                  </wired-card>
                </button>
              </div>
            </wired-card>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div style={containerStyles}>
      <PaperBackground />

      <div style={contentStyles}>
        <h1 style={titleStyles}>Mellia</h1>

        <div style={{ width: '100%' }}>
          <wired-card elevation="2">
            <div style={cardInnerStyles}>
              <h2 style={{ ...successTitleStyles, textAlign: 'left' }}>forgot password</h2>
              <p style={{ ...descriptionStyles, textAlign: 'left' }}>
                enter your email and we'll send you a reset link
              </p>

              {error && <p style={errorStyles}>{error}</p>}

              <form
                onSubmit={(e) => void handleSubmit(e)}
                noValidate
                style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}
              >
                <div style={inputGroupStyles}>
                  <label style={labelStyles}>email</label>
                  <wired-card elevation="1">
                    <div style={inputInnerStyles}>
                      <input
                        type="email"
                        value={email}
                        onChange={(e) => {
                          setEmail(e.target.value)
                          if (touched) {
                            setEmailError(validateEmail(e.target.value))
                          }
                        }}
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
                  {touched && emailError && (
                    <span
                      style={{
                        fontFamily: 'var(--font-handwritten)',
                        fontSize: '1rem',
                        color: 'var(--color-error)',
                      }}
                    >
                      {emailError}
                    </span>
                  )}
                </div>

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
                      {isLoading ? 'sending...' : 'send reset link'}
                    </div>
                  </wired-card>
                </button>
              </form>
            </div>
          </wired-card>
        </div>

        <p style={footerTextStyles}>
          remember your password?{' '}
          <Link to="/login" style={linkStyles}>
            sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
