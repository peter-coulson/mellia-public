import { motion } from 'framer-motion'
import type { CSSProperties } from 'react'

interface OAuthButtonProps {
  onClick: () => void
  loading?: boolean
}

const buttonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '12px',
  width: '100%',
  height: '48px',
  padding: '0 16px',
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 600,
  borderRadius: 'var(--radius-md)',
  border: 'var(--border-light)',
  backgroundColor: 'var(--color-surface)',
  color: 'var(--color-ink)',
  cursor: 'pointer',
  transition: 'background-color 0.15s ease, border-color 0.15s ease',
}

const disabledStyles: CSSProperties = {
  opacity: 0.5,
  cursor: 'not-allowed',
}

const spinnerStyles: CSSProperties = {
  animation: 'spin 1s linear infinite',
}

const spinnerKeyframes = `
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
`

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

function LoadingSpinner() {
  return (
    <>
      <style>{spinnerKeyframes}</style>
      <svg
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        style={spinnerStyles}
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

export function GoogleButton({ onClick, loading = false }: OAuthButtonProps) {
  const isDisabled = loading

  return (
    <motion.button
      type="button"
      onClick={onClick}
      disabled={isDisabled}
      style={{
        ...buttonStyles,
        ...(isDisabled ? disabledStyles : {}),
      }}
      whileTap={isDisabled ? undefined : { scale: 0.98 }}
      whileHover={
        isDisabled
          ? undefined
          : {
              backgroundColor: 'var(--color-paper)',
            }
      }
      aria-busy={loading}
    >
      {loading ? <LoadingSpinner /> : <GoogleIcon />}
      Continue with Google
    </motion.button>
  )
}
