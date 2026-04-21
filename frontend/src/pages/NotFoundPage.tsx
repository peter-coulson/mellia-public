import type { CSSProperties, ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '@/components/base/Button'

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '100vh',
  padding: '24px',
  backgroundColor: 'var(--color-paper)',
  textAlign: 'center',
}

const illustrationStyles: CSSProperties = {
  marginBottom: '32px',
}

const codeStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '6rem',
  fontWeight: 700,
  color: 'var(--color-accent)',
  lineHeight: 1,
  margin: 0,
  opacity: 0.6,
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 8px',
}

const messageStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  margin: '0 0 32px',
  maxWidth: '400px',
  lineHeight: 1.5,
}

const linkStyles: CSSProperties = {
  textDecoration: 'none',
}

// ============================================
// Component
// ============================================

/**
 * 404 Not Found page.
 * Displays a friendly message when users navigate to a non-existent route.
 */
export default function NotFoundPage(): ReactNode {
  return (
    <div style={containerStyles}>
      <div style={illustrationStyles}>
        <p style={codeStyles}>404</p>
      </div>
      <h1 style={titleStyles}>Page not found</h1>
      <p style={messageStyles}>
        Sorry, we could not find the page you are looking for. It might have been moved or does not
        exist.
      </p>
      <Link to="/" style={linkStyles}>
        <Button variant="primary" size="md">
          Go to Home
        </Button>
      </Link>
    </div>
  )
}
