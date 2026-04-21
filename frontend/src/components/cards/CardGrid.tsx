import type { CSSProperties } from 'react'
import { CardThumbnail } from './CardThumbnail'
import { Skeleton } from '@/components/feedback/Skeleton'
import { getCardMeaning, type Card } from '@/api/cards'

export interface CardGridProps {
  cards: Card[]
  onCardClick: (id: string) => void
  onRetryCard?: (id: string) => void
  isLoading?: boolean
}

// Note: gridStyles and desktopGridStyles reserved for future responsive breakpoint implementation
// const gridStyles: CSSProperties = {
//   display: 'grid',
//   gridTemplateColumns: 'repeat(2, 1fr)',
//   gap: '16px',
//   padding: '16px',
// }
// const desktopGridStyles: CSSProperties = {
//   ...gridStyles,
//   gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
// }

const skeletonCardStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: 'var(--color-surface)',
  borderRadius: 'var(--radius-lg)',
  overflow: 'hidden',
  boxShadow: 'var(--shadow-sm)',
  border: 'var(--border-subtle)',
}

const skeletonContentStyles: CSSProperties = {
  padding: '12px',
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
}

function CardSkeleton() {
  return (
    <div style={skeletonCardStyles} data-testid="card-skeleton">
      <Skeleton variant="rectangular" height="150px" />
      <div style={skeletonContentStyles}>
        <Skeleton variant="text" width="70%" height="20px" />
        <Skeleton variant="text" width="90%" height="16px" />
      </div>
    </div>
  )
}

function LoadingGrid() {
  return (
    <>
      {Array.from({ length: 8 }).map((_, index) => (
        <CardSkeleton key={`skeleton-${index}`} />
      ))}
    </>
  )
}

export function CardGrid({ cards, onCardClick, onRetryCard, isLoading = false }: CardGridProps) {
  // Use CSS media query approach with inline styles
  // For simplicity, we use a responsive grid that works for both mobile and desktop
  const responsiveGridStyles: CSSProperties = {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))',
    gap: '16px',
    padding: '16px',
  }

  if (isLoading && cards.length === 0) {
    return (
      <div style={responsiveGridStyles} data-testid="card-grid">
        <LoadingGrid />
      </div>
    )
  }

  return (
    <div style={responsiveGridStyles} data-testid="card-grid">
      {cards.map((card) => (
        <CardThumbnail
          key={card.id}
          id={card.id}
          imageUrl={card.image_url}
          imageStatus={card.image_status}
          word={card.word}
          meaning={getCardMeaning(card) ?? ''}
          status={card.status}
          onClick={() => onCardClick(card.id)}
          onRetry={onRetryCard && card.status === 'failed' ? () => onRetryCard(card.id) : undefined}
        />
      ))}
      {isLoading && <LoadingGrid />}
    </div>
  )
}
