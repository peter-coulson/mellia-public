import type { CSSProperties } from 'react'

/**
 * Full-screen paper texture overlay using SVG feTurbulence filter.
 * Creates the notebook/hand-drawn aesthetic background.
 */

const containerStyles: CSSProperties = {
  position: 'fixed',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  pointerEvents: 'none',
  zIndex: 0,
  opacity: 0.35,
}

export function PaperBackground() {
  return (
    <svg style={containerStyles} xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <defs>
        <filter id="paper-texture" x="0%" y="0%" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves={5} result="noise" />
          <feDiffuseLighting in="noise" lightingColor="#f5f0e6" surfaceScale={2} result="lit">
            <feDistantLight azimuth={45} elevation={60} />
          </feDiffuseLighting>
        </filter>
      </defs>
      <rect width="100%" height="100%" filter="url(#paper-texture)" />
    </svg>
  )
}
