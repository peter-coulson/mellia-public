import { useState, type CSSProperties } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Skeleton } from './Skeleton'

export interface CardImageProps {
  src?: string
  alt: string
  status: 'loading' | 'ready' | 'error'
  aspectRatio?: string
  onRetry?: () => void
}

function ErrorIcon() {
  return (
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect
        x="4"
        y="6"
        width="24"
        height="20"
        rx="2"
        stroke="var(--color-ink-subtle)"
        strokeWidth="1.5"
        fill="none"
      />
      <circle cx="10" cy="12" r="2" fill="var(--color-ink-subtle)" />
      <path
        d="M4 22l6-6 4 4 6-6 8 8"
        stroke="var(--color-ink-subtle)"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M26 6l-6 6" stroke="var(--color-error)" strokeWidth="2" strokeLinecap="round" />
      <path d="M20 6l6 6" stroke="var(--color-error)" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

export function CardImage({ src, alt, status, aspectRatio = '1/1', onRetry }: CardImageProps) {
  const [imageLoaded, setImageLoaded] = useState(false)

  const containerStyles: CSSProperties = {
    position: 'relative',
    width: '100%',
    aspectRatio,
    borderRadius: 'var(--radius-md)',
    overflow: 'hidden',
    backgroundColor: 'var(--color-paper)',
  }

  const imageStyles: CSSProperties = {
    position: 'absolute',
    inset: 0,
    width: '100%',
    height: '100%',
    objectFit: 'cover',
  }

  const errorContainerStyles: CSSProperties = {
    position: 'absolute',
    inset: 0,
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '12px',
    backgroundColor: 'var(--color-paper)',
  }

  const retryButtonStyles: CSSProperties = {
    padding: '6px 12px',
    backgroundColor: 'transparent',
    color: 'var(--color-accent)',
    border: '1px solid var(--color-accent)',
    borderRadius: 'var(--radius-sm)',
    fontFamily: 'var(--font-body)',
    fontSize: '0.75rem',
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'background-color 0.15s ease',
  }

  if (status === 'loading') {
    return (
      <div style={containerStyles}>
        <Skeleton variant="rectangular" width="100%" height="100%" />
      </div>
    )
  }

  if (status === 'error') {
    return (
      <div style={containerStyles}>
        <div style={errorContainerStyles}>
          <ErrorIcon />
          {onRetry && (
            <button
              type="button"
              style={retryButtonStyles}
              onClick={onRetry}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = 'var(--color-accent-light)'
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
              }}
            >
              Retry
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div style={containerStyles}>
      <AnimatePresence mode="wait">
        {!imageLoaded && (
          <motion.div
            key="skeleton"
            initial={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            style={{ position: 'absolute', inset: 0 }}
          >
            <Skeleton variant="rectangular" width="100%" height="100%" />
          </motion.div>
        )}
      </AnimatePresence>
      {src && (
        <motion.img
          src={src}
          alt={alt}
          style={imageStyles}
          initial={{ opacity: 0, filter: 'blur(10px)' }}
          animate={{
            opacity: imageLoaded ? 1 : 0,
            filter: imageLoaded ? 'blur(0px)' : 'blur(10px)',
          }}
          transition={{ duration: 0.4, ease: 'easeOut' }}
          onLoad={() => setImageLoaded(true)}
        />
      )}
    </div>
  )
}
