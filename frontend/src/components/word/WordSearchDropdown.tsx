import {
  useState,
  useRef,
  useEffect,
  useCallback,
  type ReactNode,
  type CSSProperties,
  type KeyboardEvent,
} from 'react'
import { useDictionarySearch, useWordDetails, type SearchResult, type WordSense } from '@/api/dictionary'
import { Spinner } from '@/components/feedback/Spinner'
import 'wired-elements'

// ============================================
// Types
// ============================================

export interface SenseData {
  senseId: string
  meaning: string
  definition?: string
  example?: string
  ipa?: string
  status?: 'available' | 'skipped' | 'has_card'
}

export interface WordSearchDropdownProps {
  language: string
  placeholder?: string
  mode: 'select' | 'add'
  onSenseSelect?: (word: string, senseId: string, data: SenseData) => void
  onAddWord?: (word: string, senseCount: number) => void
  onAddSense?: (word: string, senseId: string, meaning: string) => void
  onClear?: () => void
  onHasCardClick?: (word: string, meaning: string) => void
}

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
}

const inputInnerStyles: CSSProperties = {
  padding: '12px 16px',
}

const inputStyles: CSSProperties = {
  width: '100%',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.3rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  background: 'transparent',
  border: 'none',
  outline: 'none',
}

const dropdownStyles: CSSProperties = {
  position: 'absolute',
  top: 'calc(100% + 4px)',
  left: 0,
  right: 0,
  zIndex: 1000,
  maxHeight: '320px',
  overflow: 'hidden',
}

const dropdownListStyles: CSSProperties = {
  maxHeight: '304px',
  overflowY: 'auto',
  padding: '6px 0',
}

const loadingStyles: CSSProperties = {
  padding: '24px',
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
}

const emptyStyles: CSSProperties = {
  padding: '16px 14px',
  fontFamily: 'var(--font-content)',
  fontSize: '0.95rem',
  color: 'var(--color-ink-tertiary)',
  textAlign: 'center',
}

// Word row styles
const wordRowStyles: CSSProperties = {
  cursor: 'pointer',
  transition: 'background-color 0.15s ease',
}

const wordRowHighlightedStyles: CSSProperties = {
  ...wordRowStyles,
  background: 'var(--color-surface-alt)',
}

const wordRowHeaderStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  padding: '10px 14px',
}

const wordRowArrowStyles: CSSProperties = {
  fontSize: '0.7rem',
  color: 'var(--color-ink-tertiary)',
  marginRight: '8px',
  transition: 'transform 0.2s ease',
}

const wordRowArrowExpandedStyles: CSSProperties = {
  ...wordRowArrowStyles,
  transform: 'rotate(90deg)',
}

const wordRowInfoStyles: CSSProperties = {
  flex: 1,
  display: 'flex',
  alignItems: 'center',
  gap: '10px',
  minWidth: 0,
}

const wordRowWordStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.15rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const wordRowCountStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.85rem',
  color: 'var(--color-ink-tertiary)',
}

const wordRowAddBtnStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '28px',
  height: '28px',
  border: 'none',
  borderRadius: '4px',
  background: 'transparent',
  color: 'var(--color-ink-tertiary)',
  cursor: 'pointer',
  opacity: 0,
  transition: 'opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease',
  flexShrink: 0,
}

const wordRowAddBtnVisibleStyles: CSSProperties = {
  ...wordRowAddBtnStyles,
  opacity: 1,
}

const dividerStyles: CSSProperties = {
  height: '1px',
  margin: '0 14px',
  background: 'var(--color-border)',
}

// Sense styles
const sensesContainerStyles: CSSProperties = {
  paddingLeft: '20px',
}

const senseRowBaseStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  padding: '8px 10px',
  borderRadius: '4px',
  transition: 'background-color 0.15s ease',
  gap: '8px',
}

const senseRowStyles: CSSProperties = {
  ...senseRowBaseStyles,
  cursor: 'pointer',
}

const senseRowHighlightedStyles: CSSProperties = {
  ...senseRowStyles,
  background: 'rgba(0, 0, 0, 0.04)',
}

const senseRowAddableHighlightedStyles: CSSProperties = {
  ...senseRowStyles,
  background: 'rgba(184, 92, 56, 0.08)',
}

// Disabled sense (has_card)
const senseRowDisabledStyles: CSSProperties = {
  ...senseRowBaseStyles,
  cursor: 'not-allowed',
  opacity: 0.5,
}

// Skipped sense
const senseRowSkippedStyles: CSSProperties = {
  ...senseRowStyles,
  opacity: 0.7,
}

const senseRowSkippedHighlightedStyles: CSSProperties = {
  ...senseRowSkippedStyles,
  background: 'rgba(0, 0, 0, 0.04)',
}

