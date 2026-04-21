import type { CSSProperties, ReactNode } from 'react'
import 'wired-elements'

export interface ErrorStateProps {
  message: string
  onRetry?: () => void
  icon?: ReactNode
}

function DefaultErrorIcon() {
  return (
    <svg width="56" height="56" viewBox="0 0 56 56" fill="none" aria-hidden="true">
      {/* Hand-drawn circle with rough edges */}
      <path
        d="M 8 28 Q 8 12, 20 8 Q 28 6, 36 8 Q 48 12, 48 28 Q 48 44, 36 48 Q 28 50, 20 48 Q 8 44, 8 28 Z"
        fill="none"
        stroke="var(--color-error)"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
      {/* Exclamation mark */}
      <path d="M 28 16 L 28 32" stroke="var(--color-error)" strokeWidth="3" strokeLinecap="round" />
      <circle cx="28" cy="40" r="2.5" fill="var(--color-error)" />
    </svg>
  )
}

export function ErrorState({ message, onRetry, icon }: ErrorStateProps) {
  const containerStyles: CSSProperties = {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '48px 24px',
    textAlign: 'center',
    maxWidth: '420px',
    margin: '0 auto',
  }

  const cardInnerStyles: CSSProperties = {
    padding: '32px 24px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '16px',
  }

  const iconStyles: CSSProperties = {
    marginBottom: '4px',
    color: 'var(--color-error)',
  }

  const messageStyles: CSSProperties = {
    fontFamily: 'var(--font-content)',
    fontSize: '1rem',
    color: 'var(--color-ink-secondary)',
    lineHeight: 1.5,
    margin: 0,
  }

  const buttonWrapperStyles: CSSProperties = {
    marginTop: '8px',
    cursor: onRetry ? 'pointer' : 'default',
  }

  const buttonInnerStyles: CSSProperties = {
    padding: '10px 20px',
    fontFamily: 'var(--font-handwritten)',
    fontSize: '1.25rem',
    fontWeight: 600,
    color: 'var(--color-error)',
    textTransform: 'lowercase' as const,
  }

  return (
    <div style={containerStyles} role="alert">
      <wired-card
        elevation={2}
        style={{ width: '100%', background: 'var(--color-surface)' } as CSSProperties}
      >
        <div style={cardInnerStyles}>
          <div style={iconStyles}>{icon || <DefaultErrorIcon />}</div>
          <p style={messageStyles}>{message}</p>
          {onRetry && (
            <div
              style={buttonWrapperStyles}
              onClick={onRetry}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  onRetry()
                }
              }}
              role="button"
              tabIndex={0}
            >
              <wired-card
                elevation={1}
                style={{ background: 'var(--color-surface)' } as CSSProperties}
              >
                <div style={buttonInnerStyles}>try again</div>
              </wired-card>
            </div>
          )}
        </div>
      </wired-card>
    </div>
  )
}
