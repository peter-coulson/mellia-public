import {
  useState,
  useEffect,
  useRef,
  useCallback,
  useMemo,
  type CSSProperties,
  type ReactNode,
} from 'react'
import { useSearchParams } from 'react-router-dom'
import { AppLayout } from '@/components/layout/AppLayout'
import { SketchyCardPreview } from '@/components/sketchy/SketchyCardPreview'
import { SketchyCardDetail } from '@/components/sketchy/SketchyCardDetail'
import { FilterBar } from '@/components/filters/FilterBar'
import { EmptyState } from '@/components/feedback/EmptyState'
import { ErrorState } from '@/components/feedback/ErrorState'
import { Spinner } from '@/components/feedback/Spinner'
import { useToast } from '@/components/feedback/Toast'
import { useCards, useDeleteCard, type CardStatus, type SortOption, type Card } from '@/api/cards'

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  minHeight: '100%',
}

const contentStyles: CSSProperties = {
  flex: 1,
  display: 'flex',
  flexDirection: 'column',
}

const gridStyles: CSSProperties = {
  display: 'grid',
  gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
  gap: '16px',
  padding: '16px',
}

const loadMoreContainerStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
  padding: '24px 16px',
}

const loadMoreTriggerStyles: CSSProperties = {
  height: '1px',
  width: '100%',
}

const overlayStyles: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0, 0, 0, 0.5)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 500,
}

const overlayCardStyles: CSSProperties = {
  padding: '24px',
  background: 'var(--color-surface)',
  borderRadius: '12px',
  maxHeight: '90vh',
  overflowY: 'auto',
}

const loadingGridStyles: CSSProperties = {
  ...gridStyles,
}

const skeletonCardStyles: CSSProperties = {
  background: 'var(--color-surface-alt)',
  borderRadius: '8px',
  aspectRatio: '1/1.3',
  animation: 'pulse 1.5s ease-in-out infinite',
}

function CardsIcon() {
  return (
    <svg width="48" height="48" viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <rect
        x="8"
        y="12"
        width="24"
        height="28"
        rx="3"
        stroke="currentColor"
        strokeWidth="2"
        fill="none"
      />
      <rect
        x="16"
        y="8"
        width="24"
        height="28"
        rx="3"
        stroke="currentColor"
        strokeWidth="2"
        fill="var(--color-surface)"
      />
      <path d="M22 20h12M22 26h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

function LoadingSkeleton(): ReactNode {
  return (
    <div style={loadingGridStyles}>
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} style={skeletonCardStyles} />
      ))}
    </div>
  )
}

