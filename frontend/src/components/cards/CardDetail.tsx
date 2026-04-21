import { useState, useEffect, type CSSProperties, type ReactNode } from 'react'
import { Badge } from '@/components/base/Badge'
import { Button } from '@/components/base/Button'
import { CardImage } from '@/components/feedback/CardImage'
import { AudioPlayer } from '@/components/feedback/AudioPlayer'
import { Spinner } from '@/components/feedback/Spinner'
import {
  useCard,
  useUpdateCard,
  useSkipCard,
  useDeleteCard,
  useRegenerateCard,
  getCardMeaning,
  type CardStatus,
  type ElementStatus,
  type ElementState,
} from '@/api/cards'

export interface CardDetailProps {
  cardId: string
  onClose: () => void
  onEdit?: () => void
  onRegenerate?: () => void
  onSkip?: () => void
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '20px',
  height: '100%',
}

const imageContainerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
}

const badgeContainerStyles: CSSProperties = {
  position: 'absolute',
  top: '12px',
  right: '12px',
  zIndex: 1,
}

const headerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
}

const wordRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1.5rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  margin: 0,
}

const ipaStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  fontStyle: 'italic',
}

const meaningStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1.125rem',
  color: 'var(--color-ink)',
  margin: 0,
}

const sectionStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.75rem',
  fontWeight: 600,
  color: 'var(--color-ink-subtle)',
  textTransform: 'uppercase',
  letterSpacing: '0.05em',
}

const sentenceStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink)',
  lineHeight: 1.6,
  margin: 0,
}

const translationStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  color: 'var(--color-ink-tertiary)',
  fontStyle: 'italic',
  margin: 0,
}

const reviewInfoStyles: CSSProperties = {
  display: 'flex',
  gap: '24px',
  padding: '12px 16px',
  backgroundColor: 'var(--color-paper)',
  borderRadius: 'var(--radius-md)',
}

const reviewItemStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '2px',
}

const reviewLabelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.75rem',
  color: 'var(--color-ink-subtle)',
}

const reviewValueStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const actionsStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
  marginTop: 'auto',
  paddingTop: '20px',
  borderTop: 'var(--border-subtle)',
}

const actionRowStyles: CSSProperties = {
  display: 'flex',
  gap: '12px',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '300px',
}

const errorContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: '16px',
  padding: '48px 24px',
  textAlign: 'center',
}

const errorTextStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
}

const statusLabels: Record<CardStatus, string> = {
  pending: 'New',
  learning: 'Learning',
  active: 'Active',
  mature: 'Mature',
  failed: 'Failed',
}

// Element status styles
const elementStatusContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  padding: '12px 16px',
  backgroundColor: 'var(--color-paper)',
  borderRadius: 'var(--radius-md)',
}

const elementStatusRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  gap: '12px',
}

const elementStatusLabelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  color: 'var(--color-ink)',
}

const elementStatusBadgeStyles: Record<ElementState, CSSProperties> = {
  ready: {
    color: 'var(--color-success)',
    fontSize: '0.75rem',
    fontWeight: 600,
  },
  pending: {
    color: 'var(--color-warning, #D97706)',
    fontSize: '0.75rem',
    fontWeight: 600,
  },
  failed: {
    color: 'var(--color-error, #DC2626)',
    fontSize: '0.75rem',
    fontWeight: 600,
  },
  not_needed: {
    color: 'var(--color-ink-subtle)',
    fontSize: '0.75rem',
    fontWeight: 600,
  },
}

const elementStatusIcons: Record<ElementState, string> = {
  ready: '✓',
  pending: '○',
  failed: '✗',
  not_needed: '—',
}

