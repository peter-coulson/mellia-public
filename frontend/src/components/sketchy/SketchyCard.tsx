/**
 * SketchyCard - React wrapper for wired-card web component
 *
 * Provides the hand-drawn border aesthetic from wired-elements.
 */

import 'wired-elements'
import { type CSSProperties, type ReactNode, useEffect, useRef } from 'react'

export interface SketchyCardProps {
  children: ReactNode
  elevation?: 1 | 2 | 3
  className?: string
  style?: CSSProperties
}

const cardStyles: CSSProperties = {
  padding: 0,
  background: 'var(--color-surface)',
  display: 'block',
}

export function SketchyCard({
  children,
  elevation = 1,
  className,
  style,
}: SketchyCardProps): ReactNode {
  const ref = useRef<HTMLElement>(null)

  // Force re-render of wired-card when mounted (fixes rendering issues)
  useEffect(() => {
    if (ref.current) {
      const el = ref.current as HTMLElement & { requestUpdate?: () => void }
      if (typeof el.requestUpdate === 'function') {
        el.requestUpdate()
      }
    }
  }, [])

  return (
    <wired-card
      ref={ref}
      elevation={elevation}
      className={className}
      style={{ ...cardStyles, ...style }}
    >
      {children}
    </wired-card>
  )
}
