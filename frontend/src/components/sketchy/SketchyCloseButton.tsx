import type { CSSProperties } from 'react'
import { motion } from 'framer-motion'

export interface SketchyCloseButtonProps {
  onClick: () => void
}

/**
 * Hand-drawn X close button for immersive screens.
 * Positioned in top-left corner of the review screen.
 */

const containerStyles: CSSProperties = {
  position: 'absolute',
  top: '16px',
  left: '16px',
  width: '48px',
  height: '48px',
  zIndex: 50,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  cursor: 'pointer',
  borderRadius: '8px',
}

export function SketchyCloseButton({ onClick }: SketchyCloseButtonProps) {
  return (
    <motion.button
      type="button"
      style={containerStyles}
      onClick={onClick}
      aria-label="Close"
      whileHover={{ backgroundColor: 'rgba(26, 21, 16, 0.06)' }}
      whileTap={{ scale: 0.95 }}
    >
      {/* Hand-drawn X */}
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
        <path
          d="M 6 6 Q 14 13, 22 22"
          fill="none"
          stroke="var(--color-ink)"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M 22 6 Q 14 14, 6 22"
          fill="none"
          stroke="var(--color-ink)"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </motion.button>
  )
}
