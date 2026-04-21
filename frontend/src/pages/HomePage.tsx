import { useState, useMemo, type CSSProperties, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { NotebookSidebar, MenuButton, VerticalDivider } from '@/components/layout'
import { DeckCard, AddLanguageDropdown, DECK_CARD_WIDTH } from '@/components/cards'
import { Skeleton, NoLanguagesEmptyState, ErrorState } from '@/components/feedback'
import {
  useDecks,
  useDeckStats,
  useDeckGenerationStatus,
  useRetryFailedCards,
  useCreateDeck,
  useExportDeck,
  type Deck,
} from '@/api/decks'
import { useIsMobile } from '@/hooks/useMediaQuery'
import { useAppConfig, getLanguageName, getLanguageOptions } from '@/api/config'

const layoutStyles: CSSProperties = {
  display: 'flex',
  minHeight: '100vh',
}

const mainStyles: CSSProperties = {
  flex: 1,
  padding: '2rem',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
}

const mainMobileStyles: CSSProperties = {
  ...mainStyles,
  paddingTop: '4.5rem', // Space for menu button
  alignItems: 'stretch', // Full width on mobile
}

const deckListStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '16px',
  width: '100%',
  maxWidth: DECK_CARD_WIDTH,
}

const deckListMobileStyles: CSSProperties = {
  ...deckListStyles,
  maxWidth: '100%',
  alignItems: 'stretch',
}

const skeletonCardStyles: CSSProperties = {
  backgroundColor: 'var(--color-surface)',
  borderRadius: 'var(--radius-lg)',
  padding: '16px 20px',
  boxShadow: 'var(--shadow-sm)',
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
  width: '100%',
  maxWidth: DECK_CARD_WIDTH,
}

const skeletonHeaderStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'flex-start',
}

function DeckCardSkeleton() {
  return (
    <div style={skeletonCardStyles} data-testid="deck-card-skeleton">
      <div style={skeletonHeaderStyles}>
        <Skeleton variant="text" width="60%" height="1.5rem" />
        <Skeleton variant="rectangular" width="70px" height="32px" />
      </div>
      <Skeleton variant="text" width="40%" height="1rem" />
    </div>
  )
}

function LoadingState({ isMobile }: { isMobile: boolean }) {
  return (
    <div style={isMobile ? deckListMobileStyles : deckListStyles}>
      <DeckCardSkeleton />
      <DeckCardSkeleton />
      <DeckCardSkeleton />
    </div>
  )
}

interface DeckCardWithStatsProps {
  deck: Deck
  onReview: () => void
}

function DeckCardWithStats({ deck, onReview }: DeckCardWithStatsProps) {
  const { data: appConfig } = useAppConfig()
  const { data: stats, isLoading: isStatsLoading } = useDeckStats(deck.id)
  const { data: genStatus } = useDeckGenerationStatus(deck.id)
  const retryMutation = useRetryFailedCards()
  const exportMutation = useExportDeck()

  if (isStatsLoading) {
    return <DeckCardSkeleton />
  }

  const displayName = getLanguageName(appConfig, deck.language)

  const handleRetryFailed = () => {
    retryMutation.mutate(deck.id)
  }

  const handleExport = () => {
    exportMutation.mutate(deck.id)
  }

  return (
    <DeckCard
      id={deck.id}
      name={displayName}
      dueCount={stats?.due_count ?? 0}
      totalCards={stats?.total_cards ?? 0}
      generationStatus={
        genStatus
          ? {
              generating: genStatus.generating,
              failed: genStatus.failed,
            }
          : undefined
      }
      onReview={onReview}
      onRetryFailed={genStatus && genStatus.failed > 0 ? handleRetryFailed : undefined}
      isRetrying={retryMutation.isPending}
      onExport={handleExport}
      isExporting={exportMutation.isPending}
    />
  )
}

export default function HomePage(): ReactNode {
  const navigate = useNavigate()
  const isMobile = useIsMobile()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)
  const { data: decks, isLoading, isError, refetch } = useDecks()
  const { data: appConfig } = useAppConfig()
  const createDeck = useCreateDeck()

  // Get available languages (ones that don't have decks yet)
  const availableLanguages = useMemo(() => {
    const allLanguages = getLanguageOptions(appConfig)
    const existingLanguages = new Set(decks?.map((d) => d.language) ?? [])
    return allLanguages.filter((lang) => !existingLanguages.has(lang.value))
  }, [appConfig, decks])

  const handleReview = (deckId: string) => {
    void navigate(`/review/${deckId}`)
  }

  const handleAddLanguage = async (language: string) => {
    try {
      await createDeck.mutateAsync({ language })
      void navigate('/create')
    } catch {
      // Error handled by mutation state
    }
  }

  const renderContent = () => {
    if (isLoading) {
      return <LoadingState isMobile={isMobile} />
    }

    // Show empty state if we have data but it's empty (includes first-time users)
    if (decks && decks.length === 0) {
      return (
        <div style={isMobile ? deckListMobileStyles : deckListStyles}>
          <NoLanguagesEmptyState description="Start learning by adding your first language." />
          <AddLanguageDropdown
            options={availableLanguages}
            onAdd={(lang) => void handleAddLanguage(lang)}
            isLoading={createDeck.isPending}
          />
        </div>
      )
    }

    // Only show error if we don't have data AND there was an error
    if (isError || !decks) {
      return (
        <ErrorState
          message="Failed to load decks. Please try again."
          onRetry={() => void refetch()}
        />
      )
    }

    return (
      <div style={isMobile ? deckListMobileStyles : deckListStyles}>
        {decks.map((deck) => (
          <DeckCardWithStats key={deck.id} deck={deck} onReview={() => handleReview(deck.id)} />
        ))}
        {availableLanguages.length > 0 && (
          <AddLanguageDropdown
            options={availableLanguages}
            onAdd={(lang) => void handleAddLanguage(lang)}
            isLoading={createDeck.isPending}
          />
        )}
      </div>
    )
  }

  return (
    <div style={layoutStyles}>
      {/* Mobile: hamburger menu + slide-out sidebar */}
      {isMobile && (
        <>
          <MenuButton onClick={() => setIsSidebarOpen(true)} />
          <NotebookSidebar
            isMobile
            isOpen={isSidebarOpen}
            onClose={() => setIsSidebarOpen(false)}
          />
        </>
      )}

      {/* Desktop: permanent sidebar with divider */}
      {!isMobile && (
        <>
          <NotebookSidebar />
          <VerticalDivider />
        </>
      )}

      <main style={isMobile ? mainMobileStyles : mainStyles}>{renderContent()}</main>
    </div>
  )
}
