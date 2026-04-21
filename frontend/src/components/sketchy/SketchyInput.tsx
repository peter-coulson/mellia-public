/**
 * SketchyInput - Notebook-style text input with wired-card border
 */

import { type CSSProperties, type ReactNode, type ChangeEvent } from 'react'
import { SketchyCard } from './SketchyCard'

export interface SketchyInputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  onFocus?: () => void
  onBlur?: () => void
  autoComplete?: string
}

const innerStyles: CSSProperties = {
  padding: '12px 16px',
}

const inputStyles: CSSProperties = {
  width: '100%',
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.2rem',
  color: 'var(--color-ink)',
  background: 'transparent',
  border: 'none',
  outline: 'none',
}

export function SketchyInput({
  value,
  onChange,
  placeholder,
  onFocus,
  onBlur,
  autoComplete = 'off',
}: SketchyInputProps): ReactNode {
  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    onChange(e.target.value)
  }

  return (
    <SketchyCard elevation={1} style={{ width: '100%' }}>
      <div style={innerStyles}>
        <input
          type="text"
          value={value}
          onChange={handleChange}
          placeholder={placeholder}
          onFocus={onFocus}
          onBlur={onBlur}
          autoComplete={autoComplete}
          style={inputStyles}
        />
      </div>
    </SketchyCard>
  )
}
