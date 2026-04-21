/**
 * SketchyCheckbox - Hand-drawn checkbox using wired-checkbox
 *
 * Provides the sketchy aesthetic for selection controls.
 * Can be used as a radio-style selector when only one can be selected at a time.
 */

import 'wired-elements'
import { type CSSProperties, type ReactNode, useEffect, useRef } from 'react'

export interface SketchyCheckboxProps {
  checked: boolean
  onChange: (checked: boolean) => void
  label: string
  description?: string
  disabled?: boolean
  name?: string
}

const containerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'flex-start',
  gap: '12px',
  padding: '10px 0',
  cursor: 'pointer',
}

const disabledContainerStyles: CSSProperties = {
  ...containerStyles,
  opacity: 0.5,
  cursor: 'not-allowed',
}

const checkboxWrapperStyles: CSSProperties = {
  flexShrink: 0,
  marginTop: '2px',
}

const textContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '2px',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.15rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const descriptionStyles: CSSProperties = {
  fontFamily: 'var(--font-content)',
  fontSize: '0.9rem',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
  lineHeight: 1.4,
}

export function SketchyCheckbox({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  name,
}: SketchyCheckboxProps): ReactNode {
  const checkboxRef = useRef<HTMLElement>(null)

  // Sync checked state with wired-checkbox
  useEffect(() => {
    if (checkboxRef.current) {
      const el = checkboxRef.current as HTMLElement & { checked: boolean }
      el.checked = checked
    }
  }, [checked])

  const handleClick = () => {
    if (!disabled) {
      onChange(!checked)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
      e.preventDefault()
      onChange(!checked)
    }
  }

  return (
    <div
      style={disabled ? disabledContainerStyles : containerStyles}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      role="checkbox"
      aria-checked={checked}
      aria-disabled={disabled}
      tabIndex={disabled ? -1 : 0}
    >
      <div style={checkboxWrapperStyles}>
        <wired-checkbox
          ref={checkboxRef}
          checked={checked || undefined}
          disabled={disabled || undefined}
          name={name}
        />
      </div>
      <div style={textContainerStyles}>
        <span style={labelStyles}>{label}</span>
        {description && <span style={descriptionStyles}>{description}</span>}
      </div>
    </div>
  )
}
