/**
 * VerticalDivider - Hand-drawn vertical line for notebook aesthetic
 *
 * Uses SVG with a wavy path to create organic, hand-drawn feel.
 */

import type { CSSProperties } from 'react'

const containerStyles: CSSProperties = {
  width: '20px',
  flexShrink: 0,
  display: 'flex',
  alignItems: 'stretch',
  justifyContent: 'center',
  background: 'var(--color-surface)',
}

const svgStyles: CSSProperties = {
  height: '100%',
  width: '12px',
}

export function VerticalDivider() {
  return (
    <div style={containerStyles}>
      <svg
        viewBox="0 0 12 800"
        preserveAspectRatio="none"
        style={svgStyles}
      >
        <path
          d="M 6 0 Q 4 50, 6 100 T 6 200 T 6 300 T 6 400 T 6 500 T 6 600 T 6 700 T 6 800"
          stroke="rgba(0, 0, 0, 0.7)"
          strokeWidth="1.5"
          fill="none"
          strokeLinecap="round"
        />
      </svg>
    </div>
  )
}
