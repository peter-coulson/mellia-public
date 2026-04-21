/**
 * ScrollLinkedText - Scroll-linked typing effect utility
 *
 * Reveals text character by character based on scroll progress.
 * Used for the prompt typing animation in the card creation flow.
 */

import { useState, type CSSProperties, type ReactNode } from 'react'
import { useMotionValueEvent, motion, type MotionValue } from 'framer-motion'

export interface ScrollLinkedTextProps {
  text: string
  progress: MotionValue<number> // 0-1
  className?: string
  style?: CSSProperties
  showCursor?: boolean
}

const cursorStyles: CSSProperties = {
  display: 'inline-block',
  width: '2px',
  height: '1.1em',
  background: 'var(--color-ink)',
  marginLeft: '2px',
  verticalAlign: 'text-bottom',
}

export function ScrollLinkedText({
  text,
  progress,
  className,
  style,
  showCursor = true,
}: ScrollLinkedTextProps): ReactNode {
  const [visibleText, setVisibleText] = useState('')

  // Listen to progress changes and update visible text
  useMotionValueEvent(progress, 'change', (latest) => {
    const charCount = Math.floor(latest * text.length)
    setVisibleText(text.slice(0, charCount))
  })

  const isComplete = visibleText.length >= text.length

  return (
    <span className={className} style={style}>
      <span>{visibleText}</span>
      {showCursor && !isComplete && (
        <motion.span
          style={cursorStyles}
          animate={{ opacity: [1, 0] }}
          transition={{ duration: 0.5, repeat: Infinity, repeatType: 'reverse' }}
        />
      )}
    </span>
  )
}
