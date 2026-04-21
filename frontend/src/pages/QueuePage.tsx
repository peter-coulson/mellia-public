/**
 * QueuePage - Browse words in frequency order and manage queue
 *
 * Notebook aesthetic with two-panel layout on desktop.
 * Mobile: single column word list with bottom sheet for senses.
 */

import {
  useState,
  useEffect,
  useCallback,
  useMemo,
  type CSSProperties,
  type ReactNode,
} from 'react'
import { AppLayout } from '@/components/layout/AppLayout'
import { BottomSheet } from '@/components/layout/BottomSheet'
import { QueuePanel } from '@/components/queue'
import { QueueWordRow } from '@/components/queue/QueueWordRow'
import { QueueSenseRow } from '@/components/queue/QueueSenseRow'
import {
  SketchyDropdown,
  SketchyInput,
  SketchyCard,
  type SketchyDropdownOption,
} from '@/components/sketchy'
import { Spinner } from '@/components/feedback/Spinner'
import { useToast } from '@/components/feedback/Toast'
import {
  useQueueBrowser,
  useWordDetail,
  useSkipWord,
  useRestoreWord,
  usePriorityWords,
  useAddPriorityWord,
  useRemovePriorityWord,
  useSearchQueue,
} from '@/api/queue'
import { useAppConfig, getLanguageOptions } from '@/api/config'
import type { WordSense } from '@/api/queue'

const MOBILE_BREAKPOINT = 600

const pageContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  maxWidth: '900px',
  margin: '0 auto',
  paddingTop: '1rem',
}

const headerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
  marginBottom: '1rem',
}

const headerRowMobileStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
}

const headerRowDesktopStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'row',
  alignItems: 'center',
  gap: '12px',
}

const loadingContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  height: '400px',
}

const emptyContainerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '48px 24px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  color: 'var(--color-ink-subtle)',
}

// Mobile word list panel - uses native scrolling
const mobileListStyles: CSSProperties = {
  padding: '8px',
  maxHeight: '65vh',
  overflowY: 'auto',
  WebkitOverflowScrolling: 'touch', // Smooth scrolling on iOS
}

// Bottom sheet content styles
const sheetSensesStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
}

// Section header styles
const sectionHeaderStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '0.9rem',
  fontWeight: 600,
  color: 'var(--color-ink-subtle)',
  padding: '8px 14px 4px',
  textTransform: 'uppercase',
  letterSpacing: '0.05em',
}

// Search results dropdown styles
const searchDropdownStyles: CSSProperties = {
  position: 'absolute',
  top: '100%',
  left: 0,
  right: 0,
  background: 'var(--color-surface)',
  border: '1px solid var(--color-border)',
  borderRadius: '8px',
  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
  zIndex: 100,
  maxHeight: '200px',
  overflowY: 'auto',
}

const searchResultStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '10px 14px',
  cursor: 'pointer',
  borderBottom: '1px solid var(--color-border-light)',
}

const searchResultWordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontWeight: 600,
}

const searchResultMeaningStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-subtle)',
  marginLeft: '8px',
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  whiteSpace: 'nowrap',
  flex: 1,
}

const addButtonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '24px',
  height: '24px',
  border: 'none',
  borderRadius: '50%',
  background: 'var(--color-accent)',
  color: 'white',
  cursor: 'pointer',
  fontSize: '16px',
  fontWeight: 'bold',
  flexShrink: 0,
}

