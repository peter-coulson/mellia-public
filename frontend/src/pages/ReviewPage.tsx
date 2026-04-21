/**
 * ReviewPage - SRS review session with notebook aesthetic
 *
 * Immersive full-screen experience for studying flashcards.
 * Uses wired-elements for sketchy hand-drawn borders.
 */

import { useState, useCallback, useMemo, useRef, type CSSProperties, type ReactNode } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion'
import { ReviewLayout } from '@/components/layout'
import { SketchyFlashcard, SketchyRatingButtons, SketchyCard } from '@/components/sketchy'
import { Spinner } from '@/components/feedback/Spinner'
import { ErrorState } from '@/components/feedback/ErrorState'
import { useReviewSession, useSubmitReview, type ReviewCard } from '@/api/review'
import { usePreferences } from '@/api/preferences'
import { useHotkey } from '@/hooks/useHotkey'

type ExitDirection = 'left' | 'center' | 'right'

// ====== LAYOUT STYLES ======

const reviewContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '1.5rem',
  padding: '2rem',
}

const cardsRemainingStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  color: 'var(--color-ink-secondary)',
  textAlign: 'center',
  margin: 0,
}

const buttonsContainerStyles: CSSProperties = {
  paddingBottom: 'env(safe-area-inset-bottom, 0px)',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '100%',
}

// ====== EXIT CONFIRM DIALOG ======

const confirmDialogOverlayStyles: CSSProperties = {
  position: 'fixed',
  inset: 0,
  backgroundColor: 'rgba(44, 36, 22, 0.5)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 200,
}

const confirmDialogInnerStyles: CSSProperties = {
  padding: '24px',
  maxWidth: '320px',
  width: '90%',
}

const confirmDialogTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.25rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  marginBottom: '8px',
}

const confirmDialogTextStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9375rem',
  color: 'var(--color-ink-tertiary)',
  marginBottom: '20px',
}

const confirmDialogButtonsStyles: CSSProperties = {
  display: 'flex',
  gap: '12px',
  justifyContent: 'flex-end',
}

const confirmButtonBaseStyles: CSSProperties = {
  padding: '10px 16px',
  borderRadius: 'var(--radius-md)',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 600,
  cursor: 'pointer',
  border: 'none',
}

const cancelButtonStyles: CSSProperties = {
  ...confirmButtonBaseStyles,
  backgroundColor: 'var(--color-surface)',
  color: 'var(--color-ink-tertiary)',
  border: '1px solid var(--color-border)',
}

const exitButtonStyles: CSSProperties = {
  ...confirmButtonBaseStyles,
  backgroundColor: 'var(--color-error)',
  color: '#FFFFFF',
}

interface ExitConfirmDialogProps {
  onCancel: () => void
  onConfirm: () => void
}

function ExitConfirmDialog({ onCancel, onConfirm }: ExitConfirmDialogProps) {
  return (
    <motion.div
      style={confirmDialogOverlayStyles}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onCancel}
    >
      <motion.div
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        exit={{ scale: 0.95, opacity: 0 }}
        onClick={(e) => e.stopPropagation()}
      >
        <SketchyCard elevation={3}>
          <div style={confirmDialogInnerStyles}>
            <h3 style={confirmDialogTitleStyles}>Exit Review?</h3>
            <p style={confirmDialogTextStyles}>
              Your progress has been saved. You can continue reviewing later.
            </p>
            <div style={confirmDialogButtonsStyles}>
              <button type="button" style={cancelButtonStyles} onClick={onCancel}>
                cancel
              </button>
              <button type="button" style={exitButtonStyles} onClick={onConfirm}>
                exit
              </button>
            </div>
          </div>
        </SketchyCard>
      </motion.div>
    </motion.div>
  )
}

// ====== SESSION COMPLETE ======

const completeContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  height: '100%',
  padding: '2rem',
  textAlign: 'center',
}

const completeCardInnerStyles: CSSProperties = {
  padding: '40px 32px',
  textAlign: 'center',
}

const completeTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.5rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  marginBottom: '12px',
}

const completeTextStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  marginBottom: '24px',
}

const completeButtonStyles: CSSProperties = {
  padding: '12px 24px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  backgroundColor: 'transparent',
  border: 'none',
  cursor: 'pointer',
}

interface SessionCompleteProps {
  cardsReviewed: number
  onDone: () => void
}

function SessionComplete({ cardsReviewed, onDone }: SessionCompleteProps) {
  return (
    <div style={completeContainerStyles}>
      <SketchyCard elevation={2}>
        <div style={completeCardInnerStyles}>
          <h2 style={completeTitleStyles}>All done!</h2>
          <p style={completeTextStyles}>
            {cardsReviewed > 0
              ? `You reviewed ${cardsReviewed} card${cardsReviewed === 1 ? '' : 's'}.`
              : 'No cards to review right now.'}
          </p>
          <button type="button" style={completeButtonStyles} onClick={onDone}>
            <SketchyCard elevation={1}>
              <div style={{ padding: '12px 24px' }}>back to decks</div>
            </SketchyCard>
          </button>
        </div>
      </SketchyCard>
    </div>
  )
}

// ====== MAIN COMPONENT ======

