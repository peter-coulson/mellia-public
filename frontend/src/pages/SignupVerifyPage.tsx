import { useState, type CSSProperties, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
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

const cardTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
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
}

const emailStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  marginBottom: '8px',
}

const successStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-success)',
  textAlign: 'center',
  padding: '12px',
  background: 'rgba(107, 143, 113, 0.1)',
  borderRadius: 'var(--radius-md)',
  width: '100%',
}

const errorStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-error)',
  textAlign: 'center',
  padding: '12px',
  background: 'rgba(194, 93, 75, 0.08)',
  borderRadius: 'var(--radius-md)',
  width: '100%',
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
  fontSize: '1.2rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
}

const accentButtonInnerStyles: CSSProperties = {
  ...buttonInnerStyles,
  color: 'var(--color-accent)',
}

const linkButtonStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-accent)',
  fontWeight: 700,
  textDecoration: 'none',
  border: 'none',
  backgroundColor: 'transparent',
  cursor: 'pointer',
  padding: '8px',
  marginTop: '8px',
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

export default function SignupVerifyPage(): ReactNode {
  const navigate = useNavigate()
  const { pendingEmail, resendConfirmation, isLoading, error, clearError } = useAuthStore()
  const [resendSuccess, setResendSuccess] = useState(false)

  const handleResend = async () => {
    if (!pendingEmail) return

    clearError()
    setResendSuccess(false)

    try {
      await resendConfirmation(pendingEmail)
      setResendSuccess(true)
    } catch {
      // Error is handled in store
    }
  }

  const handleStartOver = () => {
    void navigate('/signup')
  }

  // If no pending email, show go to signup
  if (!pendingEmail) {
    return (
      <div style={containerStyles}>
        <PaperBackground />
        <div style={contentStyles}>
          <h1 style={titleStyles}>Mellia</h1>

          <div style={{ width: '100%' }}>
            <wired-card elevation="2">
              <div style={cardInnerStyles}>
                <p style={descriptionStyles}>no email address found</p>
                <button
                  type="button"
                  onClick={handleStartOver}
                  style={{
                    border: 'none',
                    background: 'none',
                    padding: 0,
                    cursor: 'pointer',
                    width: '100%',
                  }}
                >
                  <wired-card elevation="1">
                    <div style={accentButtonInnerStyles}>go to sign up</div>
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
              <div style={iconContainerStyles}>
                <EmailIcon />
              </div>

              <h2 style={cardTitleStyles}>check your email</h2>
              <p style={descriptionStyles}>we sent a verification link to</p>
              <p style={emailStyles}>{pendingEmail}</p>

              {resendSuccess && <p style={successStyles}>verification email sent!</p>}
              {error && <p style={errorStyles}>{error}</p>}

              <button
                type="button"
                onClick={() => void handleResend()}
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
                    {isLoading ? 'sending...' : "didn't receive it? resend"}
                  </div>
                </wired-card>
              </button>

              <button type="button" onClick={handleStartOver} style={linkButtonStyles}>
                wrong email? start over
              </button>
            </div>
          </wired-card>
        </div>
      </div>
    </div>
  )
}
