/**
 * CardShowcase - Interactive card carousel for landing page
 *
 * Auto-scrolling cards that pause on hover, with cursor-controlled
 * scroll position and macOS dock-style magnification effect.
 *
 * Implementation based on:
 * - https://buildui.com/recipes/magnified-dock
 * - https://animata.design/docs/container/animated-dock
 */

import { useRef, useState, useCallback, type CSSProperties, type ReactNode } from 'react'
import {
  motion,
  useMotionValue,
  useSpring,
  useTransform,
  useAnimationFrame,
  animate,
} from 'framer-motion'
import { SketchyCard, SketchyAudioButton } from '@/components/sketchy'

// ============================================
// Types
// ============================================

export interface ShowcaseCard {
  id: string
  word: string
  ipa: string
  definition: string
  language: string
  prompt: string
  imageUrl: string
  audioUrl: string
}

export interface CardShowcaseProps {
  cards: ShowcaseCard[]
}

// ============================================
// Constants
// ============================================

const CARD_WIDTH = 280
const CARD_GAP = 24
const AUTO_SCROLL_SPEED = 40

// Magnification settings (macOS dock style)
const MAGNIFICATION_DISTANCE = 200 // Pixels from cursor where magnification starts
const MAX_SCALE = 1.15 // Maximum scale factor when directly hovered
const SPRING_CONFIG = { mass: 0.1, stiffness: 150, damping: 12 }

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  width: '100vw',
  marginLeft: 'calc(-50vw + 50%)',
  overflow: 'hidden',
  padding: '40px 0',
}

const trackStyles: CSSProperties = {
  display: 'flex',
  gap: `${CARD_GAP}px`,
  padding: '0 48px',
  alignItems: 'center', // Center cards vertically so scale works from center
}

// ============================================
// Single Card Component with Magnification
// ============================================

interface ShowcaseCardItemProps {
  card: ShowcaseCard
  mouseX: ReturnType<typeof useMotionValue<number>>
  isActive: boolean // Whether the carousel is being hovered
}

function ShowcaseCardItem({ card, mouseX, isActive }: ShowcaseCardItemProps): ReactNode {
  const ref = useRef<HTMLDivElement>(null)

  // Calculate distance from mouse to this card's center
  const distance = useTransform(mouseX, (val) => {
    if (!isActive || !ref.current) return Infinity

    const bounds = ref.current.getBoundingClientRect()
    const cardCenterX = bounds.left + bounds.width / 2
    return val - cardCenterX
  })

  // Map distance to scale: closer = bigger
  // When distance is 0, scale is MAX_SCALE
  // When distance is >= MAGNIFICATION_DISTANCE, scale is 1
  const scaleTransform = useTransform(
    distance,
    [-MAGNIFICATION_DISTANCE, 0, MAGNIFICATION_DISTANCE],
    [1, MAX_SCALE, 1]
  )

  // Apply spring physics for smooth animation
  const scale = useSpring(scaleTransform, SPRING_CONFIG)

  // Card styles
  const cardContainerStyles: CSSProperties = {
    flexShrink: 0,
    width: CARD_WIDTH,
    transformOrigin: 'center center',
  }

  const cardInnerStyles: CSSProperties = {
    padding: '12px',
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
  }

  const imageStyles: CSSProperties = {
    width: '100%',
    aspectRatio: '1/1',
    objectFit: 'cover',
    borderRadius: 'var(--radius-sm)',
    background: 'var(--color-surface-alt)',
  }

  const headerStyles: CSSProperties = {
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
    padding: '8px 4px',
  }

  const languageStyles: CSSProperties = {
    fontFamily: 'var(--font-handwritten)',
    fontSize: '0.85rem',
    color: 'var(--color-ink-subtle)',
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  }

  const wordRowStyles: CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '8px',
    paddingRight: '4px',
  }

  const wordStyles: CSSProperties = {
    fontFamily: 'var(--font-word)',
    fontSize: '1.5rem',
    fontWeight: 600,
    color: 'var(--color-ink)',
    margin: 0,
  }

  const ipaStyles: CSSProperties = {
    fontFamily: 'var(--font-content)',
    fontSize: '0.95rem',
    color: 'var(--color-ink-tertiary)',
    margin: 0,
  }

  const definitionStyles: CSSProperties = {
    fontFamily: 'var(--font-content)',
    fontSize: '1rem',
    color: 'var(--color-ink-secondary)',
    fontStyle: 'italic',
    margin: '4px 0 0 0',
  }

  const promptStyles: CSSProperties = {
    fontFamily: 'var(--font-handwritten)',
    fontSize: '1.3rem',
    fontWeight: 600,
    color: 'var(--color-ink)',
    padding: '12px 4px',
    borderTop: '1px solid var(--color-border)',
    lineHeight: 1.3,
    margin: 0,
  }

  return (
    <motion.div ref={ref} style={{ ...cardContainerStyles, scale }}>
      <SketchyCard elevation={2}>
        <div style={cardInnerStyles}>
          <img src={card.imageUrl} alt={card.word} style={imageStyles} />
          <div style={headerStyles}>
            <span style={languageStyles}>{card.language}</span>
            <div style={wordRowStyles}>
              <h3 style={wordStyles}>{card.word}</h3>
              <SketchyAudioButton
                src={card.audioUrl}
                size="sm"
                preload
                label={`Play pronunciation of ${card.word}`}
              />
            </div>
            <span style={ipaStyles}>/{card.ipa}/</span>
            <p style={definitionStyles}>{card.definition}</p>
          </div>
          <p style={promptStyles}>"{card.prompt}"</p>
        </div>
      </SketchyCard>
    </motion.div>
  )
}

