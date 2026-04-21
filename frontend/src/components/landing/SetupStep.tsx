/**
 * SetupStep - Language/word/style selection display
 *
 * Shows form elements for word setup configuration with real search.
 * Handwritten annotations appear above each form element.
 */

import { useState, useRef, useEffect, type CSSProperties, type ReactNode } from 'react'
import { SketchyDropdown } from '@/components/sketchy'
import { LandingSearchDropdown } from './LandingSearchDropdown'
import 'wired-elements'

// ============================================
// Image Styles (matching CreatePage)
// ============================================

const IMAGE_STYLES = [
  { code: 'ghibli', name: 'Ghibli' },
  { code: 'simpsons', name: 'Simpsons' },
  { code: 'rick_morty', name: 'Rick & Morty' },
  { code: 'marvel_comic', name: 'Marvel Comic' },
]

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '32px',
  maxWidth: '600px',
  width: '100%',
  padding: '48px 24px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: 'clamp(1.75rem, 4vw, 2.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: '0 0 16px 0',
  textAlign: 'center',
}

const itemRowStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  alignItems: 'center',
}

const elementContainerStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'center',
}

const explainerStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: 'clamp(1.1rem, 1.8vw, 1.25rem)',
  fontWeight: 600,
  color: 'var(--color-ink-secondary)',
  lineHeight: 1.5,
  textAlign: 'center',
}

// Style picker dropdown styles
const styleDropdownContainerStyles: CSSProperties = {
  position: 'relative',
  width: '100%',
  maxWidth: '280px',
}

const styleDropdownTriggerStyles: CSSProperties = {
  padding: '12px 16px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  cursor: 'pointer',
}

const styleDropdownValueStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.3rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
}

const styleDropdownArrowStyles: CSSProperties = {
  fontSize: '0.8rem',
  color: 'var(--color-ink-tertiary)',
  transition: 'transform 0.2s ease',
}

const styleDropdownArrowOpenStyles: CSSProperties = {
  ...styleDropdownArrowStyles,
  transform: 'rotate(180deg)',
}

const styleDropdownMenuStyles: CSSProperties = {
  position: 'absolute',
  top: 'calc(100% + 4px)',
  left: 0,
  right: 0,
  zIndex: 1000,
}

const styleDropdownListStyles: CSSProperties = {
  padding: '6px 0',
}

const styleDropdownItemStyles: CSSProperties = {
  padding: '10px 16px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  cursor: 'pointer',
  transition: 'background-color 0.15s ease',
}

// ============================================
// Item Data
// ============================================

const SETUP_ITEMS = [
  {
    id: 'language',
    explainer: 'Pick your language',
  },
  {
    id: 'word',
    explainer: 'Search any word',
  },
  {
    id: 'style',
    explainer: 'Pick a style',
  },
]

// ============================================
// Style Picker Component
// ============================================

function StylePicker(): ReactNode {
  const [isOpen, setIsOpen] = useState(false)
  const [selectedStyle, setSelectedStyle] = useState('marvel_comic')
  const containerRef = useRef<HTMLDivElement>(null)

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

  const currentStyleLabel =
    IMAGE_STYLES.find((s) => s.code === selectedStyle)?.name ?? 'Select style'

  return (
    <div ref={containerRef} style={styleDropdownContainerStyles}>
      <wired-card elevation="1">
        <div style={styleDropdownTriggerStyles} onClick={() => setIsOpen(!isOpen)}>
          <span style={styleDropdownValueStyles}>{currentStyleLabel}</span>
          <span style={isOpen ? styleDropdownArrowOpenStyles : styleDropdownArrowStyles}>▼</span>
        </div>
      </wired-card>

      {isOpen && (
        <div style={styleDropdownMenuStyles}>
          <wired-card elevation="2">
            <div style={styleDropdownListStyles}>
              {IMAGE_STYLES.map((style) => (
                <div
                  key={style.code}
                  style={{
                    ...styleDropdownItemStyles,
                    color: style.code === selectedStyle ? 'var(--color-accent)' : undefined,
                    fontWeight: style.code === selectedStyle ? 700 : 600,
                  }}
                  onClick={() => {
                    setSelectedStyle(style.code)
                    setIsOpen(false)
                  }}
                  onMouseEnter={(e) => {
                    ;(e.target as HTMLElement).style.backgroundColor = 'var(--color-surface-alt)'
                  }}
                  onMouseLeave={(e) => {
                    ;(e.target as HTMLElement).style.backgroundColor = 'transparent'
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
  )
}

// ============================================
// Setup Item Component
// ============================================

interface SetupItemProps {
  item: (typeof SETUP_ITEMS)[number]
  language: string
  onLanguageChange: (lang: string) => void
}

function SetupItem({ item, language, onLanguageChange }: SetupItemProps): ReactNode {
  return (
    <div style={itemRowStyles}>
      <span style={explainerStyles}>{item.explainer}</span>
      <div style={elementContainerStyles}>
        <SetupElement id={item.id} language={language} onLanguageChange={onLanguageChange} />
      </div>
    </div>
  )
}

// ============================================
// Main Component
// ============================================

export function SetupStep(): ReactNode {
  const [language, setLanguage] = useState('pt')

  return (
    <div style={containerStyles}>
      <h2 style={titleStyles}>Choose your word</h2>
      {SETUP_ITEMS.map((item) => (
        <SetupItem key={item.id} item={item} language={language} onLanguageChange={setLanguage} />
      ))}
    </div>
  )
}

// ============================================
// Individual Elements
// ============================================

interface SetupElementProps {
  id: string
  language: string
  onLanguageChange: (lang: string) => void
}

function SetupElement({ id, language, onLanguageChange }: SetupElementProps): ReactNode {
  switch (id) {
    case 'language':
      return (
        <SketchyDropdown
          value={language}
          options={[
            { value: 'es', label: '🇪🇸 Spanish' },
            { value: 'de', label: '🇩🇪 German' },
            { value: 'fr', label: '🇫🇷 French' },
            { value: 'it', label: '🇮🇹 Italian' },
            { value: 'pt', label: '🇵🇹 Portuguese' },
          ]}
          onChange={onLanguageChange}
        />
      )

    case 'word':
      return (
        <LandingSearchDropdown
          language={language}
          placeholder="Search a word..."
          defaultValue="praia"
        />
      )

    case 'style':
      return <StylePicker />

    default:
      return null
  }
}
