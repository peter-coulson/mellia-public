/**
 * PricingCard - Shared pricing card component
 *
 * Used on both the landing page and subscribe page.
 * Supports selectable mode for the subscribe page.
 */

import { type CSSProperties, type ReactNode } from 'react'
import { SketchyCard } from '@/components/sketchy'

// ============================================
// Styles
// ============================================

const cardWrapperStyles: CSSProperties = {
  position: 'relative',
}

const cardWrapperSelectableStyles: CSSProperties = {
  ...cardWrapperStyles,
  cursor: 'pointer',
  transition: 'transform 0.15s ease-out',
}

const cardWrapperSelectedStyles: CSSProperties = {
  ...cardWrapperSelectableStyles,
  transform: 'scale(1.02)',
}

const cardContentStyles: CSSProperties = {
  padding: '24px 20px',
  minHeight: '180px',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  textAlign: 'center',
}

const marginNoteStyles: CSSProperties = {
  position: 'absolute',
  bottom: '0',
  left: '50%',
  transform: 'translateX(-50%) translateY(100%) rotate(-1deg)',
  fontFamily: 'var(--font-handwritten)',
  fontSize: 'clamp(1.2rem, 2.25vw, 1.45rem)',
  fontWeight: 600,
  color: 'var(--color-accent)',
  zIndex: 10,
  whiteSpace: 'nowrap',
  paddingTop: '6px',
}

const priceContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'baseline',
  gap: '8px',
  justifyContent: 'center',
}

const strikethroughPriceStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.25rem',
  color: 'var(--color-ink-tertiary)',
  textDecoration: 'line-through',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.4rem',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  margin: '0 0 8px 0',
}

const priceStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '2.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  lineHeight: 1.1,
}

const periodStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.05rem',
  color: 'var(--color-ink-tertiary)',
  margin: '4px 0 0 0',
}

const selectedIndicatorStyles: CSSProperties = {
  width: '20px',
  height: '20px',
  borderRadius: '50%',
  border: '2px solid var(--color-accent)',
  backgroundColor: 'var(--color-accent)',
  marginTop: '12px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}

const unselectedIndicatorStyles: CSSProperties = {
  ...selectedIndicatorStyles,
  backgroundColor: 'transparent',
}

// ============================================
// Components
// ============================================

function CheckIcon(): ReactNode {
  return (
    <svg
      width="12"
      height="12"
      viewBox="0 0 24 24"
      fill="none"
      stroke="white"
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <polyline points="20 6 9 17 4 12" />
    </svg>
  )
}

// ============================================
// Types
// ============================================

export type PlanType = 'monthly' | 'yearly'

interface PricingCardProps {
  type: PlanType
  /** Whether this card is selectable (shows selection indicator, hover effects) */
  selectable?: boolean
  /** Whether this card is currently selected (only used when selectable=true) */
  selected?: boolean
  /** Click handler (only used when selectable=true) */
  onSelect?: () => void
  /** Whether the card is disabled (e.g., price not loaded) */
  disabled?: boolean
  /** Compact mode with smaller fonts for landing page display */
  compact?: boolean
}

// ============================================
// Main Component
// ============================================

export function PricingCard({
  type,
  selectable = false,
  selected = false,
  onSelect,
  disabled = false,
  compact = false,
}: PricingCardProps): ReactNode {
  const isMonthly = type === 'monthly'
  const isAnnual = !isMonthly

  // Determine wrapper styles based on mode
  let wrapperStyle: CSSProperties
  if (selectable) {
    wrapperStyle = {
      ...(selected ? cardWrapperSelectedStyles : cardWrapperSelectableStyles),
      opacity: disabled ? 0.5 : 1,
    }
  } else {
    wrapperStyle = cardWrapperStyles
  }

  // Annual always gets elevation 2, monthly gets 1 (or 2 if selected)
  const elevation = isAnnual ? 2 : selected ? 2 : 1

  const handleClick = selectable && !disabled ? onSelect : undefined
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (selectable && !disabled && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault()
      onSelect?.()
    }
  }

  // Compact mode overrides for landing page
  const currentLabelStyles: CSSProperties = compact
    ? { ...labelStyles, fontSize: '1.2rem' }
    : labelStyles
  const currentPriceStyles: CSSProperties = compact
    ? { ...priceStyles, fontSize: '2rem' }
    : priceStyles
  const currentStrikethroughStyles: CSSProperties = compact
    ? { ...strikethroughPriceStyles, fontSize: '1.1rem' }
    : strikethroughPriceStyles
  const currentPeriodStyles: CSSProperties = compact
    ? { ...periodStyles, fontSize: '0.95rem' }
    : periodStyles
  const currentMarginNoteStyles: CSSProperties = compact
    ? { ...marginNoteStyles, fontSize: '1.1rem' }
    : marginNoteStyles

  return (
    <div
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      role={selectable ? 'button' : undefined}
      tabIndex={selectable && !disabled ? 0 : undefined}
      style={wrapperStyle}
    >
      {isAnnual && <span style={currentMarginNoteStyles}>(three months free)</span>}
      <SketchyCard elevation={elevation}>
        <div style={cardContentStyles}>
          <p style={currentLabelStyles}>{isMonthly ? 'Monthly' : 'Annual'}</p>
          <div style={priceContainerStyles}>
            {isAnnual && <span style={currentStrikethroughStyles}>$95.88</span>}
            <p style={currentPriceStyles}>{isMonthly ? '$7.99' : '$71.99'}</p>
          </div>
          <p style={currentPeriodStyles}>USD / {isMonthly ? 'month' : 'year'}</p>
          {selectable && (
            <div style={selected ? selectedIndicatorStyles : unselectedIndicatorStyles}>
              {selected && <CheckIcon />}
            </div>
          )}
        </div>
      </SketchyCard>
    </div>
  )
}
