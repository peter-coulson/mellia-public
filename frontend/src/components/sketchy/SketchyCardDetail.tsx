/**
 * SketchyCardDetail - Full detail view for a card
 *
 * Displays all card data in an inspector-style layout:
 * - Centered header with word, IPA, audio
 * - Centered translation
 * - Image
 * - Left-aligned labeled fields for all details
 */

import 'wired-elements'
import type { ReactNode, CSSProperties } from 'react'
import { SketchyButton } from './SketchyButton'
import { AudioPlayer } from '@/components/feedback/AudioPlayer'
import { Spinner } from '@/components/feedback/Spinner'
import { useCard, formatTypeWithGender } from '@/api/cards'

export interface SketchyCardDetailProps {
  cardId: string
  onEdit?: () => void
  onDelete?: () => void
}

// Container
const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '16px',
}

const cardContainerStyles: CSSProperties = {
  width: '380px',
  maxWidth: '100%',
}

const innerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  padding: '8px',
}

// Header section (centered)
const headerStyles: CSSProperties = {
  padding: '16px 20px',
  background: 'var(--color-surface-alt)',
  borderBottom: '1px solid var(--color-border)',
  textAlign: 'center',
}

const wordRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '12px',
  flexWrap: 'wrap',
  marginBottom: '8px',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '2rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
}

const ipaStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-tertiary)',
}

const translationStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.1rem',
  color: 'var(--color-ink-secondary)',
  fontStyle: 'italic',
  margin: 0,
}

// Image section
const imageContainerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
  aspectRatio: '4/3',
  overflow: 'hidden',
  borderBottom: '1px solid var(--color-border)',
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
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  background: 'var(--color-surface-alt)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: 'var(--color-ink-tertiary)',
}

// Details section (left-aligned)
const detailsStyles: CSSProperties = {
  padding: '16px 20px',
  display: 'flex',
  flexDirection: 'column',
  gap: '14px',
}

const fieldStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.7rem',
  fontWeight: 600,
  color: 'var(--color-ink-tertiary)',
  textTransform: 'uppercase',
  letterSpacing: '0.05em',
}

const valueStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.95rem',
  color: 'var(--color-ink)',
  lineHeight: 1.4,
  margin: 0,
}

const secondaryValueStyles: CSSProperties = {
  ...valueStyles,
  fontSize: '0.85rem',
  color: 'var(--color-ink-tertiary)',
  fontStyle: 'italic',
}

const metaRowStyles: CSSProperties = {
  display: 'flex',
  gap: '24px',
  flexWrap: 'wrap',
}

const metaItemStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '2px',
}

// Actions
const actionsStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
  gap: '12px',
  width: '380px',
  maxWidth: '100%',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '380px',
  height: '400px',
}

/**
 * Parse translations from JSON array string to display string.
 */
function parseTranslations(translations: string | undefined): string | null {
  if (!translations) return null
  try {
    const arr = JSON.parse(translations) as unknown
    if (Array.isArray(arr) && arr.length > 0) {
      return (arr as string[]).join(', ')
    }
  } catch {
    return translations
  }
  return null
}

/**
 * Format IPA - strip leading/trailing slashes if present
 */
function formatIpa(ipa: string | undefined): string | null {
  if (!ipa) return null
  return ipa.replace(/^\/+|\/+$/g, '')
}

/**
 * Format date for display
 */
function formatDate(dateString?: string): string {
  if (!dateString) return '—'
  const date = new Date(dateString)
  return date.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

/**
 * Format interval for display
 */
function formatInterval(days?: number): string {
  if (!days && days !== 0) return '—'
  if (days < 1) return 'Less than a day'
  if (days === 1) return '1 day'
  if (days < 30) return `${days} days`
  if (days < 365) {
    const months = Math.floor(days / 30)
    return months === 1 ? '1 month' : `${months} months`
  }
  const years = Math.floor(days / 365)
  return years === 1 ? '1 year' : `${years} years`
}

/**
 * Format status for display
 */
function formatStatus(status?: string): string {
  if (!status) return '—'
  return status.charAt(0).toUpperCase() + status.slice(1)
}

export function SketchyCardDetail({ cardId, onEdit, onDelete }: SketchyCardDetailProps): ReactNode {
  const { data: card, isLoading } = useCard(cardId, { includeStatus: true })

  if (isLoading || !card) {
    return (
      <div style={containerStyles}>
        <div style={loadingContainerStyles}>
          <Spinner size="lg" />
        </div>
      </div>
    )
  }

  // Extract data from API response
  const meaning = parseTranslations(card.translations)
  const displayIpa = formatIpa(card.ipa)
  const typeWithGender = formatTypeWithGender(card.type, card.gender)
  const definition = card.elements?.definition?.text
  const exampleSentence = card.elements?.example?.text
  const exampleTranslation = card.elements?.example?.translation

  return (
    <div style={containerStyles}>
      <div style={cardContainerStyles}>
        <wired-card elevation={3}>
          <div style={innerStyles}>
            {/* Header - centered */}
            <div style={headerStyles}>
              <div style={wordRowStyles}>
                <span style={wordStyles}>{card.word}</span>
                {displayIpa && <span style={ipaStyles}>/{displayIpa}/</span>}
                {card.audio_url && <AudioPlayer src={card.audio_url} size="sm" />}
              </div>
              {typeWithGender && <span className="flashcard__type">{typeWithGender}</span>}
              {meaning && <p style={translationStyles}>{meaning}</p>}
            </div>

            {/* Image */}
            <div style={imageContainerStyles}>
              {card.image_url ? (
                <img src={card.image_url} alt={card.word} style={imageStyles} />
              ) : (
                <div style={placeholderStyles}>
                  {card.image_status === 'loading' ? 'Generating...' : 'No image'}
                </div>
              )}
            </div>

            {/* Details - left-aligned */}
            <div style={detailsStyles}>
              {/* Definition */}
              {definition && (
                <div style={fieldStyles}>
                  <span style={labelStyles}>Definition</span>
                  <p style={valueStyles}>{definition}</p>
                </div>
              )}

              {/* Example */}
              {exampleSentence && (
                <div style={fieldStyles}>
                  <span style={labelStyles}>Example</span>
                  <p style={valueStyles}>{exampleSentence}</p>
                  {exampleTranslation && <p style={secondaryValueStyles}>{exampleTranslation}</p>}
                </div>
              )}

              {/* Meta row: Status, Next Review, Interval */}
              <div style={metaRowStyles}>
                <div style={metaItemStyles}>
                  <span style={labelStyles}>Status</span>
                  <span style={valueStyles}>{formatStatus(card.status)}</span>
                </div>
                <div style={metaItemStyles}>
                  <span style={labelStyles}>Next Review</span>
                  <span style={valueStyles}>{formatDate(card.next_review)}</span>
                </div>
                <div style={metaItemStyles}>
                  <span style={labelStyles}>Interval</span>
                  <span style={valueStyles}>{formatInterval(card.interval)}</span>
                </div>
              </div>
            </div>
          </div>
        </wired-card>
      </div>

      {/* Action buttons */}
      {(onEdit || onDelete) && (
        <div style={actionsStyles}>
          {onEdit && <SketchyButton onClick={onEdit}>edit</SketchyButton>}
          {onDelete && <SketchyButton onClick={onDelete}>delete</SketchyButton>}
        </div>
      )}
    </div>
  )
}
