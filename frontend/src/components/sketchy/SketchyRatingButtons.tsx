/**
 * SketchyRatingButtons - Hand-drawn rating buttons for SRS review
 *
 * Three buttons: Again, Hard, Good
 * Uses wired-card with handwritten Caveat font.
 */

import { type CSSProperties, type ReactNode } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { SketchyCard } from './SketchyCard'

export interface SketchyRatingButtonsProps {
  onRate: (rating: 1 | 2 | 3) => void
  disabled?: boolean
}

const containerStyles: CSSProperties = {
  display: 'flex',
  gap: '0.5rem',
  justifyContent: 'center',
  width: '100%',
  maxWidth: '340px',
}

const buttonStyles: CSSProperties = {
  flex: 1,
  border: 'none',
  background: 'none',
  padding: 0,
  cursor: 'pointer',
}

const disabledButtonStyles: CSSProperties = {
  ...buttonStyles,
  opacity: 0.4,
  cursor: 'not-allowed',
}

const innerStyles: CSSProperties = {
  padding: '12px 16px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  textAlign: 'center',
  whiteSpace: 'nowrap',
  textTransform: 'capitalize',
}

interface RatingButtonProps {
  label: string
  rating: 1 | 2 | 3
  onRate: (rating: 1 | 2 | 3) => void
  disabled?: boolean
}

function RatingButton({ label, rating, onRate, disabled }: RatingButtonProps): ReactNode {
  const prefersReducedMotion = useReducedMotion()

  return (
    <motion.button
      type="button"
      style={disabled ? disabledButtonStyles : buttonStyles}
      onClick={() => !disabled && onRate(rating)}
      disabled={disabled}
      whileHover={disabled ? undefined : { scale: 1.05 }}
      whileTap={disabled ? undefined : { scale: 0.95 }}
      transition={prefersReducedMotion ? { duration: 0 } : { duration: 0.1 }}
      aria-label={`Rate as ${label}`}
    >
      <SketchyCard
        elevation={1}
        style={{
          background: disabled ? 'var(--color-surface-alt)' : 'var(--color-surface)',
        }}
      >
        <div style={innerStyles}>{label}</div>
      </SketchyCard>
    </motion.button>
  )
}

export function SketchyRatingButtons({
  onRate,
  disabled = false,
}: SketchyRatingButtonsProps): ReactNode {
  return (
    <div style={containerStyles}>
      <RatingButton label="again" rating={1} onRate={onRate} disabled={disabled} />
      <RatingButton label="hard" rating={2} onRate={onRate} disabled={disabled} />
      <RatingButton label="good" rating={3} onRate={onRate} disabled={disabled} />
    </div>
  )
}
