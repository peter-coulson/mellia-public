import type { CSSProperties, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { AuthLayout } from '@/components/auth/AuthLayout'
import { Button } from '@/components/base/Button'

const contentStyles: CSSProperties = {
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

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.75rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  marginBottom: '12px',
}

const descriptionStyles: CSSProperties = {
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

export default function SignupConfirmPage(): ReactNode {
  const navigate = useNavigate()

  const handleGetStarted = (): void => {
    void navigate('/')
  }

  return (
    <AuthLayout>
      <div style={contentStyles}>
        <div style={iconContainerStyles}>
          <CheckmarkIcon />
        </div>

        <h1 style={titleStyles}>Email Verified!</h1>
        <p style={descriptionStyles}>Your account is ready to use</p>

        <div style={buttonContainerStyles}>
          <Button variant="primary" size="lg" onClick={handleGetStarted}>
            Get Started
          </Button>
        </div>
      </div>
    </AuthLayout>
  )
}
