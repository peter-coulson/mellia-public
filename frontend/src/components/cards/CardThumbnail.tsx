import type { CSSProperties, MouseEvent } from 'react'
import { motion } from 'framer-motion'
import { Badge } from '@/components/base/Badge'
import { Button } from '@/components/base/Button'
import { CardImage } from '@/components/feedback/CardImage'
import type { CardStatus, ImageStatus } from '@/api/cards'

export interface CardThumbnailProps {
  id: string
  imageUrl?: string
  imageStatus: ImageStatus
  word: string
  meaning: string
  status: CardStatus
  onClick: () => void
  onRetry?: () => void
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: 'var(--color-surface)',
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
  boxShadow: 'var(--shadow-sm)',
  cursor: 'pointer',
  border: 'var(--border-subtle)',
}

const imageContainerStyles: CSSProperties = {
  position: 'relative',
  aspectRatio: '1/1',
  overflow: 'hidden',
}

const badgeContainerStyles: CSSProperties = {
  position: 'absolute',
  top: '8px',
  right: '8px',
  zIndex: 1,
}

const contentStyles: CSSProperties = {
  padding: '12px',
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-brand)',
  fontSize: '1rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  whiteSpace: 'nowrap',
}

const meaningStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  whiteSpace: 'nowrap',
}

const statusLabels: Record<CardStatus, string> = {
  pending: 'New',
  learning: 'Learning',
  active: 'Active',
  mature: 'Mature',
  failed: 'Failed',
}

const retryContainerStyles: CSSProperties = {
  position: 'absolute',
  bottom: '8px',
  left: '50%',
  transform: 'translateX(-50%)',
  zIndex: 1,
}

export function CardThumbnail({
  id,
  imageUrl,
  imageStatus,
  word,
  meaning,
  status,
  onClick,
  onRetry,
}: CardThumbnailProps) {
  const handleRetryClick = (e: MouseEvent) => {
    e.stopPropagation()
    onRetry?.()
  }

  return (
    <motion.article
      style={containerStyles}
      onClick={onClick}
      whileHover={{ scale: 1.02, boxShadow: 'var(--shadow-md)' }}
      whileTap={{ scale: 0.98 }}
      transition={{ type: 'spring', stiffness: 400, damping: 25 }}
      role="button"
      tabIndex={0}
      aria-label={`Card: ${word} - ${meaning}`}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          onClick()
        }
      }}
      data-testid={`card-thumbnail-${id}`}
    >
      <div style={imageContainerStyles}>
        <div style={badgeContainerStyles}>
          <Badge variant={status}>{statusLabels[status]}</Badge>
        </div>
        <CardImage
          src={imageUrl}
          alt={`Image for ${word}`}
          status={status === 'failed' ? 'error' : imageStatus}
          aspectRatio="1/1"
        />
        {status === 'failed' && onRetry && (
          <div style={retryContainerStyles}>
            <Button variant="primary" size="sm" onClick={handleRetryClick}>
              Retry
            </Button>
          </div>
        )}
      </div>
      <div style={contentStyles}>
        <h3 style={wordStyles}>{word}</h3>
        <p style={meaningStyles}>{meaning}</p>
      </div>
    </motion.article>
  )
}
