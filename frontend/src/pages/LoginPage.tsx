import {
  useState,
  type CSSProperties,
  type ReactNode,
  type FormEvent,
  type ChangeEvent,
} from 'react'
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
   TITLE STYLES - Matches sidebar brand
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
   CARD STYLES - Matches CreatePage
   ======================================== */

const cardInnerStyles: CSSProperties = {
  padding: '24px',
  display: 'flex',
  flexDirection: 'column',
  gap: '20px',
}

/* ========================================
   INPUT STYLES - Notebook style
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
   BUTTON STYLES - Handwritten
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
  color: 'var(--color-ink)',
}

const primaryButtonInnerStyles: CSSProperties = {
  ...buttonInnerStyles,
  color: 'var(--color-accent)',
}

/* ========================================
   DIVIDER STYLES
   ======================================== */

const dividerContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  width: '100%',
}

const dividerLineStyles: CSSProperties = {
  flex: 1,
  height: '1px',
  background: 'var(--color-border)',
}

const dividerTextStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 500,
  color: 'var(--color-ink-tertiary)',
}

/* ========================================
   LINK STYLES
   ======================================== */

const forgotPasswordStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-accent)',
  fontWeight: 700,
  textDecoration: 'none',
  textAlign: 'right',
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

/* ========================================
   ERROR STYLES
   ======================================== */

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
   ICONS
   ======================================== */

function GoogleIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M19.6 10.23c0-.68-.06-1.36-.17-2.02H10v3.83h5.38a4.6 4.6 0 01-2 3.02v2.5h3.24c1.89-1.74 2.98-4.3 2.98-7.33z"
        fill="#4285F4"
      />
      <path
        d="M10 20c2.7 0 4.96-.89 6.62-2.42l-3.24-2.5c-.89.6-2.04.95-3.38.95-2.6 0-4.8-1.76-5.58-4.12H1.07v2.58A9.99 9.99 0 0010 20z"
        fill="#34A853"
      />
      <path
        d="M4.42 11.91a5.94 5.94 0 010-3.82V5.51H1.07a9.99 9.99 0 000 8.98l3.35-2.58z"
        fill="#FBBC05"
      />
      <path
        d="M10 3.96a5.42 5.42 0 013.84 1.5l2.87-2.87A9.63 9.63 0 0010 0 9.99 9.99 0 001.07 5.51l3.35 2.58c.78-2.36 2.98-4.13 5.58-4.13z"
        fill="#EA4335"
      />
    </svg>
  )
}

const spinnerKeyframes = `
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
`

function LoadingSpinner() {
  return (
    <>
      <style>{spinnerKeyframes}</style>
      <svg
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        style={{ animation: 'spin 1s linear infinite' }}
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="2" strokeOpacity="0.2" />
        <path
          d="M12 2a10 10 0 0 1 10 10"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    </>
  )
}

interface FormErrors {
  email?: string
  password?: string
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
  return undefined
}

