/**
 * SketchyButton - Notebook-style button with wired-card border
 *
 * Uses wired-card for the hand-drawn border with handwritten text.
 */

import { type CSSProperties, type ReactNode } from 'react'
import { SketchyCard } from './SketchyCard'

export interface SketchyButtonProps {
  children: ReactNode
  onClick?: () => void
  disabled?: boolean
  className?: string
  size?: 'default' | 'large'
}

const buttonStyles: CSSProperties = {
  display: 'inline-block',
  cursor: 'pointer',
  border: 'none',
  background: 'none',
  padding: 0,
}

const disabledStyles: CSSProperties = {
  opacity: 0.5,
  cursor: 'not-allowed',
}

const innerStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  textAlign: 'center',
  whiteSpace: 'nowrap',
  textTransform: 'capitalize',
}

const sizeStyles: Record<'default' | 'large', CSSProperties> = {
  default: {
    padding: '12px 16px',
    fontSize: '1.2rem',
  },
  large: {
    padding: '24px 64px',
    fontSize: '1.5rem',
    fontFamily: 'var(--font-word)',
    color: 'var(--color-ink)',
  },
}

export function SketchyButton({
  children,
  onClick,
  disabled = false,
  className,
  size = 'default',
}: SketchyButtonProps): ReactNode {
  return (
    <button
      type="button"
      onClick={disabled ? undefined : onClick}
      disabled={disabled}
      className={className}
      style={{
        ...buttonStyles,
        ...(disabled ? disabledStyles : {}),
      }}
    >
      <SketchyCard
        elevation={1}
        style={{
          background: disabled ? 'var(--color-surface-alt)' : 'var(--color-surface)',
        }}
      >
        <div style={{ ...innerStyles, ...sizeStyles[size] }}>{children}</div>
      </SketchyCard>
    </button>
  )
}
