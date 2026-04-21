import type { CSSProperties, ReactNode } from 'react'
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion'
import { useEffect, useCallback } from 'react'

export interface SlideOverProps {
  isOpen: boolean
  onClose: () => void
  title?: string
  children: ReactNode
}

const backdropStyles: CSSProperties = {
  position: 'fixed',
  inset: 0,
  backgroundColor: 'rgba(44, 36, 22, 0.4)',
  zIndex: 200,
}

const panelStyles: CSSProperties = {
  position: 'fixed',
  top: 0,
  right: 0,
  bottom: 0,
  width: '100%',
  maxWidth: '400px',
  backgroundColor: 'var(--color-surface)',
  boxShadow: 'var(--shadow-elevated)',
  display: 'flex',
  flexDirection: 'column',
  zIndex: 201,
}

const headerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  height: '56px',
  padding: '0 16px',
  borderBottom: 'var(--border-subtle)',
  flexShrink: 0,
}

const backButtonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '40px',
  height: '40px',
  padding: 0,
  backgroundColor: 'transparent',
  border: 'none',
  borderRadius: 'var(--radius-md)',
  cursor: 'pointer',
  color: 'var(--color-ink-tertiary)',
  transition: 'background-color 0.15s ease',
}

const titleStyles: CSSProperties = {
  flex: 1,
  fontFamily: 'var(--font-brand)',
  fontSize: '1.125rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const contentStyles: CSSProperties = {
  flex: 1,
  overflow: 'auto',
  padding: '16px',
}

function BackArrowIcon() {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M15 18L9 12L15 6"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function SlideOver({ isOpen, onClose, title, children }: SlideOverProps) {
  const prefersReducedMotion = useReducedMotion()

  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose()
      }
    },
    [onClose]
  )

  useEffect(() => {
    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown)
      document.body.style.overflow = 'hidden'
    }

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = ''
    }
  }, [isOpen, handleKeyDown])

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            style={backdropStyles}
            initial={prefersReducedMotion ? undefined : { opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={prefersReducedMotion ? undefined : { opacity: 0 }}
            transition={prefersReducedMotion ? { duration: 0 } : { duration: 0.2 }}
            onClick={onClose}
            aria-hidden="true"
            data-testid="slide-over-backdrop"
          />
          <motion.div
            style={panelStyles}
            role="dialog"
            aria-modal="true"
            aria-label={title ?? 'Panel'}
            initial={prefersReducedMotion ? undefined : { x: '100%' }}
            animate={{ x: 0 }}
            exit={prefersReducedMotion ? undefined : { x: '100%' }}
            transition={
              prefersReducedMotion
                ? { duration: 0 }
                : { type: 'tween', duration: 0.25, ease: 'easeOut' }
            }
          >
            <header style={headerStyles}>
              <motion.button
                type="button"
                style={backButtonStyles}
                onClick={onClose}
                aria-label="Go back"
                whileHover={{ backgroundColor: 'rgba(44, 36, 22, 0.05)' }}
                whileTap={{ scale: 0.95 }}
              >
                <BackArrowIcon />
              </motion.button>
              {title && <h2 style={titleStyles}>{title}</h2>}
            </header>
            <div style={contentStyles}>{children}</div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