export default function LoginPage(): ReactNode {
  const navigate = useNavigate()
  const { signIn, signInWithGoogle, devLogin, isLoading, error, clearError, isDevMode } =
    useAuthStore()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [formErrors, setFormErrors] = useState<FormErrors>({})
  const [touched, setTouched] = useState<Record<string, boolean>>({})
  const [loadingGoogle, setLoadingGoogle] = useState(false)

  const handleDevLogin = () => {
    devLogin()
    void navigate('/')
  }

  const handleGoogleSignIn = async () => {
    clearError()
    setLoadingGoogle(true)
    try {
      await signInWithGoogle()
    } catch {
      // Error is handled in store
    } finally {
      setLoadingGoogle(false)
    }
  }

  const validateForm = (): boolean => {
    const errors: FormErrors = {
      email: validateEmail(email),
      password: validatePassword(password),
    }
    setFormErrors(errors)
    return !errors.email && !errors.password
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    clearError()
    setTouched({ email: true, password: true })

    if (!validateForm()) {
      return
    }

    try {
      await signIn(email, password)
      void navigate('/')
    } catch {
      // Error is handled in store
    }
  }

  const handleEmailChange = (e: ChangeEvent<HTMLInputElement>) => {
    setEmail(e.target.value)
    if (touched.email) {
      setFormErrors((prev) => ({ ...prev, email: validateEmail(e.target.value) }))
    }
  }

  const handlePasswordChange = (e: ChangeEvent<HTMLInputElement>) => {
    setPassword(e.target.value)
    if (touched.password) {
      setFormErrors((prev) => ({ ...prev, password: validatePassword(e.target.value) }))
    }
  }

  const isFormLoading = isLoading || loadingGoogle

  return (
    <div style={containerStyles}>
      <PaperBackground />

      <div style={contentStyles}>
        {/* Title - Mellia */}
        <h1 style={titleStyles}>Mellia</h1>

        {/* Main card */}
        <div style={{ width: '100%' }}>
          <wired-card elevation="2">
            <div style={cardInnerStyles}>
              {/* Error message */}
              {error && <p style={errorStyles}>{error}</p>}

              {/* Google Sign In */}
              <button
                type="button"
                onClick={() => void handleGoogleSignIn()}
                disabled={isFormLoading}
                style={{
                  border: 'none',
                  background: 'none',
                  padding: 0,
                  cursor: isFormLoading ? 'not-allowed' : 'pointer',
                  opacity: isFormLoading ? 0.6 : 1,
                  width: '100%',
                }}
              >
                <wired-card elevation="1">
                  <div style={buttonInnerStyles}>
                    {loadingGoogle ? <LoadingSpinner /> : <GoogleIcon />}
                    continue with Google
                  </div>
                </wired-card>
              </button>

              {/* Divider */}
              <div style={dividerContainerStyles}>
                <div style={dividerLineStyles} />
                <span style={dividerTextStyles}>or</span>
                <div style={dividerLineStyles} />
              </div>

              {/* Email/Password Form */}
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
                        onChange={handleEmailChange}
                        placeholder="you@example.com"
                        autoComplete="email"
                        disabled={isFormLoading}
                        style={{
                          ...inputStyles,
                          opacity: isFormLoading ? 0.6 : 1,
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
                        onChange={handlePasswordChange}
                        placeholder="enter your password"
                        autoComplete="current-password"
                        disabled={isFormLoading}
                        style={{
                          ...inputStyles,
                          opacity: isFormLoading ? 0.6 : 1,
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

                {/* Forgot password link */}
                <Link to="/forgot-password" style={forgotPasswordStyles}>
                  forgot password?
                </Link>

                {/* Submit button */}
                <button
                  type="submit"
                  disabled={isFormLoading}
                  style={{
                    border: 'none',
                    background: 'none',
                    padding: 0,
                    cursor: isFormLoading ? 'not-allowed' : 'pointer',
                    opacity: isFormLoading ? 0.6 : 1,
                    width: '100%',
                  }}
                >
                  <wired-card elevation="1">
                    <div style={primaryButtonInnerStyles}>
                      {isLoading ? 'signing in...' : 'sign in'}
                    </div>
                  </wired-card>
                </button>
              </form>
            </div>
          </wired-card>
        </div>

        {/* Footer */}
        <p style={footerTextStyles}>
          don't have an account?{' '}
          <Link to="/signup" style={linkStyles}>
            sign up
          </Link>
        </p>

        {/* Dev login */}
        {isDevMode && (
          <div style={{ marginTop: '16px', width: '100%' }}>
            <div style={dividerContainerStyles}>
              <div style={dividerLineStyles} />
              <span style={dividerTextStyles}>dev</span>
              <div style={dividerLineStyles} />
            </div>
            <div style={{ marginTop: '12px' }}>
              <button
                type="button"
                onClick={handleDevLogin}
                style={{
                  border: 'none',
                  background: 'none',
                  padding: 0,
                  cursor: 'pointer',
                  width: '100%',
                }}
              >
                <wired-card elevation="1">
                  <div style={buttonInnerStyles}>dev login (test user)</div>
                </wired-card>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
