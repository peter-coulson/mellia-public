/**
 * LandingSearchDropdown - Client-side word search for landing page
 *
 * Uses pre-loaded word data for instant filtering without API calls.
 * Simplified version of WordSearchDropdown for demo purposes.
 */

import {
  useState,
  useRef,
  useEffect,
  useCallback,
  useMemo,
  type ReactNode,
  type CSSProperties,
  type KeyboardEvent,
} from 'react'
import 'wired-elements'
import { LANDING_WORDS, type LandingWord } from './landingWords'

// ============================================
// Types
// ============================================

export interface LandingSearchDropdownProps {
  language: string
  placeholder?: string
  defaultValue?: string
  onWordSelect?: (word: LandingWord) => void
}

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
  maxWidth: '280px',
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
  maxHeight: '280px',
  overflow: 'hidden',
}

const dropdownListStyles: CSSProperties = {
  maxHeight: '264px',
  overflowY: 'auto',
  padding: '6px 0',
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

const dividerStyles: CSSProperties = {
  height: '1px',
  margin: '0 14px',
  background: 'var(--color-border)',
}

// Sense styles
const sensesContainerStyles: CSSProperties = {
  paddingLeft: '20px',
}

const senseRowStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  padding: '8px 10px',
  borderRadius: '4px',
  transition: 'background-color 0.15s ease',
  gap: '8px',
  cursor: 'pointer',
}

const senseRowHighlightedStyles: CSSProperties = {
  ...senseRowStyles,
  background: 'rgba(0, 0, 0, 0.04)',
}

const senseTextStyles: CSSProperties = {
  flex: 1,
  fontFamily: 'var(--font-content)',
  fontSize: '0.95rem',
  color: 'var(--color-ink-secondary)',
}

// ============================================
// Sub-components
// ============================================

interface WordRowProps {
  word: LandingWord
  isHighlighted: boolean
  isExpanded: boolean
  highlightedSenseIndex: number
  onToggleExpand: () => void
  onSelectSense: () => void
}

