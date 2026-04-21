import type { CSSProperties, ReactNode } from 'react'

interface AuthLayoutProps {
  children: ReactNode
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '100dvh',
  padding: '24px',
  backgroundColor: 'var(--color-background)',
  position: 'relative',
}

const contentStyles: CSSProperties = {
  width: '100%',
  maxWidth: '400px',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  position: 'relative',
  zIndex: 1,
}

/**
 * Full-screen immersive layout for auth screens.
 * - Centered content
 * - Paper texture background
 * - No navigation elements
 * - Used by all auth screens
 */
export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="paper-texture" style={containerStyles}>
      <div style={contentStyles}>{children}</div>
    </div>
  )
}
