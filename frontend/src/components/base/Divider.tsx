import type { CSSProperties } from 'react'

export interface DividerProps {
  inset?: boolean
  className?: string
}

export function Divider({ inset = false, className }: DividerProps) {
  const styles: CSSProperties = {
    height: '1px',
    border: 'none',
    backgroundColor: 'rgba(44, 36, 22, 0.08)',
    marginLeft: inset ? '16px' : 0,
    marginRight: 0,
    marginTop: 0,
    marginBottom: 0,
  }

  return <hr className={className} style={styles} role="separator" aria-orientation="horizontal" />
}
