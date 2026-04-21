import type { CSSProperties } from 'react'
import type { Region } from '@/api/config'

export interface RegionSelectorProps {
  value: string
  regions: Region[]
  onChange: (region: string) => void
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

const textContainerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '2px',
}

const nameStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  fontWeight: 500,
  color: 'var(--color-ink)',
  margin: 0,
}

const descriptionStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '13px',
  color: 'var(--color-ink-tertiary)',
  margin: 0,
}

export function RegionSelector({ value, regions, onChange }: RegionSelectorProps) {
  return (
    <ul style={listStyles} role="radiogroup" aria-label="Region selection">
      {regions.map((region) => (
        <li key={region.code} style={itemStyles}>
          <label style={labelStyles}>
            <input
              type="radio"
              name="region"
              value={region.code}
              checked={value === region.code}
              onChange={() => onChange(region.code)}
              style={radioStyles}
            />
            <div style={textContainerStyles}>
              <span style={nameStyles}>{region.name}</span>
              <span style={descriptionStyles}>{region.description}</span>
            </div>
          </label>
        </li>
      ))}
    </ul>
  )
}
