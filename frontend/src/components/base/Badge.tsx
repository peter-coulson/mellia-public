import type { ReactNode, CSSProperties } from 'react'

export interface BadgeProps {
  variant: 'pending' | 'learning' | 'active' | 'mature' | 'failed'
  children: ReactNode
  className?: string
}

const variantStyles: Record<BadgeProps['variant'], CSSProperties> = {
  pending: {
    backgroundColor: 'var(--color-ink-subtle)',
    color: 'var(--color-surface)',
  },
  learning: {
    backgroundColor: 'var(--color-learning)',
    color: 'var(--color-surface)',
  },
  active: {
    backgroundColor: 'var(--color-success)',
    color: 'var(--color-surface)',
  },
  mature: {
    backgroundColor: 'var(--color-warning)',
    color: 'var(--color-ink)',
  },
  failed: {
    backgroundColor: 'var(--color-error, #DC2626)',
    color: 'var(--color-surface)',
  },
}

const baseStyles: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '2px 8px',
  fontSize: '0.75rem',
  fontWeight: 600,
  lineHeight: 1.4,
  borderRadius: '9999px',
  whiteSpace: 'nowrap',
}

export function Badge({ variant, children, className }: BadgeProps) {
  return (
    <span className={className} style={{ ...baseStyles, ...variantStyles[variant] }} role="status">
      {children}
    </span>
  )
}