function WordRow({
  word,
  isHighlighted,
  isExpanded,
  highlightedSenseIndex,
  onToggleExpand,
  onSelectSense,
}: WordRowProps): ReactNode {
  return (
    <div style={isHighlighted && !isExpanded ? wordRowHighlightedStyles : wordRowStyles}>
      <div style={wordRowHeaderStyles} onClick={onToggleExpand}>
        <span style={isExpanded ? wordRowArrowExpandedStyles : wordRowArrowStyles}>▶</span>
        <div style={wordRowInfoStyles}>
          <span style={wordRowWordStyles}>{word.word}</span>
          <span style={wordRowCountStyles}>({word.senses.length})</span>
        </div>
      </div>

      {isExpanded && (
        <div style={sensesContainerStyles}>
          {word.senses.map((sense, senseIndex) => (
            <div
              key={sense.id}
              style={
                senseIndex === highlightedSenseIndex ? senseRowHighlightedStyles : senseRowStyles
              }
              onClick={onSelectSense}
            >
              <span style={senseTextStyles}>{sense.meaning}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ============================================
// Main Component
// ============================================

export function LandingSearchDropdown({
  language,
  placeholder = 'Search a word...',
  defaultValue = '',
  onWordSelect,
}: LandingSearchDropdownProps): ReactNode {
  const [query, setQuery] = useState(defaultValue)
  const [isOpen, setIsOpen] = useState(false)
  const [expandedWord, setExpandedWord] = useState<string | null>(null)
  const [highlightedWordIndex, setHighlightedWordIndex] = useState(0)
  const [highlightedSenseIndex, setHighlightedSenseIndex] = useState(-1)
  const [hasInteracted, setHasInteracted] = useState(false) // Track if user has interacted

  const inputRef = useRef<HTMLInputElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  // Filter words based on query (prefix match)
  const filteredWords = useMemo(() => {
    const allWords = LANDING_WORDS[language] ?? []
    if (query.length < 2) return []
    const lowerQuery = query.toLowerCase()
    return allWords.filter((w) => w.word.toLowerCase().startsWith(lowerQuery)).slice(0, 20) // Limit results
  }, [language, query])

  // Get expanded word data
  const expandedWordData = useMemo(() => {
    if (!expandedWord) return null
    return filteredWords.find((w) => w.word === expandedWord) ?? null
  }, [filteredWords, expandedWord])

  // Reset state when query changes
  useEffect(() => {
    setHighlightedWordIndex(0) // eslint-disable-line react-hooks/set-state-in-effect
    setHighlightedSenseIndex(-1)
    setExpandedWord(null)
  }, [query])

  // Open dropdown when we have results (only after user interaction)
  useEffect(() => {
    if (!hasInteracted) return
    if (query.length >= 2 && filteredWords.length > 0) {
      setIsOpen(true) // eslint-disable-line react-hooks/set-state-in-effect
    } else if (query.length < 2) {
      setIsOpen(false)
    }
  }, [query, filteredWords.length, hasInteracted])

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent): void => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('click', handleClickOutside)
    return () => document.removeEventListener('click', handleClickOutside)
  }, [])

  // Handle input change
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    setHasInteracted(true)
    setQuery(e.target.value)
  }, [])

  // Handle input focus
  const handleInputFocus = useCallback(() => {
    setHasInteracted(true)
    if (query.length >= 2 && filteredWords.length > 0) {
      setIsOpen(true)
    }
  }, [query, filteredWords.length])

  // Handle sense selection
  const handleSelectSense = useCallback(
    (word: LandingWord) => {
      onWordSelect?.(word)
      setQuery(word.word)
      setIsOpen(false)
    },
    [onWordSelect]
  )

  // Keyboard navigation
  const handleKeyDown = useCallback(
    (e: KeyboardEvent<HTMLInputElement>) => {
      if (!isOpen || filteredWords.length === 0) return

      const currentWord = filteredWords[highlightedWordIndex]
      const currentSenses = expandedWordData?.senses ?? []

      switch (e.key) {
        case 'ArrowDown':
          e.preventDefault()
          if (expandedWord && highlightedSenseIndex < currentSenses.length - 1) {
            setHighlightedSenseIndex((prev) => prev + 1)
          } else if (!expandedWord && highlightedWordIndex < filteredWords.length - 1) {
            setHighlightedWordIndex((prev) => prev + 1)
            setHighlightedSenseIndex(-1)
          }
          break

        case 'ArrowUp':
          e.preventDefault()
          if (expandedWord && highlightedSenseIndex > 0) {
            setHighlightedSenseIndex((prev) => prev - 1)
          } else if (expandedWord && highlightedSenseIndex === 0) {
            setHighlightedSenseIndex(-1)
          } else if (!expandedWord && highlightedWordIndex > 0) {
            setHighlightedWordIndex((prev) => prev - 1)
            setHighlightedSenseIndex(-1)
          }
          break

        case 'Enter':
          e.preventDefault()
          if (!expandedWord && currentWord) {
            setExpandedWord(currentWord.word)
            setHighlightedSenseIndex(0)
          } else if (expandedWord && highlightedSenseIndex >= 0 && expandedWordData) {
            handleSelectSense(expandedWordData)
          }
          break

        case 'Escape':
          e.preventDefault()
          if (expandedWord) {
            setExpandedWord(null)
            setHighlightedSenseIndex(-1)
          } else {
            setIsOpen(false)
          }
          break

        case 'ArrowLeft':
          if (expandedWord) {
            e.preventDefault()
            setExpandedWord(null)
            setHighlightedSenseIndex(-1)
          }
          break

        case 'ArrowRight':
          if (!expandedWord && currentWord) {
            e.preventDefault()
            setExpandedWord(currentWord.word)
            setHighlightedSenseIndex(0)
          }
          break
      }
    },
    [
      isOpen,
      filteredWords,
      highlightedWordIndex,
      highlightedSenseIndex,
      expandedWord,
      expandedWordData,
      handleSelectSense,
    ]
  )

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
            <div style={dropdownListStyles}>
              {filteredWords.length === 0 && query.length >= 2 ? (
                <div style={emptyStyles}>No words found</div>
              ) : (
                filteredWords.map((word, index) => (
                  <div key={word.word}>
                    <WordRow
                      word={word}
                      isHighlighted={index === highlightedWordIndex}
                      isExpanded={expandedWord === word.word}
                      highlightedSenseIndex={
                        expandedWord === word.word ? highlightedSenseIndex : -1
                      }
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
                      onSelectSense={() => handleSelectSense(word)}
                    />
                    {index < filteredWords.length - 1 && <div style={dividerStyles} />}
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
