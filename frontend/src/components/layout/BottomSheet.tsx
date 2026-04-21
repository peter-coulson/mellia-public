import type { CSSProperties, ReactNode } from 'react'
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion'
import { useEffect, useCallback } from 'react'

export interface BottomSheetProps {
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

const sheetStyles: CSSProperties = {
  position: 'fixed',
  left: 0,
  right: 0,
  bottom: 0,
  maxHeight: '70vh',
  backgroundColor: 'var(--color-surface)',
  borderTopLeftRadius: 'var(--radius-xl)',
  borderTopRightRadius: 'var(--radius-xl)',
  boxShadow: 'var(--shadow-elevated)',
  display: 'flex',
  flexDirection: 'column',
  zIndex: 201,
}

const handleContainerStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
  padding: '12px 0 8px',
  flexShrink: 0,
}

const handleStyles: CSSProperties = {
  width: '36px',
  height: '4px',
  backgroundColor: 'var(--color-ink-subtle)',
  borderRadius: '2px',
  opacity: 0.4,
}

const headerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '0 16px 12px',
  flexShrink: 0,
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.125rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'center',
}

const contentStyles: CSSProperties = {
  flex: 1,
  overflow: 'auto',
  padding: '0 16px 24px',
}

export function BottomSheet({ isOpen, onClose, title, children }: BottomSheetProps) {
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
            data-testid="bottom-sheet-backdrop"
          />
          <motion.div
            style={sheetStyles}
            role="dialog"
            aria-modal="true"
            aria-label={title ?? 'Sheet'}
            initial={prefersReducedMotion ? undefined : { y: '100%' }}
            animate={{ y: 0 }}
            exit={prefersReducedMotion ? undefined : { y: '100%' }}
            transition={
              prefersReducedMotion
                ? { duration: 0 }
                : { type: 'tween', duration: 0.25, ease: 'easeOut' }
            }
          >
            <div style={handleContainerStyles}>
              <div style={handleStyles} aria-hidden="true" />
            </div>
            {title && (
              <header style={headerStyles}>
                <h2 style={titleStyles}>{title}</h2>
              </header>
            )}
            <div style={contentStyles}>{children}</div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  )
}