export default function ReviewPage(): ReactNode {
  const { deckId } = useParams<{ deckId: string }>()
  const navigate = useNavigate()
  const prefersReducedMotion = useReducedMotion()

  const [currentIndex, setCurrentIndex] = useState(0)
  const [isRevealed, setIsRevealed] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [showExitConfirm, setShowExitConfirm] = useState(false)
  const [reviewedCount, setReviewedCount] = useState(0)
  const exitDirectionRef = useRef<ExitDirection>('right')

  const { data: session, isLoading, error, refetch } = useReviewSession(deckId ?? '')
  const { data: preferences } = usePreferences(session?.language ?? 'es')
  const submitReview = useSubmitReview()

  // Sort cards: learning cards first, then review cards
  const sortedCards = useMemo(() => {
    if (!session?.cards) return []
    const learning: ReviewCard[] = []
    const review: ReviewCard[] = []
    session.cards.forEach((card) => {
      const isLearning = card.learning_step !== null && card.learning_step !== undefined
      if (isLearning) {
        learning.push(card)
      } else {
        review.push(card)
      }
    })
    return [...learning, ...review]
  }, [session?.cards])

  const currentCard = sortedCards[currentIndex]
  const isSessionComplete = currentIndex >= sortedCards.length && sortedCards.length > 0
  const totalCards = sortedCards.length
  const cardsRemaining = totalCards - currentIndex

  const handleReveal = useCallback(() => {
    if (!isRevealed) {
      setIsRevealed(true)
    }
  }, [isRevealed])

  const handleRate = useCallback(
    async (rating: 1 | 2 | 3) => {
      if (!currentCard || isSubmitting) return

      setIsSubmitting(true)
      exitDirectionRef.current = rating === 1 ? 'left' : rating === 3 ? 'right' : 'center'

      // Optimistic: move to next card immediately
      setIsRevealed(false)
      setCurrentIndex((prev) => prev + 1)
      setReviewedCount((prev) => prev + 1)

      try {
        await submitReview.mutateAsync({ cardId: currentCard.id, rating })
      } catch {
        // If the request fails, we still proceed (optimistic)
      } finally {
        setIsSubmitting(false)
      }
    },
    [currentCard, isSubmitting, submitReview]
  )

  const handleExit = useCallback(() => {
    if (currentIndex > 0 && currentIndex < totalCards) {
      setShowExitConfirm(true)
    } else {
      navigate('/')
    }
  }, [currentIndex, totalCards, navigate])

  const handleConfirmExit = useCallback(() => {
    navigate('/')
  }, [navigate])

  const handleCancelExit = useCallback(() => {
    setShowExitConfirm(false)
  }, [])

  const handleDone = useCallback(() => {
    navigate('/')
  }, [navigate])

  // Keyboard shortcuts
  useHotkey({
    key: ' ',
    callback: handleReveal,
    enabled: !isRevealed && !isSessionComplete && !!currentCard,
    preventDefault: true,
  })

  useHotkey({
    key: 'Enter',
    callback: handleReveal,
    enabled: !isRevealed && !isSessionComplete && !!currentCard,
    preventDefault: true,
  })

  useHotkey({
    key: '1',
    callback: () => handleRate(1),
    enabled: isRevealed && !isSubmitting && !isSessionComplete,
    preventDefault: true,
  })

  useHotkey({
    key: '2',
    callback: () => handleRate(2),
    enabled: isRevealed && !isSubmitting && !isSessionComplete,
    preventDefault: true,
  })

  useHotkey({
    key: '3',
    callback: () => handleRate(3),
    enabled: isRevealed && !isSubmitting && !isSessionComplete,
    preventDefault: true,
  })

  useHotkey({
    key: 'Escape',
    callback: handleExit,
    enabled: !showExitConfirm,
    preventDefault: true,
  })

  useHotkey({
    key: 'Escape',
    callback: handleCancelExit,
    enabled: showExitConfirm,
    preventDefault: true,
  })

  // Loading state
  if (isLoading) {
    return (
      <ReviewLayout onClose={() => navigate('/')}>
        <div style={loadingContainerStyles}>
          <Spinner size="lg" />
        </div>
      </ReviewLayout>
    )
  }

  // Error state
  if (error) {
    return (
      <ReviewLayout onClose={() => navigate('/')}>
        <div style={loadingContainerStyles}>
          <ErrorState
            message="Could not load cards for review. Please try again."
            onRetry={() => refetch()}
          />
        </div>
      </ReviewLayout>
    )
  }

  // Empty state - no cards to review
  if (!sortedCards.length) {
    return (
      <ReviewLayout onClose={() => navigate('/')}>
        <SessionComplete cardsReviewed={0} onDone={() => navigate('/')} />
      </ReviewLayout>
    )
  }

  // Session complete
  if (isSessionComplete) {
    return (
      <ReviewLayout onClose={handleDone}>
        <SessionComplete cardsReviewed={reviewedCount} onDone={handleDone} />
      </ReviewLayout>
    )
  }

  // Active review - matches prototype structure
  return (
    <>
      <ReviewLayout onClose={handleExit}>
        <div style={reviewContainerStyles}>
          <p style={cardsRemainingStyles}>
            ({cardsRemaining} card{cardsRemaining === 1 ? '' : 's'} left...)
          </p>

          <SketchyFlashcard
            card={currentCard}
            isRevealed={isRevealed}
            onReveal={handleReveal}
            reviewBackStyle={preferences?.review_back_style ?? 'translation'}
          />

          <motion.div
            style={buttonsContainerStyles}
            initial={false}
            animate={{
              opacity: isRevealed ? 1 : 0,
              y: isRevealed ? 0 : 10,
            }}
            transition={
              prefersReducedMotion ? { duration: 0 } : { duration: 0.2, ease: 'easeOut' }
            }
          >
            <SketchyRatingButtons
              onRate={handleRate}
              disabled={isSubmitting || !isRevealed}
            />
          </motion.div>
        </div>
      </ReviewLayout>

      <AnimatePresence>
        {showExitConfirm && (
          <ExitConfirmDialog onCancel={handleCancelExit} onConfirm={handleConfirmExit} />
        )}
      </AnimatePresence>
    </>
  )
}