function formatDate(dateString?: string): string {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function formatInterval(days?: number): string {
  if (!days) return '-'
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

interface ElementStatusRowProps {
  label: string
  status: ElementStatus | undefined
  onRetry?: () => void
  isRetrying?: boolean
}

function ElementStatusRow({
  label,
  status,
  onRetry,
  isRetrying,
}: ElementStatusRowProps): ReactNode {
  if (!status) return null

  const statusText =
    status.status === 'ready'
      ? 'Ready'
      : status.status === 'pending'
        ? 'Pending'
        : status.status === 'failed'
          ? 'Failed'
          : 'N/A'

  return (
    <div style={elementStatusRowStyles}>
      <span style={elementStatusLabelStyles}>{label}</span>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <span style={elementStatusBadgeStyles[status.status]}>
          {elementStatusIcons[status.status]} {statusText}
        </span>
        {status.status === 'failed' && onRetry && (
          <Button variant="ghost" size="sm" onClick={onRetry} disabled={isRetrying}>
            {isRetrying ? '...' : 'Retry'}
          </Button>
        )}
      </div>
    </div>
  )
}

export function CardDetail({
  cardId,
  onClose,
  onEdit,
  onRegenerate,
  onSkip,
}: CardDetailProps): ReactNode {
  const { data: card, isLoading, error, refetch } = useCard(cardId, { includeStatus: true })
  const updateCard = useUpdateCard()
  const skipCard = useSkipCard()
  const regenerateCard = useRegenerateCard()
  // deleteCard is intentionally unused - kept for future implementation
  void useDeleteCard()

  const [isRegenerating, setIsRegenerating] = useState(false)
  const [isRetryingImage, setIsRetryingImage] = useState(false)
  const [isRetryingAudio, setIsRetryingAudio] = useState(false)
  const [isSkipping, setIsSkipping] = useState(false)

  // Poll every 3s while any element is pending
  useEffect(() => {
    if (!card?.elements) return

    const hasPending = [
      card.elements.image?.status,
      card.elements.audio_word?.status,
      card.elements.audio_sentence?.status,
      card.elements.definition?.status,
      card.elements.example?.status,
    ].includes('pending')

    if (!hasPending) return

    const interval = setInterval(() => {
      void refetch()
    }, 3000)

    return () => clearInterval(interval)
  }, [card?.elements, refetch])

  const handleRegenerate = async () => {
    if (!card) return
    setIsRegenerating(true)
    try {
      await updateCard.mutateAsync({ id: card.id, data: { regenerate: true } })
      onRegenerate?.()
    } finally {
      setIsRegenerating(false)
    }
  }

  const handleRetryImage = async () => {
    if (!card) return
    setIsRetryingImage(true)
    try {
      await regenerateCard.mutateAsync({ cardId: card.id, jobType: 'image' })
      // Refetch after a short delay
      setTimeout(() => void refetch(), 2000)
    } finally {
      setIsRetryingImage(false)
    }
  }

  const handleRetryAudio = async () => {
    if (!card) return
    setIsRetryingAudio(true)
    try {
      await regenerateCard.mutateAsync({ cardId: card.id, jobType: 'audio' })
      // Refetch after a short delay
      setTimeout(() => void refetch(), 2000)
    } finally {
      setIsRetryingAudio(false)
    }
  }

  const handleSkip = async () => {
    if (!card) return
    setIsSkipping(true)
    try {
      await skipCard.mutateAsync(card.id)
      onSkip?.()
      onClose()
    } finally {
      setIsSkipping(false)
    }
  }

  if (isLoading) {
    return (
      <div style={loadingContainerStyles}>
        <Spinner size="lg" />
      </div>
    )
  }

  if (error || !card) {
    return (
      <div style={errorContainerStyles}>
        <p style={errorTextStyles}>Failed to load card details</p>
        <Button variant="secondary" size="md" onClick={onClose}>
          Close
        </Button>
      </div>
    )
  }

  return (
    <div style={containerStyles}>
      {/* Image with status badge */}
      <div style={imageContainerStyles}>
        <div style={badgeContainerStyles}>
          <Badge variant={card.status}>{statusLabels[card.status]}</Badge>
        </div>
        <CardImage
          src={card.image_url}
          alt={`Image for ${card.word}`}
          status={card.image_status}
          aspectRatio="1/1"
        />
      </div>

      {/* Word, IPA, and audio */}
      <div style={headerStyles}>
        <div style={wordRowStyles}>
          <h2 style={wordStyles}>{card.word}</h2>
          {card.ipa && <span style={ipaStyles}>{card.ipa}</span>}
          {card.audio_url && <AudioPlayer src={card.audio_url} size="sm" />}
        </div>
        <p style={meaningStyles}>{getCardMeaning(card)}</p>
      </div>

      {/* Example sentence and translation */}
      {card.elements?.example?.text && (
        <div style={sectionStyles}>
          <span style={labelStyles}>Example</span>
          <p style={sentenceStyles}>{card.elements.example.text}</p>
          {card.elements.example.translation && (
            <p style={translationStyles}>{card.elements.example.translation}</p>
          )}
        </div>
      )}

      {/* Element Status */}
      {card.elements && (
        <div style={sectionStyles}>
          <span style={labelStyles}>Element Status</span>
          <div style={elementStatusContainerStyles}>
            <ElementStatusRow
              label="Image"
              status={card.elements.image}
              onRetry={() => void handleRetryImage()}
              isRetrying={isRetryingImage}
            />
            <ElementStatusRow label="Definition" status={card.elements.definition} />
            <ElementStatusRow label="Example" status={card.elements.example} />
            <ElementStatusRow
              label="Word Audio"
              status={card.elements.audio_word}
              onRetry={() => void handleRetryAudio()}
              isRetrying={isRetryingAudio}
            />
            <ElementStatusRow
              label="Sentence Audio"
              status={card.elements.audio_sentence}
              onRetry={() => void handleRetryAudio()}
              isRetrying={isRetryingAudio}
            />
          </div>
        </div>
      )}

      {/* Review info */}
      <div style={reviewInfoStyles}>
        <div style={reviewItemStyles}>
          <span style={reviewLabelStyles}>Next Review</span>
          <span style={reviewValueStyles}>{formatDate(card.next_review)}</span>
        </div>
        <div style={reviewItemStyles}>
          <span style={reviewLabelStyles}>Interval</span>
          <span style={reviewValueStyles}>{formatInterval(card.interval)}</span>
        </div>
      </div>

      {/* Actions */}
      <div style={actionsStyles}>
        <div style={actionRowStyles}>
          <Button
            variant="secondary"
            size="md"
            onClick={onEdit}
            disabled={isRegenerating || isSkipping}
          >
            Edit Prompt
          </Button>
          <Button
            variant="secondary"
            size="md"
            onClick={() => void handleRegenerate()}
            disabled={isRegenerating || isSkipping}
          >
            {isRegenerating ? 'Regenerating...' : 'Regenerate'}
          </Button>
        </div>
        <Button
          variant="ghost"
          size="md"
          onClick={() => void handleSkip()}
          disabled={isRegenerating || isSkipping}
        >
          {isSkipping ? 'Skipping...' : 'Skip Card'}
        </Button>
      </div>
    </div>
  )
}
