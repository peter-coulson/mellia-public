import type { CSSProperties, ReactNode } from 'react'
import { Divider } from './Divider'

export interface SettingsSectionProps {
  title: string
  children: ReactNode
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '16px',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '12px',
  fontWeight: 600,
  color: 'var(--color-ink-tertiary)',
  textTransform: 'uppercase',
  letterSpacing: '0.5px',
  margin: 0,
}

const contentStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '12px',
}

export function SettingsSection({ title, children }: SettingsSectionProps) {
  return (
    <section style={containerStyles}>
      <h2 style={titleStyles}>{title}</h2>
      <div style={contentStyles}>{children}</div>
      <Divider />
    </section>
  )
}