// ============================================
// Main Showcase Component
// ============================================

export function CardShowcase({ cards }: CardShowcaseProps): ReactNode {
  const [isHovering, setIsHovering] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  // Track mouse X position for magnification
  const mouseX = useMotionValue(Infinity)

  // Track scroll position
  const scrollX = useMotionValue(0)

  // Double cards for seamless infinite loop
  const doubledCards = [...cards, ...cards]
  const singleSetWidth = cards.length * (CARD_WIDTH + CARD_GAP)
  const totalWidth = singleSetWidth * 2

  // Auto-scroll when not hovering
  useAnimationFrame((_, delta) => {
    if (isHovering) return

    const newX = scrollX.get() - (AUTO_SCROLL_SPEED * delta) / 1000

    // Reset position when first set is fully scrolled (seamless loop)
    if (newX <= -singleSetWidth) {
      scrollX.set(newX + singleSetWidth)
    } else {
      scrollX.set(newX)
    }
  })

  // Handle mouse movement for both scroll control and magnification
  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      // Update mouse X for magnification effect
      mouseX.set(e.clientX)

      // Cursor position controls scroll when hovering
      if (!isHovering || !containerRef.current) return

      const rect = containerRef.current.getBoundingClientRect()
      const mouseXInContainer = e.clientX - rect.left
      const percentage = mouseXInContainer / rect.width

      // Map mouse position to scroll position
      const maxScroll = Math.max(0, totalWidth / 2 - rect.width + 96)
      const targetX = -percentage * maxScroll

      animate(scrollX, targetX, { type: 'spring', stiffness: 150, damping: 25 })
    },
    [isHovering, totalWidth, scrollX, mouseX]
  )

  const handleMouseEnter = useCallback(() => {
    setIsHovering(true)
  }, [])

  const handleMouseLeave = useCallback(() => {
    setIsHovering(false)
    // Reset mouseX to Infinity so all cards return to normal scale
    mouseX.set(Infinity)
  }, [mouseX])

  // Touch handlers for mobile - pause auto-scroll while touching
  const handleTouchStart = useCallback(() => {
    setIsHovering(true)
  }, [])

  const handleTouchEnd = useCallback(() => {
    setIsHovering(false)
    mouseX.set(Infinity)
  }, [mouseX])

  // Drag constraints for swipe gestures
  const dragConstraints = {
    left: -singleSetWidth + 200,
    right: 0,
  }

  return (
    <div
      ref={containerRef}
      style={containerStyles}
      onMouseMove={handleMouseMove}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      onTouchStart={handleTouchStart}
      onTouchEnd={handleTouchEnd}
    >
      <motion.div
        style={{ ...trackStyles, x: scrollX }}
        drag="x"
        dragConstraints={dragConstraints}
        dragElastic={0.2}
        onDragStart={handleTouchStart}
        onDragEnd={handleTouchEnd}
      >
        {doubledCards.map((card, index) => (
          <ShowcaseCardItem
            key={`${card.id}-${index}`}
            card={card}
            mouseX={mouseX}
            isActive={isHovering}
          />
        ))}
      </motion.div>
    </div>
  )
}