export default function CardsPage(): ReactNode {
  const [searchParams, setSearchParams] = useSearchParams()
  const loadMoreRef = useRef<HTMLDivElement>(null)
  const { showToast } = useToast()

  // Read filters from URL params
  const deckId = searchParams.get('deck_id') ?? undefined
  const status = (searchParams.get('status') as CardStatus) ?? undefined
  const sort = (searchParams.get('sort') as SortOption) ?? 'created_desc'

  // Search state (client-side filtering)
  const [searchQuery, setSearchQuery] = useState('')

  // Selected card for detail view
  const [selectedCardId, setSelectedCardId] = useState<string | null>(null)

  // Fetch cards with infinite query
  const { data, isLoading, isFetchingNextPage, hasNextPage, fetchNextPage, error, refetch } =
    useCards({
      deck_id: deckId,
      status,
      sort,
    })

  // Delete card hook
  const deleteCard = useDeleteCard()

  // Flatten paginated data
  const allCards: Card[] = data?.pages.flatMap((page) => page.cards) ?? []

  // Filter cards client-side by search query
  const cards = useMemo(() => {
    if (!searchQuery.trim()) return allCards
    const q = searchQuery.toLowerCase()
    return allCards.filter((card) => {
      if (card.word.toLowerCase().includes(q)) return true
      // API returns translations as JSON array string
      if (card.translations?.toLowerCase().includes(q)) return true
      return false
    })
  }, [allCards, searchQuery])

  // Update URL params when filters change
  const updateParams = useCallback(
    (key: string, value: string | undefined) => {
      const newParams = new URLSearchParams(searchParams)
      if (value) {
        newParams.set(key, value)
      } else {
        newParams.delete(key)
      }
      setSearchParams(newParams, { replace: true })
    },
    [searchParams, setSearchParams]
  )

  const handleDeckChange = (id?: string) => {
    updateParams('deck_id', id)
  }

  const handleStatusChange = (newStatus?: CardStatus) => {
    updateParams('status', newStatus)
  }

  const handleSortChange = (newSort: SortOption) => {
    updateParams('sort', newSort)
  }

  const handleCardClick = (id: string) => {
    setSelectedCardId(id)
  }

  const handleCloseDetail = () => {
    setSelectedCardId(null)
  }

  const handleDelete = useCallback(async () => {
    if (!selectedCardId) return
    try {
      await deleteCard.mutateAsync(selectedCardId)
      showToast('Card deleted', { duration: 3000 })
      setSelectedCardId(null)
    } catch {
      showToast('Failed to delete card. Please try again.', { duration: 4000 })
    }
  }, [selectedCardId, deleteCard, showToast])

  // Handle ESC key to close overlay
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && selectedCardId) {
        setSelectedCardId(null)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [selectedCardId])

  // Infinite scroll with Intersection Observer
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting && hasNextPage && !isFetchingNextPage) {
          void fetchNextPage()
        }
      },
      { threshold: 0.1 }
    )

    const currentRef = loadMoreRef.current
    if (currentRef) {
      observer.observe(currentRef)
    }

    return () => {
      if (currentRef) {
        observer.unobserve(currentRef)
      }
    }
  }, [hasNextPage, isFetchingNextPage, fetchNextPage])

  // Render content based on state
  const renderContent = () => {
    if (isLoading) {
      return <LoadingSkeleton />
    }

    if (error) {
      return (
        <ErrorState
          message="Failed to load cards. Please try again."
          onRetry={() => void refetch()}
        />
      )
    }

    if (allCards.length === 0) {
      return (
        <EmptyState
          icon={<CardsIcon />}
          title="No cards yet"
          description="Start adding words to create your first flashcards."
        />
      )
    }

    if (cards.length === 0 && searchQuery.trim()) {
      return (
        <EmptyState
          icon={<CardsIcon />}
          title="No matches"
          description={`No cards match "${searchQuery}". Try a different search.`}
        />
      )
    }

    return (
      <>
        <div style={gridStyles}>
          {cards.map((card) => (
            <SketchyCardPreview
              key={card.id}
              card={card}
              onClick={() => handleCardClick(card.id)}
            />
          ))}
        </div>
        {hasNextPage && (
          <div style={loadMoreContainerStyles}>
            <div ref={loadMoreRef} style={loadMoreTriggerStyles} />
            {isFetchingNextPage && <Spinner size="md" />}
          </div>
        )}
      </>
    )
  }

  // Detail overlay
  const renderDetailOverlay = () => {
    if (!selectedCardId) return null

    return (
      <div
        style={overlayStyles}
        onClick={handleCloseDetail}
        role="dialog"
        aria-modal="true"
        aria-label="Card details"
      >
        <div style={overlayCardStyles} onClick={(e) => e.stopPropagation()}>
          <SketchyCardDetail
            cardId={selectedCardId}
            onEdit={() => {
              // TODO: Open edit modal
            }}
            onDelete={() => void handleDelete()}
          />
        </div>
      </div>
    )
  }

  return (
    <AppLayout>
      <div style={containerStyles}>
        <FilterBar
          deckId={deckId}
          status={status}
          sort={sort}
          onDeckChange={handleDeckChange}
          onStatusChange={handleStatusChange}
          onSortChange={handleSortChange}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />
        <div style={contentStyles}>{renderContent()}</div>
        {renderDetailOverlay()}
      </div>
    </AppLayout>
  )
}
