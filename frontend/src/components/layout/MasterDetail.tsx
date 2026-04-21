import type { CSSProperties, ReactNode } from 'react'

export interface MasterDetailProps {
  masterWidth?: string
  master: ReactNode
  detail: ReactNode
  showDetail?: boolean
}

const containerStyles: CSSProperties = {
  display: 'flex',
  height: '100%',
  width: '100%',
  overflow: 'hidden',
}

const borderStyles: CSSProperties = {
  borderRight: 'var(--border-subtle)',
}

const masterStyles: CSSProperties = {
  flexShrink: 0,
  overflow: 'auto',
  backgroundColor: 'var(--color-surface)',
  ...borderStyles,
}

const detailStyles: CSSProperties = {
  flex: 1,
  overflow: 'auto',
  backgroundColor: 'var(--color-background)',
}

export function MasterDetail({
  masterWidth = '320px',
  master,
  detail,
  showDetail = true,
}: MasterDetailProps) {
  return (
    <div style={containerStyles}>
      <aside
        style={{
          ...masterStyles,
          width: masterWidth,
        }}
        aria-label="List"
      >
        {master}
      </aside>
      {showDetail && (
        <main style={detailStyles} aria-label="Details">
          {detail}
        </main>
      )}
    </div>
  )
}
