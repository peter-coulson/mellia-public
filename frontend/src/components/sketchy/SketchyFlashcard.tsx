/**
 * SketchyFlashcard - Flashcard for SRS review
 */

import 'wired-elements'
import type { ReactNode } from 'react'
import { SketchyAudioButton } from './SketchyAudioButton'
import type { ReviewCard } from '@/api/review'
import { formatTypeWithGender } from '@/api/cards'

export interface SketchyFlashcardProps {
  card: ReviewCard
  isRevealed: boolean
  onReveal: () => void
  reviewBackStyle?: 'translation' | 'monolingual'
}

function formatIpa(ipa: string | undefined): string | null {
  if (!ipa) return null
  return ipa.replace(/^\/+|\/+$/g, '')
}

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

function FrontFace({ card }: { card: ReviewCard }): ReactNode {
  return (
    <div className="flashcard__inner">
      <div className="flashcard__image-container">
        {card.image_url ? (
          <img src={card.image_url} alt={card.word} className="flashcard__image" />
        ) : (
          <div className="flashcard__image flashcard__image--placeholder" />
        )}
      </div>
      <div className="flashcard__content">
        <p className="flashcard__definition">
          {card.monolingual_definition || card.example || '...'}
        </p>
      </div>
    </div>
  )
}

interface BackFaceProps {
  card: ReviewCard
  reviewBackStyle: 'translation' | 'monolingual'
}

function BackFace({ card, reviewBackStyle }: BackFaceProps): ReactNode {
  const displayIpa = formatIpa(card.ipa)
  const typeWithGender = formatTypeWithGender(card.type, card.gender)
  const meaning =
    reviewBackStyle === 'translation'
      ? parseTranslations(card.translations)
      : card.monolingual_definition

  return (
    <div className="flashcard__inner">
      <div className="flashcard__header">
        <div className="flashcard__word-row">
          <span className="flashcard__word">{card.word}</span>
          {displayIpa && <span className="flashcard__ipa">/{displayIpa}/</span>}
          {card.audio_word_url && (
            <SketchyAudioButton src={card.audio_word_url} size="md" label={`Play ${card.word}`} />
          )}
        </div>
        {typeWithGender && <span className="flashcard__type">{typeWithGender}</span>}
        {meaning && <p className="flashcard__word-definition">{meaning}</p>}
      </div>
      <div className="flashcard__image-container">
        {card.image_url ? (
          <img src={card.image_url} alt={card.word} className="flashcard__image" />
        ) : (
          <div className="flashcard__image flashcard__image--placeholder" />
        )}
      </div>
      {card.example && (
        <div className="flashcard__example">
          <div className="flashcard__example-row">
            <span className="flashcard__example-text">{card.example}</span>
            {card.audio_sentence_url && (
              <SketchyAudioButton src={card.audio_sentence_url} size="sm" label="Play example" />
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export function SketchyFlashcard({
  card,
  isRevealed,
  onReveal,
  reviewBackStyle = 'translation',
}: SketchyFlashcardProps): ReactNode {
  return (
    <div
      className="flashcard"
      onClick={() => !isRevealed && onReveal()}
      onKeyDown={(e) => {
        if ((e.key === 'Enter' || e.key === ' ') && !isRevealed) {
          e.preventDefault()
          onReveal()
        }
      }}
      role="button"
      tabIndex={isRevealed ? -1 : 0}
      aria-label={isRevealed ? 'Card revealed' : 'Tap to reveal card'}
    >
      <wired-card elevation={3}>
        {isRevealed ? (
          <BackFace card={card} reviewBackStyle={reviewBackStyle} />
        ) : (
          <FrontFace card={card} />
        )}
      </wired-card>
    </div>
  )
}
