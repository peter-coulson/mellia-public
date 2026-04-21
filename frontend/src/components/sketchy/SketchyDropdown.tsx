/**
 * SketchyDropdown - Notebook-style dropdown selector
 *
 * Used for language selection, style selection, etc.
 */

import { useState, useRef, useEffect, type CSSProperties, type ReactNode } from 'react'
import { SketchyCard } from './SketchyCard'

export interface SketchyDropdownOption {
  value: string
  label: string
}

export interface SketchyDropdownProps {
  value: string
  options: SketchyDropdownOption[]
  onChange: (value: string) => void
  placeholder?: string
}

const containerStyles: CSSProperties = {
  position: 'relative',
  flexShrink: 0,
}

const triggerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  padding: '12px 16px',
  cursor: 'pointer',
  userSelect: 'none',
}

const valueStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const arrowStyles: CSSProperties = {
  fontSize: '0.7rem',
  color: 'var(--color-ink-tertiary)',
  transition: 'transform 0.2s ease',
}

const arrowOpenStyles: CSSProperties = {
  ...arrowStyles,
  transform: 'rotate(180deg)',
}

const menuStyles: CSSProperties = {
  position: 'absolute',
  top: 'calc(100% + 4px)',
  left: 0,
  minWidth: '100%',
  zIndex: 100,
}

const listStyles: CSSProperties = {
  padding: '6px 0',
}

const itemStyles: CSSProperties = {
  padding: '10px 14px',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  color: 'var(--color-ink-secondary)',
  cursor: 'pointer',
  transition: 'background 0.1s ease',
}

const itemHoverStyles: CSSProperties = {
  ...itemStyles,
  background: 'var(--color-surface-alt)',
}

const itemSelectedStyles: CSSProperties = {
  ...itemStyles,
  color: 'var(--color-accent)',
  fontWeight: 600,
}

export function SketchyDropdown({
  value,
  options,
  onChange,
  placeholder = 'Select...',
}: SketchyDropdownProps): ReactNode {
  const [isOpen, setIsOpen] = useState(false)
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  const selectedOption = options.find((o) => o.value === value)
  const displayValue = selectedOption?.label ?? placeholder

  // Close on outside click
  useEffect(() => {
    if (!isOpen) return

    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [isOpen])

  // Close on escape
  useEffect(() => {
    if (!isOpen) return

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsOpen(false)
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isOpen])

  const handleSelect = (optionValue: string) => {
    onChange(optionValue)
    setIsOpen(false)
  }

  return (
    <div ref={containerRef} style={containerStyles}>
      <SketchyCard elevation={1}>
        <div style={triggerStyles} onClick={() => setIsOpen(!isOpen)}>
          <span style={valueStyles}>{displayValue}</span>
          <span style={isOpen ? arrowOpenStyles : arrowStyles}>▼</span>
        </div>
      </SketchyCard>

      {isOpen && (
        <div style={menuStyles}>
          <SketchyCard elevation={2}>
            <div style={listStyles}>
              {options.map((option, index) => (
                <div
                  key={option.value}
                  onClick={() => handleSelect(option.value)}
                  onMouseEnter={() => setHoveredIndex(index)}
                  onMouseLeave={() => setHoveredIndex(null)}
                  style={
                    option.value === value
                      ? itemSelectedStyles
                      : hoveredIndex === index
                        ? itemHoverStyles
                        : itemStyles
                  }
                >
                  {option.label}
                </div>
              ))}
            </div>
          </SketchyCard>
        </div>
      )}
    </div>
  )
}
