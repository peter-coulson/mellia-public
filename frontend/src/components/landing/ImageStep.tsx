/**
 * ImageStep - Side-by-side flashcard display
 *
 * Shows both sides of a flashcard (front and back) to demonstrate
 * the full card experience. Stacks vertically on mobile.
 */

import 'wired-elements'
import { type CSSProperties, type ReactNode } from 'react'
import { SketchyAudioButton } from '@/components/sketchy'

// ============================================
// Constants
// ============================================

// Base URL for the public R2 bucket serving landing page media.
// Set VITE_LANDING_MEDIA_URL in .env to override (e.g. https://pub-<hash>.r2.dev).
const LANDING_MEDIA_URL = (
  import.meta.env.VITE_LANDING_MEDIA_URL ?? 'https://your-landing-media.example.com'
).replace(/\/$/, '')

const IMAGE_URL = `${LANDING_MEDIA_URL}/landing/images/praia.webp`

const CARD_DATA = {
  word: 'praia',
  ipa: 'ˈpɾajɐ',
  definition: 'beach',
  example: 'Passamos o verão inteiro naquela praia, construindo castelos de areia.',
  clue: 'Você está ajoelhado na areia dourada, as ondas se aproximando, enquanto coloca uma concha no topo da torre.',
  wordAudio: `${LANDING_MEDIA_URL}/landing/audio/praia.mp3`,
  exampleAudio: `${LANDING_MEDIA_URL}/landing/audio/praia-example.mp3`,
}

const CARD_WIDTH = '320px'

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '40px',
  width: '100%',
  padding: '48px 24px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.75rem, 4vw, 2.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'center',
}

const cardsContainerStyles: CSSProperties = {
  display: 'flex',
  gap: '32px',
  flexWrap: 'wrap',
  justifyContent: 'center',
  alignItems: 'flex-start',
}

const cardColumnStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '12px',
  width: CARD_WIDTH,
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  color: 'var(--color-ink)',
  margin: 0,
}

// Font size overrides for smaller card text
const smallText = {
  word: { fontSize: '1.8rem' },
  ipa: { fontSize: '1rem' },
  definition: { fontSize: '1.05rem' },
  wordDef: { fontSize: '0.85rem' },
  example: { fontSize: '0.9rem' },
}

// ============================================
// Subcomponents
// ============================================

function FrontFace(): ReactNode {
  return (
    <div className="flashcard" style={{ cursor: 'default', width: '100%' }}>
      <wired-card elevation={3}>
        <div className="flashcard__inner">
          <div className="flashcard__image-container">
            <img src={IMAGE_URL} alt={CARD_DATA.word} className="flashcard__image" />
          </div>
          <div className="flashcard__content">
            <p className="flashcard__definition" style={smallText.definition}>
              {CARD_DATA.clue}
            </p>
          </div>
        </div>
      </wired-card>
    </div>
  )
}

function BackFace(): ReactNode {
  return (
    <div className="flashcard" style={{ cursor: 'default', width: '100%' }}>
      <wired-card elevation={3}>
        <div className="flashcard__inner">
          <div className="flashcard__header">
            <div className="flashcard__word-row">
              <span className="flashcard__word" style={smallText.word}>
                {CARD_DATA.word}
              </span>
              <span className="flashcard__ipa" style={smallText.ipa}>
                /{CARD_DATA.ipa}/
              </span>
              <SketchyAudioButton size="sm" label="Play word" src={CARD_DATA.wordAudio} />
            </div>
            <p className="flashcard__word-definition" style={smallText.wordDef}>
              {CARD_DATA.definition}
            </p>
          </div>
          <div className="flashcard__image-container">
            <img src={IMAGE_URL} alt={CARD_DATA.word} className="flashcard__image" />
          </div>
          <div className="flashcard__example">
            <div className="flashcard__example-row">
              <span className="flashcard__example-text" style={smallText.example}>
                {CARD_DATA.example}
              </span>
              <SketchyAudioButton size="sm" label="Play example" src={CARD_DATA.exampleAudio} />
            </div>
          </div>
        </div>
      </wired-card>
    </div>
  )
}

// ============================================
// Main Component
// ============================================

export function ImageStep(): ReactNode {
  return (
    <div style={containerStyles}>
      <h2 style={titleStyles}>Get your creation</h2>
      <div style={cardsContainerStyles}>
        <div style={cardColumnStyles}>
          <p style={labelStyles}>Front</p>
          <FrontFace />
        </div>
        <div style={cardColumnStyles}>
          <p style={labelStyles}>Back</p>
          <BackFace />
        </div>
      </div>
    </div>
  )
}