export default function QueuePage(): ReactNode {
  const [language, setLanguage] = useState('es')
  const [selectedWord, setSelectedWord] = useState<string | undefined>()
  const [searchQuery, setSearchQuery] = useState('')
  const [isSearchFocused, setIsSearchFocused] = useState(false)
  const [isMobile, setIsMobile] = useState(window.innerWidth < MOBILE_BREAKPOINT)
  const [isSheetOpen, setIsSheetOpen] = useState(false)

  const { showToast } = useToast()

  // Responsive check
  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < MOBILE_BREAKPOINT
      setIsMobile(mobile)
      // Close sheet when switching to desktop
      if (!mobile) {
        setIsSheetOpen(false)
      }
    }
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [])

  // Config and language options
  const { data: appConfig } = useAppConfig()
  const languageOptions = getLanguageOptions(appConfig)

  // Data fetching
  const { data: queueData, isLoading: isLoadingQueue } = useQueueBrowser(language)
  const { data: priorityData, isLoading: isLoadingPriority } = usePriorityWords(language)
  const { data: searchData } = useSearchQueue(language, searchQuery)
  const skipWord = useSkipWord()
  const restoreWord = useRestoreWord()
  const addPriority = useAddPriorityWord()
  const removePriority = useRemovePriorityWord()

  // Priority words
  const priorityWords = useMemo(() => priorityData?.words ?? [], [priorityData?.words])
  const prioritySet = useMemo(() => new Set(priorityWords.map((w) => w.word)), [priorityWords])

  // Baseline words (filtered to exclude priority words)
  const baselineWords = useMemo(
    () => (queueData?.words ?? []).filter((w) => !prioritySet.has(w.word)),
    [queueData?.words, prioritySet]
  )

  // Combined words for navigation
  const allWords = useMemo(
    () => [...priorityWords, ...baselineWords],
    [priorityWords, baselineWords]
  )

  // Effective selected word (auto-select first on desktop, none on mobile until clicked)
  const effectiveSelectedWord = useMemo(() => {
    if (selectedWord && allWords.some((w) => w.word === selectedWord)) {
      return selectedWord
    }
    // On desktop, auto-select first word
    if (!isMobile) {
      return allWords[0]?.word
    }
    return undefined
  }, [selectedWord, allWords, isMobile])

  // Word detail
  const { data: wordDetail, isLoading: isLoadingDetail } = useWordDetail(
    language,
    effectiveSelectedWord ?? ''
  )

  // Dropdown options
  const dropdownOptions: SketchyDropdownOption[] = useMemo(
    () =>
      languageOptions.map((opt) => ({
        value: opt.value,
        label: opt.label,
      })),
    [languageOptions]
  )

  // Handlers
  const handleWordSelect = useCallback(
    (word: string) => {
      setSelectedWord(word)
      if (isMobile) {
        setIsSheetOpen(true)
      }
    },
    [isMobile]
  )

  const handleCloseSheet = useCallback(() => {
    setIsSheetOpen(false)
  }, [])

  const handleLanguageChange = useCallback((newLanguage: string) => {
    setLanguage(newLanguage)
    setSelectedWord(undefined)
    setIsSheetOpen(false)
  }, [])

  // Skip word handler
  const handleSkipWordAsync = useCallback(
    async (word: string) => {
      const previousWord = selectedWord

      // Move selection to next word
      const currentIndex = allWords.findIndex((w) => w.word === word)
      if (currentIndex < allWords.length - 1) {
        setSelectedWord(allWords[currentIndex + 1]?.word)
      } else if (currentIndex > 0) {
        setSelectedWord(allWords[currentIndex - 1]?.word)
      } else {
        setSelectedWord(undefined)
      }

      // Close sheet if skipping the currently viewed word on mobile
      if (isMobile && word === effectiveSelectedWord) {
        setIsSheetOpen(false)
      }

      try {
        const result = await skipWord.mutateAsync({ language, word })
        const skipId = result.skip_id
        showToast(`Skipped "${word}"`, {
          action: {
            label: 'Undo',
            onClick: () => {
              void restoreWord.mutateAsync({ skipId, language, word }).then(() => {
                setSelectedWord(previousWord)
              })
            },
          },
        })
      } catch {
        showToast('Failed to skip word')
        setSelectedWord(previousWord)
      }
    },
    [
      language,
      allWords,
      selectedWord,
      effectiveSelectedWord,
      isMobile,
      skipWord,
      restoreWord,
      showToast,
    ]
  )

  const handleSkipWord = useCallback(
    (word: string) => {
      void handleSkipWordAsync(word)
    },
    [handleSkipWordAsync]
  )

  const handleSkipSense = useCallback(
    (senseId: string) => {
      const currentWord = effectiveSelectedWord
      if (!currentWord) return

      void skipWord
        .mutateAsync({ language, word: currentWord, sense_id: senseId })
        .then((result) => {
          const skipId = result.skip_id
          showToast('Sense skipped', {
            action: {
              label: 'Undo',
              onClick: () => {
                void restoreWord.mutate({ skipId, language, word: currentWord, sense_id: senseId })
              },
            },
          })
        })
        .catch(() => {
          showToast('Failed to skip sense')
        })
    },
    [language, effectiveSelectedWord, skipWord, restoreWord, showToast]
  )

  // Add word to priority
  const handleAddPriority = useCallback(
    (word: string) => {
      void addPriority
        .mutateAsync({ language, word })
        .then(() => {
          showToast(`Added "${word}" to priority`)
          setSearchQuery('') // Clear search after adding
        })
        .catch(() => {
          showToast('Failed to add word to priority')
        })
    },
    [language, addPriority, showToast]
  )

  // Remove word from priority
  const handleRemovePriority = useCallback(
    (word: string) => {
      void removePriority
        .mutateAsync({ language, word })
        .then(() => {
          showToast(`Removed "${word}" from priority`)
        })
        .catch(() => {
          showToast('Failed to remove word from priority')
        })
    },
    [language, removePriority, showToast]
  )

  // Keyboard navigation (desktop only)
  useEffect(() => {
    if (isMobile) return

    const handleKeyDown = (e: KeyboardEvent): void => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) {
        return
      }

      const currentIndex = effectiveSelectedWord
        ? allWords.findIndex((w) => w.word === effectiveSelectedWord)
        : -1

      if (e.key === 'j' || e.key === 'ArrowDown') {
        e.preventDefault()
        const nextIndex = Math.min(currentIndex + 1, allWords.length - 1)
        if (allWords[nextIndex]) {
          setSelectedWord(allWords[nextIndex].word)
        }
      } else if (e.key === 'k' || e.key === 'ArrowUp') {
        e.preventDefault()
        const prevIndex = Math.max(currentIndex - 1, 0)
        if (allWords[prevIndex]) {
          setSelectedWord(allWords[prevIndex].word)
        }
      } else if (e.key === 's' && effectiveSelectedWord) {
        e.preventDefault()
        void handleSkipWordAsync(effectiveSelectedWord)
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isMobile, effectiveSelectedWord, allWords, handleSkipWordAsync])

  // Search results - filter out words already in priority
  const searchResults = useMemo(() => {
    if (!searchData?.words) return []
    return searchData.words.filter((w) => !prioritySet.has(w.word))
  }, [searchData, prioritySet])

  const showSearchDropdown = isSearchFocused && searchQuery.length >= 2 && searchResults.length > 0

  // Header component (shared between states)
  const headerContent = (
    <div style={headerStyles}>
      <div style={isMobile ? headerRowMobileStyles : headerRowDesktopStyles}>
        <SketchyDropdown
          value={language}
          options={dropdownOptions}
          onChange={handleLanguageChange}
        />
        <div style={{ position: 'relative', flex: 1 }}>
          <SketchyInput
            value={searchQuery}
            onChange={setSearchQuery}
            onFocus={() => setIsSearchFocused(true)}
            onBlur={() => {
              // Delay to allow click on dropdown
              setTimeout(() => setIsSearchFocused(false), 150)
            }}
            placeholder="Add word to front of queue..."
          />
          {showSearchDropdown && (
            <div style={searchDropdownStyles}>
              {searchResults.map((result) => (
                <div
                  key={result.word}
                  style={searchResultStyles}
                  onClick={() => handleAddPriority(result.word)}
                >
                  <span style={searchResultWordStyles}>{result.word}</span>
                  <span style={searchResultMeaningStyles}>{result.meaning}</span>
                  <button
                    type="button"
                    style={addButtonStyles}
                    aria-label={`Add ${result.word} to priority`}
                  >
                    +
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )

  // Loading state
  if (isLoadingQueue || isLoadingPriority) {
    return (
      <AppLayout>
        <div style={pageContainerStyles}>
          {headerContent}
          <div style={loadingContainerStyles}>
            <Spinner size="lg" />
          </div>
        </div>
      </AppLayout>
    )
  }

  // Empty state
  if (allWords.length === 0) {
    return (
      <AppLayout>
        <div style={pageContainerStyles}>
          {headerContent}
          <div style={emptyContainerStyles}>Queue is empty</div>
        </div>
      </AppLayout>
    )
  }

  // Mobile layout: single column word list + bottom sheet
  if (isMobile) {
    return (
      <AppLayout>
        <div style={pageContainerStyles}>
          {headerContent}

          {/* Word list - native scrolling on mobile */}
          <SketchyCard elevation={2}>
            <div style={mobileListStyles}>
              {/* Priority section */}
              {priorityWords.length > 0 && (
                <>
                  <div style={sectionHeaderStyles}>Priority</div>
                  {priorityWords.map((word, index) => (
                    <QueueWordRow
                      key={`priority-${word.word}`}
                      word={word.word}
                      senseCount={word.sense_count}
                      isSelected={false}
                      isLast={index === priorityWords.length - 1 && baselineWords.length === 0}
                      isPriority
                      onSelect={() => handleWordSelect(word.word)}
                      onRemovePriority={() => handleRemovePriority(word.word)}
                    />
                  ))}
                </>
              )}

              {/* Baseline section */}
              {baselineWords.length > 0 && (
                <>
                  {priorityWords.length > 0 && <div style={sectionHeaderStyles}>Queue</div>}
                  {baselineWords.map((word, index) => (
                    <QueueWordRow
                      key={word.word}
                      word={word.word}
                      senseCount={word.sense_count}
                      isSelected={false}
                      isLast={index === baselineWords.length - 1}
                      onSelect={() => handleWordSelect(word.word)}
                      onSkip={() => handleSkipWord(word.word)}
                    />
                  ))}
                </>
              )}
            </div>
          </SketchyCard>

          {/* Bottom sheet for senses */}
          <BottomSheet
            isOpen={isSheetOpen}
            onClose={handleCloseSheet}
            title={effectiveSelectedWord}
          >
            {isLoadingDetail ? (
              <div style={{ textAlign: 'center', padding: '24px' }}>
                <Spinner size="md" />
              </div>
            ) : wordDetail && wordDetail.senses.length > 0 ? (
              <div style={sheetSensesStyles}>
                {wordDetail.senses.map((sense: WordSense, index: number) => (
                  <QueueSenseRow
                    key={sense.id}
                    translations={sense.translations}
                    isLast={index === wordDetail.senses.length - 1}
                    onSkip={() => handleSkipSense(sense.id)}
                  />
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: 'var(--color-ink-subtle)' }}>
                No senses found
              </div>
            )}
          </BottomSheet>
        </div>
      </AppLayout>
    )
  }

  // Desktop layout: two-panel view
  return (
    <AppLayout>
      <div style={pageContainerStyles}>
        {headerContent}

        <QueuePanel
          priorityWords={priorityWords}
          baselineWords={baselineWords}
          selectedWord={effectiveSelectedWord}
          wordDetail={wordDetail}
          isLoadingDetail={isLoadingDetail}
          onWordSelect={handleWordSelect}
          onSkipWord={handleSkipWord}
          onSkipSense={handleSkipSense}
          onRemovePriority={handleRemovePriority}
        />
      </div>
    </AppLayout>
  )
}
