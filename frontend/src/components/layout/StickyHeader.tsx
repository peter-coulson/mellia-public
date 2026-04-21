import type { CSSProperties, ReactNode } from 'react'

export interface StickyHeaderProps {
  children: ReactNode
  variant?: 'priority' | 'default'
}

/**
 * Sticky section header component.
 * Used for section labels like "PRIORITY" and "BASELINE" in card lists.
 */
export function StickyHeader({ children, variant = 'default' }: StickyHeaderProps): ReactNode {
  const isPriority = variant === 'priority'

  const baseStyles: CSSProperties = {
    position: 'sticky',
    top: 0,
    zIndex: 10,
    padding: '8px 16px',
    fontFamily: 'var(--font-body)',
    fontSize: '12px',
    fontWeight: 700,
    letterSpacing: '0.5px',
    textTransform: 'uppercase',
    backgroundColor: isPriority ? 'var(--color-accent-light)' : 'var(--color-surface)',
    color: isPriority ? 'var(--color-accent)' : 'var(--color-ink-tertiary)',
    borderBottom: 'var(--border-subtle)',
  }

  return (
    <div style={baseStyles} role="heading" aria-level={2} data-testid="sticky-header">
      {children}
    </div>
  )
}
