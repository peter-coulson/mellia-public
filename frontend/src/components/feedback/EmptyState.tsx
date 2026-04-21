import type { ReactNode, CSSProperties } from 'react'
import 'wired-elements'

export interface EmptyStateProps {
  icon?: ReactNode
  title: string
  description?: string
  action?: {
    label: string
    onClick: () => void
  }
  /** When true, fills the parent container width instead of using fixed maxWidth */
  fullWidth?: boolean
}

export function EmptyState({ icon, title, description, action, fullWidth }: EmptyStateProps) {
  const containerStyles: CSSProperties = {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: fullWidth ? '24px 0' : '48px 24px',
    textAlign: 'center',
    width: fullWidth ? '100%' : undefined,
    maxWidth: fullWidth ? undefined : '420px',
    margin: fullWidth ? undefined : '0 auto',
  }

  const cardInnerStyles: CSSProperties = {
    padding: '32px 24px',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '12px',
  }

  const iconStyles: CSSProperties = {
    marginBottom: '4px',
    color: 'var(--color-ink-subtle)',
  }

  const titleStyles: CSSProperties = {
    fontFamily: 'var(--font-word)',
    fontSize: '1.35rem',
    fontWeight: 600,
    color: 'var(--color-ink)',
    margin: 0,
  }

  const descriptionStyles: CSSProperties = {
    fontFamily: 'var(--font-content)',
    fontSize: '0.95rem',
    color: 'var(--color-ink-tertiary)',
    lineHeight: 1.5,
    margin: 0,
  }

  const buttonWrapperStyles: CSSProperties = {
    marginTop: '12px',
    cursor: action ? 'pointer' : 'default',
  }

  const buttonInnerStyles: CSSProperties = {
    padding: '10px 20px',
    fontFamily: 'var(--font-handwritten)',
    fontSize: '1.25rem',
    fontWeight: 600,
    color: 'var(--color-ink-secondary)',
    textTransform: 'lowercase' as const,
  }

  return (
    <div style={containerStyles} role="status">
      <wired-card
        elevation={2}
        style={{ width: '100%', background: 'var(--color-surface)' } as CSSProperties}
      >
        <div style={cardInnerStyles}>
          {icon && <div style={iconStyles}>{icon}</div>}
          <h3 style={titleStyles}>{title}</h3>
          {description && <p style={descriptionStyles}>{description}</p>}
          {action && (
            <div
              style={buttonWrapperStyles}
              onClick={action.onClick}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  action.onClick()
                }
              }}
              role="button"
              tabIndex={0}
            >
              <wired-card
                elevation={1}
                style={{ background: 'var(--color-surface)' } as CSSProperties}
              >
                <div style={buttonInnerStyles}>{action.label}</div>
              </wired-card>
            </div>
          )}
        </div>
      </wired-card>
    </div>
  )
}