const senseTextStyles: CSSProperties = {
  flex: 1,
  fontFamily: 'var(--font-content)',
  fontSize: '0.95rem',
  color: 'var(--color-ink-secondary)',
}

// Status badge styles
const statusBadgeBaseStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.7rem',
  fontWeight: 600,
  padding: '2px 6px',
  borderRadius: '4px',
  textTransform: 'uppercase',
  letterSpacing: '0.02em',
  flexShrink: 0,
}

const statusBadgeHasCardStyles: CSSProperties = {
  ...statusBadgeBaseStyles,
  background: 'var(--color-surface-pressed)',
  color: 'var(--color-ink-tertiary)',
}

const statusBadgeSkippedStyles: CSSProperties = {
  ...statusBadgeBaseStyles,
  background: 'rgba(184, 92, 56, 0.15)',
  color: 'var(--color-accent)',
}

// ============================================
// Sub-components
// ============================================

interface WordSearchSenseProps {
  sense: WordSense
  isHighlighted: boolean
  isAddable: boolean
  onClick: () => void
  onDisabledClick?: () => void
}

function WordSearchSense({
  sense,
  isHighlighted,
  isAddable,
  onClick,
  onDisabledClick,
}: WordSearchSenseProps): ReactNode {
  const isDisabled = sense.status === 'has_card'
  const isSkipped = sense.status === 'skipped'

  // Determine style based on status and highlight
  let style: CSSProperties
  if (isDisabled) {
    style = senseRowDisabledStyles
  } else if (isSkipped) {
    style = isHighlighted ? senseRowSkippedHighlightedStyles : senseRowSkippedStyles
  } else if (isHighlighted) {
    style = isAddable ? senseRowAddableHighlightedStyles : senseRowHighlightedStyles
  } else {
    style = senseRowStyles
  }

  const handleClick = () => {
    if (isDisabled) {
      onDisabledClick?.()
    } else {
      onClick()
    }
  }

  return (
    <div style={style} onClick={handleClick} data-sense-id={sense.id}>
      <span style={senseTextStyles}>{sense.meaning}</span>
      {isDisabled && <span style={statusBadgeHasCardStyles}>has card</span>}
      {isSkipped && <span style={statusBadgeSkippedStyles}>skipped</span>}
    </div>
  )
}

interface WordSearchRowProps {
  word: SearchResult
  wordIndex: number
  isHighlighted: boolean
  isExpanded: boolean
  highlightedSenseIndex: number
  mode: 'select' | 'add'
  language: string
  onToggleExpand: () => void
  onAddWord?: () => void
  onSelectSense: (sense: WordSense) => void
  onAddSense?: (sense: WordSense) => void
  onHasCardClick?: (meaning: string) => void
}

function WordSearchRow({
  word,
  wordIndex,
  isHighlighted,
  isExpanded,
  highlightedSenseIndex,
  mode,
  language,
  onToggleExpand,
  onAddWord,
  onSelectSense,
  onAddSense,
  onHasCardClick,
}: WordSearchRowProps): ReactNode {
  // Fetch word details when expanded
  const { data: wordDetails, isLoading: isLoadingSenses } = useWordDetails(
    language,
    word.word,
    { enabled: isExpanded }
  )

  const handleHeaderClick = (e: React.MouseEvent) => {
    // Don't expand if clicking add button
    if ((e.target as HTMLElement).closest('[data-add-btn]')) return
    onToggleExpand()
  }

  const handleAddClick = (e: React.MouseEvent) => {
    e.stopPropagation()
    onAddWord?.()
  }

  return (
    <div
      style={isHighlighted && !isExpanded ? wordRowHighlightedStyles : wordRowStyles}
      data-word={word.word}
      data-word-index={wordIndex}
    >
      <div style={wordRowHeaderStyles} onClick={handleHeaderClick}>
        <span style={isExpanded ? wordRowArrowExpandedStyles : wordRowArrowStyles}>▶</span>
        <div style={wordRowInfoStyles}>
          <span style={wordRowWordStyles}>{word.word}</span>
          <span style={wordRowCountStyles}>({word.sense_count})</span>
        </div>
        {mode === 'add' && (
          <button
            style={isHighlighted ? wordRowAddBtnVisibleStyles : wordRowAddBtnStyles}
            onClick={handleAddClick}
            data-add-btn
            aria-label={`Add ${word.word}`}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
            </svg>
          </button>
        )}
      </div>

      {isExpanded && (
        <div style={sensesContainerStyles}>
          {isLoadingSenses ? (
            <div style={loadingStyles}>
              <Spinner size="sm" />
            </div>
          ) : wordDetails?.senses ? (
            wordDetails.senses.map((sense, senseIndex) => (
              <WordSearchSense
                key={sense.id}
                sense={sense}
                isHighlighted={senseIndex === highlightedSenseIndex}
                isAddable={mode === 'add'}
                onClick={() => {
                  if (mode === 'add' && onAddSense) {
                    onAddSense(sense)
                  } else {
                    onSelectSense(sense)
                  }
                }}
                onDisabledClick={() => onHasCardClick?.(sense.meaning)}
              />
            ))
          ) : null}
        </div>
      )}
    </div>
  )
}

