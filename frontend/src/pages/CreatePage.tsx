import { useState, useCallback, useEffect, useRef, type ReactNode, type CSSProperties } from 'react'
import { NotebookSidebar, MenuButton, VerticalDivider } from '@/components/layout'
import {
  Spinner,
  EmptyState,
  ErrorState,
  NoLanguagesEmptyState,
  AudioPlayer,
} from '@/components/feedback'
import { WordSearchDropdown } from '@/components/word'
import { useNextSense, useCreateCard, useJobStatus, useSkipSense } from '@/api/addWords'
import { useDeleteCard, useCard, cardKeys } from '@/api/cards'
import { useQueryClient } from '@tanstack/react-query'
import { useDecks } from '@/api/decks'
import { usePreferences } from '@/api/preferences'
import { useAppConfig } from '@/api/config'
import { useIsMobile } from '@/hooks/useMediaQuery'
import { useHotkey } from '@/hooks/useHotkey'
import { useToast } from '@/components/feedback/Toast'
import 'wired-elements'

type PageState = 'loading' | 'editing' | 'creating' | 'reviewing' | 'empty' | 'error' | 'no-decks'

// Data for the card we just created (for review screen)
interface CreatedCard {
  word: string
  ipa?: string
  definition?: string
  example?: string
  image_url?: string | null
  audio_word_url?: string | null
  audio_sentence_url?: string | null
}

// Timeout for image generation before auto-navigating
const IMAGE_GENERATION_TIMEOUT_MS = 10000

// ============================================
// Styles
// ============================================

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
  paddingTop: '4.5rem',
}

const contentStyles: CSSProperties = {
  width: '100%',
  maxWidth: '480px',
  display: 'flex',
  flexDirection: 'column',
  gap: '20px',
}

// Top row: deck selector (left) and skip card (right)
const topRowStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
}

const centerContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '60vh',
  padding: '24px 16px',
}

const topAlignedContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  padding: '24px 16px',
}

// Main card
const cardInnerStyles: CSSProperties = {
  padding: '20px',
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
}

// Word row - left aligned
const wordRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'flex-start',
  gap: '12px',
}

const wordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '2rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const ipaStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
}

// Divider
const dividerStyles: CSSProperties = {
  height: '1px',
  background: 'var(--color-border)',
  margin: '4px 0',
}

// Meaning - left aligned
const meaningStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1.125rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'left',
}

// Prompt section
const promptSectionStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
  marginTop: '8px',
}

const textareaInnerStyles: CSSProperties = {
  padding: '12px 14px',
}

// Textarea - matches active nav when typing (1.3rem, 700)
const textareaStyles: CSSProperties = {
  width: '100%',
  minHeight: '80px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.3rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  background: 'transparent',
  border: 'none',
  resize: 'none',
  outline: 'none',
  lineHeight: 1.4,
}

// Inline dropdown container - fits content
const inlineDropdownStyles: CSSProperties = {
  position: 'relative',
  display: 'inline-block',
}

// Style + create button row inside card
const styleCreateRowStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  marginTop: '4px',
}

// Dropdown trigger
const dropdownTriggerStyles: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  gap: '8px',
  padding: '12px 16px',
  cursor: 'pointer',
  userSelect: 'none',
}

const dropdownValueStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const dropdownArrowStyles: CSSProperties = {
  fontSize: '0.7rem',
  color: 'var(--color-ink-tertiary)',
  transition: 'transform 0.2s ease',
}

const dropdownMenuStyles: CSSProperties = {
  position: 'absolute',
  top: 'calc(100% + 4px)',
  left: 0,
  minWidth: '100%',
  zIndex: 100,
}

const dropdownListStyles: CSSProperties = {
  padding: '6px 0',
}

const dropdownItemStyles: CSSProperties = {
  padding: '10px 14px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  color: 'var(--color-ink-secondary)',
  cursor: 'pointer',
  transition: 'background 0.1s ease',
}

// Sketchy button inner
const sketchyBtnInnerStyles: CSSProperties = {
  padding: '12px 16px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  textAlign: 'center',
  whiteSpace: 'nowrap',
  textTransform: 'capitalize',
}

// Creating state
const creatingContainerStyles: CSSProperties = {
  ...centerContainerStyles,
  gap: '16px',
}

const creatingTextStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '1rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  textAlign: 'center',
}

// Reviewing state - post-creation card preview
const reviewingContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  gap: '24px',
  padding: '24px 16px',
}

const reviewingTitleStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.4rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
  textAlign: 'center',
}

// Button row for reviewing state - matches card width
const reviewingButtonRowStyles: CSSProperties = {
  width: '340px',
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
}

// ============================================
// Component
// ============================================

export default function CreatePage(): ReactNode {
  // Mobile/sidebar state
  const isMobile = useIsMobile()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)

  // State
  const [selectedDeckId, setSelectedDeckId] = useState<string | null>(null)
  const [pageState, setPageState] = useState<PageState>('loading')
  const [imagePrompt, setImagePrompt] = useState('')
  const [imageStyle, setImageStyle] = useState<string>('')
  const [currentJobId, setCurrentJobId] = useState<string | null>(null)
  const [isStyleDropdownOpen, setIsStyleDropdownOpen] = useState(false)
  const [isDeckDropdownOpen, setIsDeckDropdownOpen] = useState(false)
  const [createdCard, setCreatedCard] = useState<CreatedCard | null>(null)
  const [createdCardId, setCreatedCardId] = useState<string | null>(null)
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Manually selected sense (from search)
  const [selectedSense, setSelectedSense] = useState<{
    word: string
    senseId: string
    meaning: string
    ipa?: string
    example?: string
  } | null>(null)

  const { showToast } = useToast()

  // Fetch decks
  const { data: decks, isLoading: isLoadingDecks } = useDecks()
  const { data: appConfig } = useAppConfig()

  // Auto-select first deck when decks load
  useEffect(() => {
    if (decks && decks.length > 0 && !selectedDeckId) {
      setSelectedDeckId(decks[0].id) // eslint-disable-line react-hooks/set-state-in-effect
    }
  }, [decks, selectedDeckId])

  // Get selected deck info
  const selectedDeck = decks?.find((d) => d.id === selectedDeckId)
  const languageCode = selectedDeck?.language ?? 'es'

  // API hooks
  const {
    data: nextSense,
    isLoading: isLoadingSense,
    error: senseError,
    refetch: refetchSense,
  } = useNextSense(selectedDeckId ?? '')

  const createCardMutation = useCreateCard()
  const jobStatusQuery = useJobStatus(currentJobId)
  const skipSenseMutation = useSkipSense()
  const deleteCardMutation = useDeleteCard()

  // Fetch the created card to get full data including audio URLs
  const queryClient = useQueryClient()
  const { data: fetchedCard } = useCard(createdCardId ?? '', { includeStatus: true })
  const isAudioReady =
    fetchedCard?.elements?.audio_word?.status === 'ready' &&
    (fetchedCard?.elements?.audio_sentence?.status === 'ready' ||
      fetchedCard?.elements?.audio_sentence?.status === 'not_needed')

  // Poll for card data while in reviewing state until audio is ready
  useEffect(() => {
    if (pageState !== 'reviewing' || !createdCardId || isAudioReady) return

    const interval = setInterval(() => {
      void queryClient.invalidateQueries({
        queryKey: [...cardKeys.detail(createdCardId), { includeStatus: true }],
      })
    }, 2000)

    return () => clearInterval(interval)
  }, [pageState, createdCardId, isAudioReady, queryClient])

  // Get config and preferences
  const { data: preferences } = usePreferences(languageCode)
  const imageStyles = appConfig?.image_styles ?? []
  const defaultImageStyle =
    preferences?.default_image_style ?? appConfig?.defaults.image_style ?? 'ghibli'

  // Reset prompt when sense changes
  useEffect(() => {
    if (nextSense) {
      setImagePrompt('') // eslint-disable-line react-hooks/set-state-in-effect
      setPageState('editing')
    }
  }, [nextSense])

  // Set default image style
  useEffect(() => {
    if (!imageStyle && defaultImageStyle) {
      setImageStyle(defaultImageStyle) // eslint-disable-line react-hooks/set-state-in-effect
    }
  }, [imageStyle, defaultImageStyle])

  // Handle job status changes
  useEffect(() => {
    if (jobStatusQuery.data) {
      const { status, error, result } = jobStatusQuery.data
      if (status === 'completed' && (nextSense || selectedSense)) {
        if (timeoutRef.current) {
          clearTimeout(timeoutRef.current)
          timeoutRef.current = null
        }
        // Store the created card data for review screen
        const senseToUse = selectedSense ?? nextSense
        if (senseToUse) {
          setCreatedCard({
            // eslint-disable-line react-hooks/set-state-in-effect
            word: selectedSense?.word ?? nextSense?.word ?? '',
            ipa: selectedSense?.ipa ?? nextSense?.ipa,
            definition: selectedSense?.meaning ?? nextSense?.sense.meaning,
            example: selectedSense?.example ?? nextSense?.sense.example,
            image_url: result?.image_url,
            audio_word_url: result?.audio_word_url,
            audio_sentence_url: result?.audio_sentence_url,
          })
          setPageState('reviewing')
        }
        setCurrentJobId(null)
      } else if (status === 'failed') {
        if (timeoutRef.current) {
          clearTimeout(timeoutRef.current)
          timeoutRef.current = null
        }
        console.error('Job failed:', error)
        setPageState('error')
        setCurrentJobId(null)
      }
    }
  }, [jobStatusQuery.data, nextSense, selectedSense])

  // Cleanup timeout
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current)
      }
    }
  }, [])

  // Handle loading state
  useEffect(() => {
    if (isLoadingDecks) {
      setPageState('loading') // eslint-disable-line react-hooks/set-state-in-effect
    } else if (!decks || decks.length === 0) {
      setPageState('no-decks')
    } else if (isLoadingSense && selectedDeckId) {
      setPageState('loading')
    } else if (senseError) {
      const is404 = (senseError as { status?: number })?.status === 404
      setPageState(is404 ? 'empty' : 'error')
    }
  }, [isLoadingDecks, decks, isLoadingSense, senseError, selectedDeckId])

  // Handlers
  // Note: handleDeckChange is currently unused but kept for future deck switching functionality
  // const _handleDeckChange = useCallback((deckId: string) => {
  //   setSelectedDeckId(deckId)
  //   setIsDeckDropdownOpen(false)
  //   setPageState('loading')
  //   setImagePrompt('')
  // }, [])

  const handleCreateCard = useCallback(async () => {
    // Use selectedSense if available, otherwise nextSense
    const senseToUse = selectedSense ?? nextSense
    if (!selectedDeckId || !senseToUse) return

    setPageState('creating')

    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current)
    }

    // Determine which fields to use based on source
    const word = selectedSense ? selectedSense.word : nextSense!.word
    // sense_id is the database ID (number), sense_group_id is the hash (string)
    const senseId = selectedSense ? parseInt(selectedSense.senseId, 10) : nextSense!.sense.sense_id
    const senseGroupId = selectedSense ? selectedSense.senseId : nextSense!.sense.id

    try {
      const result = await createCardMutation.mutateAsync({
        deck_id: selectedDeckId,
        word,
        sense_id: senseId,
        sense_group_id: senseGroupId,
        prompt: imagePrompt,
        image_style: imageStyle,
      })
      setCurrentJobId(result.job_id)
      setCreatedCardId(result.id)

      timeoutRef.current = setTimeout(() => {
        setCurrentJobId((currentId) => {
          if (currentId === result.job_id) {
            setSelectedSense(null)
            setPageState('loading')
            void refetchSense()
            queueMicrotask(() => {
              showToast('Card created! Image generating in background.')
            })
          }
          return null
        })
      }, IMAGE_GENERATION_TIMEOUT_MS)
    } catch (error) {
      console.error('Failed to create card:', error)
      setPageState('error')
    }
  }, [
    selectedDeckId,
    nextSense,
    selectedSense,
    imagePrompt,
    imageStyle,
    createCardMutation,
    refetchSense,
    showToast,
  ])

  const handleSkipSense = useCallback(async () => {
    if (!nextSense) return
    try {
      await skipSenseMutation.mutateAsync({
        language: languageCode,
        word: nextSense.word,
        sense_id: nextSense.sense.sense_id,
        sense_group_id: nextSense.sense.id,
      })
      await refetchSense()
    } catch (error) {
      console.error('Failed to skip sense:', error)
    }
  }, [nextSense, skipSenseMutation, refetchSense, languageCode])

  const handleRetry = useCallback(async () => {
    setPageState('loading')
    await refetchSense()
  }, [refetchSense])

  // Continue to next card after reviewing
  const handleContinue = useCallback(async () => {
    showToast('Card created!')
    setCreatedCard(null)
    setCreatedCardId(null)
    setSelectedSense(null)
    setPageState('loading')
    await refetchSense()
  }, [refetchSense, showToast])

  // Recreate card - soft delete and return to editing with same word/prompt
  const handleRecreate = useCallback(async () => {
    if (!createdCardId) {
      // No card ID - just go back to editing without deleting
      console.warn('No createdCardId, going back to editing')
      setCreatedCard(null)
      setPageState('editing')
      return
    }
    try {
      await deleteCardMutation.mutateAsync(createdCardId)
      // Keep the current sense and prompt for editing
      // Don't clear selectedSense or imagePrompt
      setCreatedCard(null)
      setCreatedCardId(null)
      setPageState('editing')
    } catch (error) {
      console.error('Failed to delete card:', error)
      showToast('Failed to delete card')
    }
  }, [createdCardId, deleteCardMutation, showToast])

  // Cmd/Ctrl + Enter to create card (when editing and has prompt text)
  const canCreateCard =
    pageState === 'editing' && imagePrompt.trim().length > 0 && !!(nextSense || selectedSense)
  useHotkey({
    key: 'Enter',
    modifiers: ['meta'],
    callback: () => void handleCreateCard(),
    enabled: canCreateCard,
  })

  // Enter to continue in reviewing state
  useHotkey({
    key: 'Enter',
    callback: () => void handleContinue(),
    enabled: pageState === 'reviewing',
  })

  // Get current style label
  const currentStyleLabel = imageStyles.find((s) => s.code === imageStyle)?.name ?? 'Select style'

  // Close dropdowns when clicking outside
  useEffect(() => {
    const handleClickOutside = () => {
      setIsStyleDropdownOpen(false)
      setIsDeckDropdownOpen(false)
    }
    document.addEventListener('click', handleClickOutside)
    return () => document.removeEventListener('click', handleClickOutside)
  }, [])

  // Render content based on state
  const renderContent = () => {
    switch (pageState) {
      case 'loading':
        return (
          <div style={centerContainerStyles}>
            <Spinner size="lg" />
          </div>
        )

      case 'no-decks':
        return (
          <div style={topAlignedContainerStyles}>
            <NoLanguagesEmptyState description="Add a language on the Decks page to start creating cards." />
          </div>
        )

      case 'empty':
        return (
          <div style={centerContainerStyles}>
            <EmptyState
              title="All caught up!"
              description="There are no more words to create cards for in this deck."
            />
          </div>
        )

      case 'error':
        return (
          <div style={centerContainerStyles}>
            <ErrorState
              message="Something went wrong. We couldn't load the next word."
              onRetry={() => void handleRetry()}
            />
          </div>
        )

      case 'creating':
        return (
          <div style={creatingContainerStyles}>
            <Spinner size="lg" />
            <p style={creatingTextStyles}>
              {jobStatusQuery.data?.status === 'processing'
                ? 'Generating your card...'
                : 'Starting generation...'}
            </p>
          </div>
        )

      case 'reviewing': {
        if (!createdCard) return null
        // Get audio URLs from fetched card (more reliable than job result)
        const audioWordUrl =
          fetchedCard?.elements?.audio_word?.url ??
          fetchedCard?.audio_url ??
          createdCard.audio_word_url
        const audioSentenceUrl =
          fetchedCard?.elements?.audio_sentence?.url ?? createdCard.audio_sentence_url
        // Get image URL from fetched card or job result
        const imageUrl = fetchedCard?.image_url ?? createdCard.image_url

        return (
          <div style={reviewingContainerStyles}>
            <p style={reviewingTitleStyles}>Card Created!</p>

            {/* Flashcard - back face only (same structure as SketchyFlashcard BackFace) */}
            <div className="flashcard">
              <wired-card elevation={3}>
                <div className="flashcard__inner">
                  <div className="flashcard__header">
                    <div className="flashcard__word-row">
                      <span className="flashcard__word">{createdCard.word}</span>
                      {createdCard.ipa && (
                        <span className="flashcard__ipa">
                          /{createdCard.ipa.replace(/^\/+|\/+$/g, '')}/
                        </span>
                      )}
                      {audioWordUrl && <AudioPlayer src={audioWordUrl} size="sm" />}
                    </div>
                    {createdCard.definition && (
                      <p className="flashcard__word-definition">{createdCard.definition}</p>
                    )}
                  </div>
                  <div className="flashcard__image-container">
                    {imageUrl ? (
                      <img src={imageUrl} alt={createdCard.word} className="flashcard__image" />
                    ) : (
                      <div className="flashcard__image flashcard__image--placeholder" />
                    )}
                  </div>
                  {createdCard.example && (
                    <div className="flashcard__example">
                      <div className="flashcard__example-row">
                        <span className="flashcard__example-text">{createdCard.example}</span>
                        {audioSentenceUrl && <AudioPlayer src={audioSentenceUrl} size="sm" />}
                      </div>
                    </div>
                  )}
                </div>
              </wired-card>
            </div>

            {/* Button row - recreate (left) and continue (right) */}
            <div style={reviewingButtonRowStyles}>
              {/* Recreate button */}
              <div
                className="sketchy-btn"
                onClick={() => void handleRecreate()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    void handleRecreate()
                  }
                }}
                style={{ opacity: deleteCardMutation.isPending ? 0.6 : 1 }}
              >
                <wired-card elevation="1">
                  <div style={sketchyBtnInnerStyles}>recreate</div>
                </wired-card>
              </div>

              {/* Continue button */}
              <div
                className="sketchy-btn"
                onClick={() => void handleContinue()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    void handleContinue()
                  }
                }}
              >
                <wired-card elevation="1">
                  <div style={sketchyBtnInnerStyles}>continue</div>
                </wired-card>
              </div>
            </div>
          </div>
        )
      }

      case 'editing':
        if (!nextSense) return null
        return (
          <div style={contentStyles}>
            {/* Top row: deck selector (left) and skip card (right) */}
            <div style={topRowStyles}>
              {/* Deck selector */}
              <div style={inlineDropdownStyles}>
                <span style={{ display: 'inline-block' }}>
                  <wired-card elevation="1">
                    <div
                      style={dropdownTriggerStyles}
                      onClick={(e) => {
                        e.stopPropagation()
                        setIsDeckDropdownOpen(!isDeckDropdownOpen)
                      }}
                    >
                      <span style={dropdownValueStyles}>{selectedDeck?.name ?? 'Select deck'}</span>
                      <span
                        style={{
                          ...dropdownArrowStyles,
                          transform: isDeckDropdownOpen ? 'rotate(180deg)' : 'none',
                        }}
                      >
                        ▼
                      </span>
                    </div>
                  </wired-card>
                </span>
                {isDeckDropdownOpen && decks && decks.length > 0 && (
                  <div style={dropdownMenuStyles}>
                    <wired-card elevation="2">
                      <div style={dropdownListStyles}>
                        {decks.map((deck) => (
                          <div
                            key={deck.id}
                            style={{
                              ...dropdownItemStyles,
                              color: deck.id === selectedDeckId ? 'var(--color-accent)' : undefined,
                              fontWeight: deck.id === selectedDeckId ? 600 : undefined,
                            }}
                            onClick={(e) => {
                              e.stopPropagation()
                              if (deck.id !== selectedDeckId) {
                                setSelectedDeckId(deck.id)
                                setPageState('loading')
                                setImagePrompt('')
                                setSelectedSense(null)
                              }
                              setIsDeckDropdownOpen(false)
                            }}
                            onMouseEnter={(e) => {
                              e.currentTarget.style.background = 'var(--color-surface-alt)'
                            }}
                            onMouseLeave={(e) => {
                              e.currentTarget.style.background = 'transparent'
                            }}
                          >
                            {deck.name}
                          </div>
                        ))}
                      </div>
                    </wired-card>
                  </div>
                )}
              </div>

              {/* Skip card button */}
              <div
                className="sketchy-btn"
                onClick={() => void handleSkipSense()}
                role="button"
                tabIndex={0}
                style={{ opacity: skipSenseMutation.isPending ? 0.6 : 1 }}
              >
                <wired-card elevation="1">
                  <div style={sketchyBtnInnerStyles}>skip card</div>
                </wired-card>
              </div>
            </div>

            {/* Word search */}
            <WordSearchDropdown
              language={languageCode}
              mode="select"
              placeholder="Search your word..."
              onSenseSelect={(word, senseId, data) => {
                setSelectedSense({
                  word,
                  senseId,
                  meaning: data.meaning,
                  ipa: data.ipa,
                  example: data.example,
                })
                setImagePrompt('')
              }}
              onClear={() => setSelectedSense(null)}
              onHasCardClick={(word, meaning) => {
                showToast(`"${word}" (${meaning}) already has a card`)
              }}
            />

            {/* Main sense card */}
            <wired-card elevation="2">
              <div style={cardInnerStyles}>
                {/* Word row */}
                <div style={wordRowStyles}>
                  <h1 style={wordStyles}>{selectedSense?.word ?? nextSense.word}</h1>
                  <span style={ipaStyles}>{selectedSense?.ipa ?? nextSense.ipa}</span>
                </div>

                {/* Divider */}
                <div style={dividerStyles} />

                {/* Meaning */}
                <p style={meaningStyles}>{selectedSense?.meaning ?? nextSense.sense.meaning}</p>

                {/* Prompt section */}
                <div style={promptSectionStyles}>
                  {/* Textarea */}
                  <wired-card elevation="1">
                    <div style={textareaInnerStyles}>
                      <textarea
                        className="sketchy-input-placeholder"
                        style={textareaStyles}
                        placeholder="Describe the image you want to generate..."
                        value={imagePrompt}
                        onChange={(e) => setImagePrompt(e.target.value)}
                        rows={3}
                      />
                    </div>
                  </wired-card>

                  {/* Style dropdown + create card row */}
                  <div style={styleCreateRowStyles}>
                    {/* Style dropdown - fits content */}
                    <div style={inlineDropdownStyles}>
                      <span style={{ display: 'inline-block' }}>
                        <wired-card elevation="1">
                          <div
                            style={dropdownTriggerStyles}
                            onClick={(e) => {
                              e.stopPropagation()
                              setIsStyleDropdownOpen(!isStyleDropdownOpen)
                            }}
                          >
                            <span style={dropdownValueStyles}>{currentStyleLabel}</span>
                            <span
                              style={{
                                ...dropdownArrowStyles,
                                transform: isStyleDropdownOpen ? 'rotate(180deg)' : 'none',
                              }}
                            >
                              ▼
                            </span>
                          </div>
                        </wired-card>
                      </span>
                      {isStyleDropdownOpen && (
                        <div style={dropdownMenuStyles}>
                          <wired-card elevation="2">
                            <div style={dropdownListStyles}>
                              {imageStyles.map((style) => (
                                <div
                                  key={style.code}
                                  style={{
                                    ...dropdownItemStyles,
                                    color:
                                      style.code === imageStyle ? 'var(--color-accent)' : undefined,
                                    fontWeight: style.code === imageStyle ? 600 : undefined,
                                  }}
                                  onClick={(e) => {
                                    e.stopPropagation()
                                    setImageStyle(style.code)
                                    setIsStyleDropdownOpen(false)
                                  }}
                                  onMouseEnter={(e) => {
                                    e.currentTarget.style.background = 'var(--color-surface-alt)'
                                  }}
                                  onMouseLeave={(e) => {
                                    e.currentTarget.style.background = 'transparent'
                                  }}
                                >
                                  {style.name}
                                </div>
                              ))}
                            </div>
                          </wired-card>
                        </div>
                      )}
                    </div>

                    {/* Create card button */}
                    <div
                      className="sketchy-btn"
                      onClick={() => void handleCreateCard()}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault()
                          void handleCreateCard()
                        }
                      }}
                    >
                      <wired-card elevation="1">
                        <div style={sketchyBtnInnerStyles}>create card</div>
                      </wired-card>
                    </div>
                  </div>
                </div>
              </div>
            </wired-card>
          </div>
        )

      default:
        return null
    }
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
