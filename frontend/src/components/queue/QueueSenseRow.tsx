/**
 * QueueSenseRow - Simple sense row with just meaning + skip button
 *
 * Matches the prototype: just the sense text with skip on hover.
 */

import { useState, type CSSProperties, type ReactNode } from 'react'

export interface QueueSenseRowProps {
  translations: string[]
  isLast?: boolean
  onSkip?: () => void
}

const containerStyles: CSSProperties = {
  position: 'relative',
}

const rowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 14px',
  cursor: 'default',
  borderRadius: '4px',
  transition: 'background-color 0.15s ease',
}

const hoverStyles: CSSProperties = {
  backgroundColor: 'var(--color-surface-alt)',
}

const textStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  color: 'var(--color-ink)',
  margin: 0,
  flex: 1,
  minWidth: 0,
  lineHeight: 1.4,
}

const skipButtonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '24px',
  height: '24px',
  border: 'none',
  borderRadius: '4px',
  background: 'transparent',
  color: 'var(--color-ink-tertiary)',
  cursor: 'pointer',
  transition: 'opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease',
  flexShrink: 0,
  marginLeft: '8px',
}

const skipButtonHoverStyles: CSSProperties = {
  ...skipButtonStyles,
  background: 'rgba(0, 0, 0, 0.06)',
  color: 'var(--color-ink)',
}

// Simple divider matching prototype style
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
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M6 5.5L15 12L6 18.5V5.5Z" fill="currentColor" />
      <path d="M17 6V18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

export function QueueSenseRow({
  translations,
  isLast = false,
  onSkip,
}: QueueSenseRowProps): ReactNode {
  const [isHovered, setIsHovered] = useState(false)
  const [isSkipHovered, setIsSkipHovered] = useState(false)

  const displayText = translations.join(', ')

  return (
    <div style={containerStyles}>
      <div
        style={{
          ...rowStyles,
          ...(isHovered ? hoverStyles : {}),
        }}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
      >
        <span style={textStyles}>{displayText}</span>

        {onSkip && (
          <button
            type="button"
            onClick={onSkip}
            onMouseEnter={() => setIsSkipHovered(true)}
            onMouseLeave={() => setIsSkipHovered(false)}
            style={{
              ...(isSkipHovered ? skipButtonHoverStyles : skipButtonStyles),
              opacity: isHovered ? 1 : 0,
            }}
            aria-label="Skip sense"
          >
            <SkipIcon />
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
