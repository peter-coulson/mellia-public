/**
 * CreationStep - Wrapper for scroll-linked step sections
 *
 * Provides the tall container and sticky content pattern used
 * for scroll-driven animations in the card creation flow.
 */

import { forwardRef, type CSSProperties, type ReactNode } from 'react'

export interface CreationStepProps {
  children: ReactNode
  height?: string // Scroll distance for this step, default "150vh"
  className?: string
}

export const CreationStep = forwardRef<HTMLDivElement, CreationStepProps>(function CreationStep(
  { children, height = '150vh', className },
  ref
) {
  const isAutoHeight = height === 'auto'

  const containerStyles: CSSProperties = {
    height,
    position: 'relative',
  }

  // For auto-height sections, use simple centered layout without viewport constraints
  const autoStyles: CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  }

  // For scroll-linked sections, use sticky positioning with viewport height
  const stickyStyles: CSSProperties = {
    position: 'sticky',
    top: 0,
    height: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  }

  return (
    <div ref={ref} style={containerStyles} className={className}>
      <div style={isAutoHeight ? autoStyles : stickyStyles}>{children}</div>
    </div>
  )
})
