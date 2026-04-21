/**
 * SketchyCardPreview - Preview card for the Cards grid
 *
 * Displays word, meaning, and image in a compact sketchy wired-card style.
 * Used in CardsPage grid view.
 */

import 'wired-elements'
import type { ReactNode, CSSProperties } from 'react'
import type { Card } from '@/api/cards'

export interface SketchyCardPreviewProps {
  card: Card
  onClick: () => void
}

const containerStyles: CSSProperties = {
  cursor: 'pointer',
  width: '100%',
}

const innerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  overflow: 'hidden',
  padding: '8px',
  borderRadius: '2px',
}

const headerStyles: CSSProperties = {
  padding: '12px 16px',
  background: 'var(--color-surface-alt)',
  borderBottom: '1px solid var(--color-border)',
  textAlign: 'center',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.5rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  margin: 0,
  lineHeight: 1.2,
}

const meaningStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-secondary)',
  fontStyle: 'italic',
  margin: '6px 0 0 0',
  lineHeight: 1.3,
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  display: '-webkit-box',
  WebkitLineClamp: 2,
  WebkitBoxOrient: 'vertical',
}

const imageContainerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
  aspectRatio: '1/1',
  overflow: 'hidden',
}

const imageStyles: CSSProperties = {
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  objectFit: 'cover',
  display: 'block',
}

const placeholderStyles: CSSProperties = {
  ...imageStyles,
  background: 'var(--color-surface-alt)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: 'var(--color-ink-tertiary)',
  fontSize: '0.9rem',
}

/**
 * Parse translations from JSON array string to display string.
 * API returns translations as JSON array like '["hello", "hi"]'
 */
function parseTranslations(translations: string | undefined): string | null {
  if (!translations) return null
  try {
    const arr = JSON.parse(translations) as unknown
    if (Array.isArray(arr) && arr.length > 0) {
      return (arr as string[]).join(', ')
    }
  } catch {
    // If not valid JSON, return as-is
    return translations
  }
  return null
}

export function SketchyCardPreview({ card, onClick }: SketchyCardPreviewProps): ReactNode {
  // API returns translations as JSON array string
  const meaning = parseTranslations(card.translations)

  return (
    <div
      style={containerStyles}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          onClick()
        }
      }}
      aria-label={`View ${card.word}`}
    >
      <wired-card elevation={2}>
        <div style={innerStyles}>
          <div style={headerStyles}>
            <p style={wordStyles}>{card.word}</p>
            {meaning && <p style={meaningStyles}>{meaning}</p>}
          </div>
          <div style={imageContainerStyles}>
            {card.image_url ? (
              <img src={card.image_url} alt={card.word} style={imageStyles} loading="lazy" />
            ) : (
              <div style={placeholderStyles}>
                {card.image_status === 'loading' ? 'Generating...' : 'No image'}
              </div>
            )}
          </div>
        </div>
      </wired-card>
    </div>
  )
}
