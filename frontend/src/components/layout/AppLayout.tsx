import { useState, type CSSProperties, type ReactNode } from 'react'
import { NotebookSidebar, MenuButton } from './NotebookSidebar'
import { VerticalDivider } from './VerticalDivider'
import { useIsMobile } from '@/hooks/useMediaQuery'

export interface AppLayoutProps {
  children: ReactNode
  title?: string
  actions?: ReactNode // Right side of header (now shown inline with content)
}

const layoutStyles: CSSProperties = {
  display: 'flex',
  minHeight: '100vh',
}

const mainStyles: CSSProperties = {
  flex: 1,
  padding: '2rem',
  maxWidth: '100%',
  overflow: 'auto',
}

const mainMobileStyles: CSSProperties = {
  ...mainStyles,
  paddingTop: '4.5rem', // Space for menu button
}

const headerStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  marginBottom: '1.5rem',
  gap: '1rem',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.5rem',
  fontWeight: 600,
  color: 'var(--color-ink)',
  margin: 0,
}

const actionsStyles: CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
}

/**
 * Main application layout wrapper.
 * Provides consistent notebook structure with handwritten sidebar.
 * Matches the HomePage design aesthetic.
 */
export function AppLayout({ children, title, actions }: AppLayoutProps): ReactNode {
  const isMobile = useIsMobile()
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)

  return (
    <div style={layoutStyles}>
      {/* Mobile: hamburger menu + slide-out sidebar */}
      {isMobile && (
        <>
          <MenuButton onClick={() => setIsSidebarOpen(true)} />
          <NotebookSidebar
            isMobile
            isOpen={isSidebarOpen}
            onClose={() => setIsSidebarOpen(false)}
          />
        </>
      )}

      {/* Desktop: permanent sidebar with divider */}
      {!isMobile && (
        <>
          <NotebookSidebar />
          <VerticalDivider />
        </>
      )}

      <main style={isMobile ? mainMobileStyles : mainStyles}>
        {(title || actions) && (
          <div style={headerStyles}>
            {title && <h1 style={titleStyles}>{title}</h1>}
            {actions && <div style={actionsStyles}>{actions}</div>}
          </div>
        )}
        {children}
      </main>
    </div>
  )
}
