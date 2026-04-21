import type { CSSProperties } from 'react'

export interface GenderSelectorProps {
  value: 'male' | 'female'
  onChange: (gender: 'male' | 'female') => void
}

const listStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '8px',
  margin: 0,
  padding: 0,
  listStyle: 'none',
}

const itemStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
}

const labelStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  flex: 1,
  cursor: 'pointer',
  padding: '8px 0',
}

const radioStyles: CSSProperties = {
  width: '18px',
  height: '18px',
  accentColor: 'var(--color-accent)',
  cursor: 'pointer',
  margin: 0,
}

const nameStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 500,
  color: 'var(--color-ink)',
  margin: 0,
}

const GENDERS = [
  { value: 'male' as const, label: 'Male' },
  { value: 'female' as const, label: 'Female' },
]

export function GenderSelector({ value, onChange }: GenderSelectorProps) {
  return (
    <ul style={listStyles} role="radiogroup" aria-label="Voice gender selection">
      {GENDERS.map((gender) => (
        <li key={gender.value} style={itemStyles}>
          <label style={labelStyles}>
            <input
              type="radio"
              name="gender"
              value={gender.value}
              checked={value === gender.value}
              onChange={() => onChange(gender.value)}
              style={radioStyles}
            />
            <span style={nameStyles}>{gender.label}</span>
          </label>
        </li>
      ))}
    </ul>
  )
}
