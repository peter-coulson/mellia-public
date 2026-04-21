import { useState, useRef, useEffect, type CSSProperties, type ReactElement } from 'react'
import 'wired-elements'

export interface AddLanguageDropdownProps {
  options: Array<{ value: string; label: string }>
  onAdd: (language: string) => void
  disabled?: boolean
  isLoading?: boolean
}

const containerStyles: CSSProperties = {
  display: 'flex',
  justifyContent: 'flex-end',
  width: '100%',
}

const dropdownContainerStyles: CSSProperties = {
  position: 'relative',
  display: 'inline-flex',
  transform: 'rotate(0.3deg)',
}

const cardInnerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0',
}

const selectAreaStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
  padding: '10px 12px',
  cursor: 'pointer',
  minWidth: '140px',
}

const selectedTextStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.1rem',
  fontWeight: 500,
  color: 'var(--color-ink-secondary)',
  flex: 1,
}

const placeholderTextStyles: CSSProperties = {
  ...selectedTextStyles,
  color: 'var(--color-ink-tertiary)',
}

const chevronStyles: CSSProperties = {
  color: 'var(--color-ink-tertiary)',
  transition: 'transform 0.2s ease',
}

const dividerStyles: CSSProperties = {
  width: '1px',
  height: '28px',
  backgroundColor: 'var(--color-border)',
}

const addButtonStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '10px 14px',
  cursor: 'pointer',
  color: 'var(--color-ink-tertiary)',
  transition: 'color 0.15s ease',
}

const addButtonDisabledStyles: CSSProperties = {
  ...addButtonStyles,
  opacity: 0.5,
  cursor: 'not-allowed',
}

const dropdownMenuStyles: CSSProperties = {
  position: 'absolute',
  top: 'calc(100% + 4px)',
  left: '0',
  right: '0',
  zIndex: 100,
}

const menuInnerStyles: CSSProperties = {
  padding: '4px',
}

const menuItemStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.05rem',
  fontWeight: 500,
  color: 'var(--color-ink-secondary)',
  padding: '10px 12px',
  cursor: 'pointer',
  borderRadius: '4px',
  transition: 'background-color 0.1s ease, color 0.1s ease',
}

function ChevronDownIcon({ isOpen }: { isOpen: boolean }): ReactElement {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      style={{
        ...chevronStyles,
        transform: isOpen ? 'rotate(180deg)' : 'rotate(0deg)',
      }}
    >
      <path
        d="M6 9L12 15L18 9"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function PlusIcon(): ReactElement {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 5V19M5 12H19"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function LoadingSpinner(): ReactElement {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      style={{ animation: 'spin 1s linear infinite' }}
    >
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray="32"
        strokeDashoffset="12"
      />
      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </svg>
  )
}

export function AddLanguageDropdown({
  options,
  onAdd,
  disabled = false,
  isLoading = false,
}: AddLanguageDropdownProps): ReactElement | null {
  const [isOpen, setIsOpen] = useState(false)
  const [selectedValue, setSelectedValue] = useState<string | null>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  // Reset selection if the selected option is no longer available
  useEffect(() => {
    if (selectedValue && !options.find(o => o.value === selectedValue)) {
      setSelectedValue(null)
    }
  }, [options, selectedValue])

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(e: MouseEvent): void {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  // Don't render if no options available
  if (options.length === 0) {
    return null
  }

  const selectedLabel = selectedValue
    ? options.find(o => o.value === selectedValue)?.label
    : null
  const hasSelection = selectedValue !== null
  const canAdd = hasSelection && !disabled && !isLoading

  const handleSelectClick = (): void => {
    if (!disabled && !isLoading) {
      setIsOpen(!isOpen)
    }
  }

  const handleOptionClick = (value: string): void => {
    setSelectedValue(value)
    setIsOpen(false)
  }

  const handleAddClick = (): void => {
    if (canAdd && selectedValue) {
      onAdd(selectedValue)
      setSelectedValue(null) // Reset after adding
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent): void => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      handleSelectClick()
    } else if (e.key === 'Escape') {
      setIsOpen(false)
    }
  }

  const handleAddKeyDown = (e: React.KeyboardEvent): void => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      handleAddClick()
    }
  }

  return (
    <div style={containerStyles}>
      <div style={dropdownContainerStyles} ref={containerRef}>
        <wired-card elevation="1">
          <div style={cardInnerStyles}>
            {/* Select area */}
            <div
              style={selectAreaStyles}
              onClick={handleSelectClick}
              onKeyDown={handleKeyDown}
              role="combobox"
              aria-expanded={isOpen}
              aria-haspopup="listbox"
              tabIndex={disabled ? -1 : 0}
              aria-label="Select language to add"
            >
              <span style={hasSelection ? selectedTextStyles : placeholderTextStyles}>
                {selectedLabel ?? 'add language'}
              </span>
              <ChevronDownIcon isOpen={isOpen} />
            </div>

            {/* Divider */}
            <div style={dividerStyles} aria-hidden="true" />

            {/* Add button */}
            <div
              style={canAdd ? addButtonStyles : addButtonDisabledStyles}
              onClick={handleAddClick}
              onKeyDown={handleAddKeyDown}
              role="button"
              tabIndex={canAdd ? 0 : -1}
              aria-label={selectedLabel ? `Add ${selectedLabel} deck` : 'Select a language first'}
              aria-disabled={!canAdd}
              onMouseEnter={(e) => {
                if (canAdd) {
                  e.currentTarget.style.color = 'var(--color-accent)'
                }
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = 'var(--color-ink-tertiary)'
              }}
            >
              {isLoading ? <LoadingSpinner /> : <PlusIcon />}
            </div>
          </div>
        </wired-card>

        {/* Dropdown menu */}
        {isOpen && (
          <div style={dropdownMenuStyles}>
            <wired-card elevation="2">
              <div style={menuInnerStyles} role="listbox">
                {options.map((option) => (
                  <div
                    key={option.value}
                    style={{
                      ...menuItemStyles,
                      backgroundColor: option.value === selectedValue
                        ? 'var(--color-surface-alt)'
                        : 'transparent',
                    }}
                    onClick={() => handleOptionClick(option.value)}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = 'var(--color-surface-alt)'
                      e.currentTarget.style.color = 'var(--color-ink)'
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor =
                        option.value === selectedValue ? 'var(--color-surface-alt)' : 'transparent'
                      e.currentTarget.style.color = 'var(--color-ink-secondary)'
                    }}
                    role="option"
                    aria-selected={option.value === selectedValue}
                  >
                    {option.label}
                  </div>
                ))}
              </div>
            </wired-card>
          </div>
        )}
      </div>
    </div>
  )
}
