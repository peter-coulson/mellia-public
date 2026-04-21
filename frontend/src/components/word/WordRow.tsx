import { type CSSProperties, type ReactNode } from 'react'
import { motion } from 'framer-motion'

export interface WordRowProps {
  word: string
  senseCount: number
  isSelected?: boolean
  onSelect: () => void
  onSkip?: () => void
  onRestore?: () => void
  showSkipButton?: boolean
  showRestoreButton?: boolean
}

const containerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 16px',
  cursor: 'pointer',
  transition: 'background-color 0.15s ease',
  position: 'relative',
}

const selectedStyles: CSSProperties = {
  backgroundColor: 'var(--color-accent-light)',
}

const leftSectionStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  flex: 1,
  minWidth: 0,
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 500,
  color: 'var(--color-ink)',
  margin: 0,
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  whiteSpace: 'nowrap',
}

const senseCountStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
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
  borderRadius: 'var(--radius-sm)',
  backgroundColor: 'transparent',
  color: 'var(--color-ink-tertiary)',
  cursor: 'pointer',
  opacity: 0,
  transition: 'opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease',
  flexShrink: 0,
}

function SkipIcon(): ReactNode {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M6 5.5L15 12L6 18.5V5.5Z" fill="currentColor" />
      <path d="M17 6V18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

function RestoreIcon(): ReactNode {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M3 3v5h5"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function WordRow({
  word,
  senseCount,
  isSelected = false,
  onSelect,
  onSkip,
  onRestore,
  showSkipButton = false,
  showRestoreButton = false,
}: WordRowProps): ReactNode {
  const handleSkipClick = (e: React.MouseEvent) => {
    e.stopPropagation()
    onSkip?.()
  }

  const handleRestoreClick = (e: React.MouseEvent) => {
    e.stopPropagation()
    onRestore?.()
  }

  return (
    <motion.div
      style={{
        ...containerStyles,
        ...(isSelected ? selectedStyles : {}),
      }}
      onClick={onSelect}
      whileHover={{ backgroundColor: isSelected ? undefined : 'rgba(44, 36, 22, 0.04)' }}
      onHoverStart={(e) => {
        // Show action buttons on hover
        const target = e.target as unknown as HTMLElement
        const skipBtn = target.querySelector<HTMLElement>('[data-skip-button]')
        const restoreBtn = target.querySelector<HTMLElement>('[data-restore-button]')
        if (skipBtn) skipBtn.style.opacity = '1'
        if (restoreBtn) restoreBtn.style.opacity = '1'
      }}
      onHoverEnd={(e) => {
        // Hide action buttons when not hovering
        const target = e.target as unknown as HTMLElement
        const skipBtn = target.querySelector<HTMLElement>('[data-skip-button]')
        const restoreBtn = target.querySelector<HTMLElement>('[data-restore-button]')
        if (skipBtn) skipBtn.style.opacity = '0'
        if (restoreBtn) restoreBtn.style.opacity = '0'
      }}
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
      <div style={leftSectionStyles}>
        <span style={wordStyles}>{word}</span>
        <span style={senseCountStyles}>({senseCount})</span>
      </div>
      {showSkipButton && onSkip && (
        <motion.button
          type="button"
          data-skip-button
          style={skipButtonStyles}
          onClick={handleSkipClick}
          whileHover={{ backgroundColor: 'rgba(44, 36, 22, 0.08)', color: 'var(--color-ink)' }}
          whileTap={{ scale: 0.95 }}
          aria-label={`Skip ${word}`}
        >
          <SkipIcon />
        </motion.button>
      )}
      {showRestoreButton && onRestore && (
        <motion.button
          type="button"
          data-restore-button
          style={skipButtonStyles}
          onClick={handleRestoreClick}
          whileHover={{ backgroundColor: 'rgba(44, 36, 22, 0.08)', color: 'var(--color-ink)' }}
          whileTap={{ scale: 0.95 }}
          aria-label={`Restore ${word}`}
        >
          <RestoreIcon />
        </motion.button>
      )}
    </motion.div>
  )
}
