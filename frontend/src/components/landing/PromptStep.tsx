/**
 * PromptStep - Scroll-linked typing animation
 *
 * Shows a prompt typing out character by character as the user scrolls.
 * Displays the image generation prompt with a blinking cursor.
 */

import { type CSSProperties, type ReactNode } from 'react'
import { useTransform, type MotionValue } from 'framer-motion'
import { SketchyCard } from '@/components/sketchy'
import { ScrollLinkedText } from './ScrollLinkedText'

// Complete typing in first 60% of scroll, leaving 40% dwell time
const TYPING_END = 0.6

// ============================================
// Types
// ============================================

interface PromptStepProps {
  progress: MotionValue<number> // 0-1 scroll progress within this step
  reducedMotion?: boolean
}

// ============================================
// Content
// ============================================

const PROMPT_TEXT =
  'building a sandcastle with dad as the sun goes down, the waves getting closer, putting a shell on top before it all washes away'

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '24px',
  maxWidth: '600px',
  width: '100%',
  padding: '0 24px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.75rem, 4vw, 2.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'center',
}

const promptCardStyles: CSSProperties = {
  padding: '24px',
  minHeight: '150px',
  display: 'flex',
  alignItems: 'flex-start',
}

const promptTextStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: 'clamp(1.2rem, 3vw, 1.5rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  lineHeight: 1.4,
}

// ============================================
// Component
// ============================================

export function PromptStep({ progress, reducedMotion = false }: PromptStepProps): ReactNode {
  // Map 0-TYPING_END to 0-1 so typing completes early, leaving dwell time
  const typingProgress = useTransform(progress, [0, TYPING_END], [0, 1])

  return (
    <div style={containerStyles}>
      <h2 style={titleStyles}>Create your memory</h2>
      <SketchyCard elevation={2} style={{ width: '100%' }}>
        <div style={promptCardStyles}>
          {reducedMotion ? (
            <span style={promptTextStyles}>"{PROMPT_TEXT}"</span>
          ) : (
            <span style={promptTextStyles}>
              "
              <ScrollLinkedText text={PROMPT_TEXT} progress={typingProgress} showCursor={true} />"
            </span>
          )}
        </div>
      </SketchyCard>
    </div>
  )
}
