import type { CSSProperties } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { Button } from '@/components/base/Button'

export interface SessionCompleteProps {
  cardsReviewed: number
  onDone: () => void
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '48px 24px',
  textAlign: 'center',
  minHeight: '400px',
  position: 'relative',
  overflow: 'hidden',
}

const cardStackContainerStyles: CSSProperties = {
  position: 'relative',
  width: '140px',
  height: '100px',
  marginBottom: '32px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.75rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  marginBottom: '12px',
}

const statsStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  marginBottom: '32px',
}

// Celebration card in the stack
const celebrationCardStyles: CSSProperties = {
  position: 'absolute',
  width: '80px',
  height: '112px',
  backgroundColor: 'var(--color-surface)',
  borderRadius: '8px',
  boxShadow: 'var(--shadow-card)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
}

// Checkmark badge on the completed stack
const checkmarkBadgeStyles: CSSProperties = {
  position: 'absolute',
  bottom: '-8px',
  right: '-8px',
  width: '40px',
  height: '40px',
  backgroundColor: 'var(--color-success)',
  borderRadius: '50%',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  boxShadow: 'var(--shadow-md)',
  zIndex: 10,
}

// Scattered mini cards for celebration effect
const scatteredCardStyles: CSSProperties = {
  position: 'absolute',
  width: '24px',
  height: '34px',
  backgroundColor: 'var(--color-surface)',
  borderRadius: '4px',
  boxShadow: '0 2px 4px rgba(44, 36, 22, 0.1)',
  opacity: 0.6,
}

// Card stack animation
function CelebrationCardStack({ reducedMotion }: { reducedMotion: boolean }) {
  const stackCards = [
    { x: 0, y: 0, rotate: -3, delay: 0.1 },
    { x: 4, y: -4, rotate: 1, delay: 0.15 },
    { x: 8, y: -8, rotate: 4, delay: 0.2 },
    { x: 30, y: 0, rotate: -2, delay: 0.25 },
    { x: 34, y: -4, rotate: 2, delay: 0.3 },
    { x: 38, y: -8, rotate: -1, delay: 0.35 },
  ]

  const scatteredCards = [
    { x: -30, y: -20, rotate: -25, delay: 0.4 },
    { x: 120, y: -15, rotate: 30, delay: 0.45 },
    { x: -20, y: 60, rotate: 15, delay: 0.5 },
    { x: 130, y: 50, rotate: -20, delay: 0.55 },
  ]

  return (
    <div style={cardStackContainerStyles}>
      {/* Scattered celebration cards */}
      {scatteredCards.map((card, i) => (
        <motion.div
          key={`scattered-${i}`}
          style={{
            ...scatteredCardStyles,
            left: '50%',
            top: '50%',
          }}
          initial={{ opacity: 0, x: 0, y: 0, rotate: 0, scale: 0 }}
          animate={
            reducedMotion
              ? { opacity: 0.4, x: card.x, y: card.y, rotate: card.rotate, scale: 1 }
              : { opacity: 0.4, x: card.x, y: card.y, rotate: card.rotate, scale: 1 }
          }
          transition={{
            duration: reducedMotion ? 0 : 0.5,
            delay: reducedMotion ? 0 : card.delay,
            type: 'spring',
            stiffness: 200,
            damping: 15,
          }}
        />
      ))}

      {/* Main card stacks */}
      {stackCards.map((card, i) => (
        <motion.div
          key={`stack-${i}`}
          style={{
            ...celebrationCardStyles,
            left: card.x,
            top: 'auto',
            bottom: card.y,
            zIndex: i,
          }}
          initial={{ opacity: 0, y: 30, rotate: 0 }}
          animate={{ opacity: 1, y: 0, rotate: card.rotate }}
          transition={{
            duration: reducedMotion ? 0 : 0.4,
            delay: reducedMotion ? 0 : card.delay,
            type: 'spring',
            stiffness: 300,
            damping: 20,
          }}
        >
          {/* Paper texture */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              borderRadius: '8px',
              opacity: 'var(--grain-opacity)',
              backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
              mixBlendMode: 'multiply',
              pointerEvents: 'none',
            }}
          />
        </motion.div>
      ))}

      {/* Checkmark badge */}
      <motion.div
        style={checkmarkBadgeStyles}
        initial={{ scale: 0, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{
          duration: reducedMotion ? 0 : 0.3,
          delay: reducedMotion ? 0 : 0.5,
          type: 'spring',
          stiffness: 400,
          damping: 15,
        }}
      >
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <motion.path
            d="M5 13L9 17L19 7"
            stroke="#FFFFFF"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{
              duration: reducedMotion ? 0 : 0.3,
              delay: reducedMotion ? 0 : 0.6,
              ease: 'easeOut',
            }}
          />
        </svg>
      </motion.div>
    </div>
  )
}

export function SessionComplete({ cardsReviewed, onDone }: SessionCompleteProps) {
  const prefersReducedMotion = useReducedMotion()

  return (
    <motion.div
      style={containerStyles}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: prefersReducedMotion ? 0 : 0.3 }}
    >
      <CelebrationCardStack reducedMotion={prefersReducedMotion ?? false} />
      <motion.h2
        style={titleStyles}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: prefersReducedMotion ? 0 : 0.3, delay: prefersReducedMotion ? 0 : 0.4 }}
      >
        Session Complete!
      </motion.h2>
      <motion.p
        style={statsStyles}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: prefersReducedMotion ? 0 : 0.3, delay: prefersReducedMotion ? 0 : 0.5 }}
      >
        {cardsReviewed} {cardsReviewed === 1 ? 'card' : 'cards'} reviewed
      </motion.p>
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: prefersReducedMotion ? 0 : 0.3, delay: prefersReducedMotion ? 0 : 0.6 }}
      >
        <Button variant="primary" size="lg" onClick={onDone}>
          Done
        </Button>
      </motion.div>
    </motion.div>
  )
}
