/**
 * HandDrawnDivider - SVG wavy line divider matching sidebar style
 *
 * Creates an organic, hand-drawn horizontal line using bezier curves.
 * Matches the style of VerticalDivider used between sidebar and main content.
 */

import type { CSSProperties, ReactNode } from 'react'

export interface HandDrawnDividerProps {
  /** Inset from container edges in pixels */
  inset?: number
  /** Custom color (defaults to --color-ink-subtle) */
  color?: string
  /** Stroke width (defaults to 1.5) */
  strokeWidth?: number
}

const containerStyles: CSSProperties = {
  width: '100%',
  height: '1px',
  position: 'relative',
  pointerEvents: 'none',
}

export function HandDrawnDivider({
  inset = 12,
  color = 'var(--color-ink-subtle)',
  strokeWidth = 1.5,
}: HandDrawnDividerProps): ReactNode {
  return (
    <div
      style={{
        ...containerStyles,
        marginLeft: inset,
        marginRight: inset,
        width: `calc(100% - ${inset * 2}px)`,
      }}
    >
      <svg
        viewBox="0 0 800 12"
        preserveAspectRatio="none"
        style={{
          width: '100%',
          height: '12px',
          position: 'absolute',
          top: '-6px',
          left: 0,
        }}
      >
        <path
          d="M 0 6 Q 50 4, 100 6 T 200 6 T 300 6 T 400 6 T 500 6 T 600 6 T 700 6 T 800 6"
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeLinecap="round"
        />
      </svg>
    </div>
  )
}

/**
 * PanelDivider - Vertical divider between panels (like between word list and sense list)
 *
 * Same style as the sidebar divider but positioned vertically within a flex container.
 */

export interface PanelDividerProps {
  /** Custom color (defaults to --color-ink-subtle) */
  color?: string
  /** Stroke width (defaults to 1.5) */
  strokeWidth?: number
}

const panelContainerStyles: CSSProperties = {
  width: '20px',
  flexShrink: 0,
  display: 'flex',
  alignItems: 'stretch',
  justifyContent: 'center',
}

const panelSvgStyles: CSSProperties = {
  height: '100%',
  width: '12px',
}

export function PanelDivider({
  color = 'var(--color-ink-subtle)',
  strokeWidth = 1.5,
}: PanelDividerProps): ReactNode {
  return (
    <div style={panelContainerStyles}>
      <svg viewBox="0 0 12 800" preserveAspectRatio="none" style={panelSvgStyles}>
        <path
          d="M 6 0 Q 4 50, 6 100 T 6 200 T 6 300 T 6 400 T 6 500 T 6 600 T 6 700 T 6 800"
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeLinecap="round"
        />
      </svg>
    </div>
  )
}