// ============================================
// Main Component
// ============================================

export function WordSearchDropdown({
  language,
  placeholder = 'Search your word...',
  mode,
  onSenseSelect,
  onAddWord,
  onAddSense,
  onClear,
  onHasCardClick,
}: WordSearchDropdownProps): ReactNode {
  const [query, setQuery] = useState('')
  const [isOpen, setIsOpen] = useState(false)
  const [expandedWord, setExpandedWord] = useState<string | null>(null)
  const [highlightedWordIndex, setHighlightedWordIndex] = useState(0)
  const [highlightedSenseIndex, setHighlightedSenseIndex] = useState(-1)

  const inputRef = useRef<HTMLInputElement>(null)
  const dropdownRef = useRef<HTMLDivElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  // Search with debouncing
  const { data: searchResults, isLoading } = useDictionarySearch(language, query)
  const words = searchResults?.words ?? []

  // Fetch expanded word details for keyboard navigation
  const { data: expandedWordDetails } = useWordDetails(
    language,
    expandedWord ?? '',
    { enabled: Boolean(expandedWord) }
  )

  // Reset state when query changes
  useEffect(() => {
    setHighlightedWordIndex(0)
    setHighlightedSenseIndex(-1)
    setExpandedWord(null)
  }, [query])

  // Open dropdown when we have results
  useEffect(() => {
    if (query.length >= 2 && words.length > 0) {
      setIsOpen(true)
    } else if (query.length < 2) {
      setIsOpen(false)
    }
  }, [query, words.length])

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false)
      }
    }
    document.addEventListener('click', handleClickOutside)
    return () => document.removeEventListener('click', handleClickOutside)
  }, [])

  // Handle input change
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setQuery(value)
    if (value === '') {
      setIsOpen(false)
      onClear?.()
    }
  }, [onClear])

  // Handle input focus
  const handleInputFocus = useCallback(() => {
    if (query.length >= 2 && words.length > 0) {
      setIsOpen(true)
    }
  }, [query, words.length])

  // Handle sense selection (select mode)
  const handleSelectSense = useCallback((word: string, sense: WordSense, ipa?: string) => {
    // Don't allow selection of senses that already have cards
    if (sense.status === 'has_card') {
      onHasCardClick?.(word, sense.meaning)
      return
    }

    if (onSenseSelect) {
      onSenseSelect(word, sense.id, {
        senseId: sense.id,
        meaning: sense.meaning,
        definition: sense.definition,
        example: sense.example,
        ipa,
        status: sense.status,
      })
    }
    setQuery('')
    setIsOpen(false)
  }, [onSenseSelect, onHasCardClick])

  // Handle word add (add mode)
  const handleAddWord = useCallback((word: string, senseCount: number) => {
    if (onAddWord) {
      onAddWord(word, senseCount)
    }
    setQuery('')
    setIsOpen(false)
  }, [onAddWord])

  // Handle sense add (add mode)
  const handleAddSense = useCallback((word: string, sense: WordSense) => {
    // Don't allow adding senses that already have cards
    if (sense.status === 'has_card') {
      onHasCardClick?.(word, sense.meaning)
      return
    }

    if (onAddSense) {
      onAddSense(word, sense.id, sense.meaning)
    }
    setQuery('')
    setIsOpen(false)
  }, [onAddSense, onHasCardClick])

  // Keyboard navigation
  const handleKeyDown = useCallback((e: KeyboardEvent<HTMLInputElement>) => {
    if (!isOpen || words.length === 0) return

    const currentWord = words[highlightedWordIndex]
    const currentSenses = expandedWordDetails?.senses ?? []

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault()
        if (expandedWord && highlightedSenseIndex < currentSenses.length - 1) {
          // Move down within senses
          setHighlightedSenseIndex((prev) => prev + 1)
        } else if (!expandedWord && highlightedWordIndex < words.length - 1) {
          // Move to next word
          setHighlightedWordIndex((prev) => prev + 1)
          setHighlightedSenseIndex(-1)
        }
        break

      case 'ArrowUp':
        e.preventDefault()
        if (expandedWord && highlightedSenseIndex > 0) {
          // Move up within senses
          setHighlightedSenseIndex((prev) => prev - 1)
        } else if (expandedWord && highlightedSenseIndex === 0) {
          // At first sense, go back to word (collapse behavior)
          setHighlightedSenseIndex(-1)
        } else if (!expandedWord && highlightedWordIndex > 0) {
          // Move to previous word
          setHighlightedWordIndex((prev) => prev - 1)
          setHighlightedSenseIndex(-1)
        }
        break

      case 'Enter':
        e.preventDefault()
        if (e.metaKey || e.ctrlKey) {
          // Cmd/Ctrl+Enter: Quick add word (add mode)
          if (mode === 'add' && currentWord) {
            handleAddWord(currentWord.word, currentWord.sense_count)
          }
        } else if (!expandedWord && currentWord) {
          // Expand the word
          setExpandedWord(currentWord.word)
          setHighlightedSenseIndex(0)
        } else if (expandedWord && highlightedSenseIndex >= 0 && currentSenses[highlightedSenseIndex]) {
          // Select/add the sense
          const sense = currentSenses[highlightedSenseIndex]
          if (mode === 'add') {
            handleAddSense(expandedWord, sense)
          } else {
            handleSelectSense(expandedWord, sense, expandedWordDetails?.ipa)
          }
        }
        break

      case 'Escape':
        e.preventDefault()
        if (expandedWord) {
          // Collapse expanded word first
          setExpandedWord(null)
          setHighlightedSenseIndex(-1)
        } else {
          // Close dropdown
          setIsOpen(false)
        }
        break

      case 'ArrowLeft':
        // Collapse if expanded
        if (expandedWord) {
          e.preventDefault()
          setExpandedWord(null)
          setHighlightedSenseIndex(-1)
        }
        break

      case 'ArrowRight':
        // Expand if not expanded
        if (!expandedWord && currentWord) {
          e.preventDefault()
          setExpandedWord(currentWord.word)
          setHighlightedSenseIndex(0)
        }
        break
    }
  }, [
    isOpen,
    words,
    highlightedWordIndex,
    highlightedSenseIndex,
    expandedWord,
    expandedWordDetails,
    mode,
    handleAddWord,
    handleAddSense,
    handleSelectSense,
  ])

  // Scroll highlighted item into view
  useEffect(() => {
    if (!dropdownRef.current) return

    const highlightedEl = dropdownRef.current.querySelector(
      `[data-word-index="${highlightedWordIndex}"]`
    )
    if (highlightedEl) {
      highlightedEl.scrollIntoView({ block: 'nearest' })
    }
  }, [highlightedWordIndex])

  return (
    <div ref={containerRef} style={containerStyles}>
      <wired-card elevation="1">
        <div style={inputInnerStyles}>
          <input
            ref={inputRef}
            type="text"
            style={inputStyles}
            placeholder={placeholder}
            value={query}
            onChange={handleInputChange}
            onFocus={handleInputFocus}
            onKeyDown={handleKeyDown}
            autoComplete="off"
          />
        </div>
      </wired-card>

      {isOpen && (
        <div style={dropdownStyles}>
          <wired-card elevation="2">
            <div ref={dropdownRef} style={dropdownListStyles}>
              {isLoading ? (
                <div style={loadingStyles}>
                  <Spinner size="sm" />
                </div>
              ) : words.length === 0 && query.length >= 2 ? (
                <div style={emptyStyles}>No words found</div>
              ) : (
                words.map((word, index) => (
                  <div key={word.word}>
                    <WordSearchRow
                      word={word}
                      wordIndex={index}
                      isHighlighted={index === highlightedWordIndex}
                      isExpanded={expandedWord === word.word}
                      highlightedSenseIndex={expandedWord === word.word ? highlightedSenseIndex : -1}
                      mode={mode}
                      language={language}
                      onToggleExpand={() => {
                        if (expandedWord === word.word) {
                          setExpandedWord(null)
                          setHighlightedSenseIndex(-1)
                        } else {
                          setExpandedWord(word.word)
                          setHighlightedWordIndex(index)
                          setHighlightedSenseIndex(0)
                        }
                      }}
                      onAddWord={() => handleAddWord(word.word, word.sense_count)}
                      onSelectSense={(sense) => {
                        // Need to get IPA from expanded word details
                        const details = expandedWord === word.word ? expandedWordDetails : undefined
                        handleSelectSense(word.word, sense, details?.ipa)
                      }}
                      onAddSense={(sense) => handleAddSense(word.word, sense)}
                      onHasCardClick={(meaning) => onHasCardClick?.(word.word, meaning)}
                    />
                    {index < words.length - 1 && <div style={dividerStyles} />}
                  </div>
                ))
              )}
            </div>
          </wired-card>
        </div>
      )}
    </div>
  )
}
