/**
 * QueueWordRow - Simple word row matching prototype
 *
 * Shows: word + (count) + skip button on hover
 */

import { useState, type CSSProperties, type ReactNode } from 'react'

export interface QueueWordRowProps {
  word: string
  senseCount: number
  isSelected?: boolean
  isLast?: boolean
  isPriority?: boolean
  onSelect: () => void
  onSkip?: () => void
  onRemovePriority?: () => void
}

const containerStyles: CSSProperties = {
  position: 'relative',
}

const rowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 14px',
  cursor: 'pointer',
  borderRadius: '4px',
  transition: 'background-color 0.15s ease',
}

const selectedStyles: CSSProperties = {
  backgroundColor: 'rgba(184, 92, 56, 0.12)',
}

const hoverStyles: CSSProperties = {
  backgroundColor: 'var(--color-surface-alt)',
}

const leftStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '10px',
  flex: 1,
  minWidth: 0,
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.15rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  whiteSpace: 'nowrap',
}

const countStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-tertiary)',
  flexShrink: 0,
}

const skipButtonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '28px',
  height: '28px',
  border: 'none',
  borderRadius: '4px',
  background: 'transparent',
  color: 'var(--color-ink-tertiary)',
  cursor: 'pointer',
  transition: 'opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease',
  flexShrink: 0,
}

const skipButtonHoverStyles: CSSProperties = {
  ...skipButtonStyles,
  background: 'rgba(0, 0, 0, 0.06)',
  color: 'var(--color-ink)',
}

// Divider matching prototype style
const dividerStyles: CSSProperties = {
  position: 'absolute',
  bottom: 0,
  left: '12px',
  right: '12px',
  height: '1px',
  pointerEvents: 'none',
}

function SkipIcon(): ReactNode {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M6 5.5L15 12L6 18.5V5.5Z" fill="currentColor" />
      <path d="M17 6V18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

function CloseIcon(): ReactNode {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M6 6L18 18M6 18L18 6"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  )
}

export function QueueWordRow({
  word,
  senseCount,
  isSelected = false,
  isLast = false,
  isPriority = false,
  onSelect,
  onSkip,
  onRemovePriority,
}: QueueWordRowProps): ReactNode {
  const [isHovered, setIsHovered] = useState(false)
  const [isActionHovered, setIsActionHovered] = useState(false)

  const handleActionClick = (e: React.MouseEvent) => {
    e.stopPropagation()
    if (isPriority && onRemovePriority) {
      onRemovePriority()
    } else if (onSkip) {
      onSkip()
    }
  }

  const showActionButton = isPriority ? onRemovePriority : onSkip

  return (
    <div style={containerStyles}>
      <div
        style={{
          ...rowStyles,
          ...(isSelected ? selectedStyles : isHovered ? hoverStyles : {}),
          ...(isPriority ? { borderLeft: '3px solid var(--color-accent)' } : {}),
        }}
        onClick={onSelect}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        role="button"
        tabIndex={0}
        aria-selected={isSelected}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            onSelect()
          }
        }}
      >
        <div style={leftStyles}>
          <span style={wordStyles}>{word}</span>
          <span style={countStyles}>({senseCount})</span>
        </div>

        {showActionButton && (
          <button
            type="button"
            onClick={handleActionClick}
            onMouseEnter={() => setIsActionHovered(true)}
            onMouseLeave={() => setIsActionHovered(false)}
            style={{
              ...(isActionHovered ? skipButtonHoverStyles : skipButtonStyles),
              opacity: isHovered ? 1 : 0,
            }}
            aria-label={isPriority ? `Remove ${word} from priority` : `Skip ${word}`}
          >
            {isPriority ? <CloseIcon /> : <SkipIcon />}
          </button>
        )}
      </div>

      {!isLast && (
        <svg viewBox="0 0 300 1" preserveAspectRatio="none" style={dividerStyles}>
          <path
            d="M 0 0.5 Q 50 0.3, 100 0.6 Q 150 0.4, 200 0.55 Q 250 0.35, 300 0.5"
            stroke="#e5ddd0"
            strokeWidth="1"
            fill="none"
          />
        </svg>
      )}
    </div>
  )
}
