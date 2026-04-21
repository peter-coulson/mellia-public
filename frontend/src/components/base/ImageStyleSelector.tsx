import type { CSSProperties } from 'react'
import type { ImageStyle } from '@/api/config'

export interface ImageStyleSelectorProps {
  value: string
  styles: ImageStyle[]
  onChange: (style: string) => void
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

export function ImageStyleSelector({ value, styles, onChange }: ImageStyleSelectorProps) {
  return (
    <ul style={listStyles} role="radiogroup" aria-label="Image style selection">
      {styles.map((style) => (
        <li key={style.code} style={itemStyles}>
          <label style={labelStyles}>
            <input
              type="radio"
              name="imageStyle"
              value={style.code}
              checked={value === style.code}
              onChange={() => onChange(style.code)}
              style={radioStyles}
            />
            <div style={textContainerStyles}>
              <span style={nameStyles}>{style.name}</span>
              <span style={descriptionStyles}>{style.description}</span>
            </div>
          </label>
        </li>
      ))}
    </ul>
  )
}
