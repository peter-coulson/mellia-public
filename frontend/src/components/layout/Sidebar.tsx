import { type CSSProperties, type ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { useNavigationStore } from '@/stores/navigationStore'
import { useIsDesktop } from '@/hooks/useMediaQuery'

// Sidebar dimensions
const SIDEBAR_WIDTH = 220
const SIDEBAR_MOBILE_WIDTH = 280

interface NavItemData {
  icon: string
  label: string
  path: string
}

const navItems: NavItemData[] = [
  { icon: '\u{1F3E0}', label: 'Decks', path: '/' },
  { icon: '\u{1F4DA}', label: 'Browse Cards', path: '/cards' },
  { icon: '\u{1F4CB}', label: 'Queue', path: '/queue' },
]

const settingsItem: NavItemData = {
  icon: '\u{2699}\u{FE0F}',
  label: 'Settings',
  path: '/settings',
}

function NavItem({ item }: { item: NavItemData }): ReactNode {
  const baseStyles: CSSProperties = {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '10px 16px',
    borderRadius: 'var(--radius-md)',
    textDecoration: 'none',
    color: 'var(--color-ink)',
    fontFamily: 'var(--font-body)',
    fontSize: '15px',
    fontWeight: 500,
    transition: 'background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease',
    whiteSpace: 'nowrap',
    overflow: 'hidden',
    outline: 'none',
  }

  const activeStyles: CSSProperties = {
    backgroundColor: 'var(--color-accent-light)',
    color: 'var(--color-accent)',
  }

  const iconStyles: CSSProperties = {
    fontSize: '18px',
    width: '24px',
    textAlign: 'center',
    flexShrink: 0,
  }

  const handleFocus = (e: React.FocusEvent<HTMLAnchorElement>) => {
    // Only show focus ring for keyboard navigation
    if (e.target.matches(':focus-visible')) {
      e.currentTarget.style.boxShadow = 'var(--focus-ring-inset)'
    }
  }

  const handleBlur = (e: React.FocusEvent<HTMLAnchorElement>) => {
    e.currentTarget.style.boxShadow = ''
  }

  return (
    <NavLink
      to={item.path}
      style={({ isActive }) => ({
        ...baseStyles,
        ...(isActive ? activeStyles : {}),
      })}
      end={item.path === '/'}
      onFocus={handleFocus}
      onBlur={handleBlur}
    >
      <span style={iconStyles}>{item.icon}</span>
      <span>{item.label}</span>
    </NavLink>
  )
}

function Divider(): ReactNode {
  return (
    <div
      style={{
        height: '1px',
        backgroundColor: 'rgba(44, 36, 22, 0.08)',
        margin: '8px 16px',
      }}
    />
  )
}

function SidebarContent(): ReactNode {
  const brandStyles: CSSProperties = {
    fontFamily: 'var(--font-brand)',
    fontSize: '20px',
    fontWeight: 600,
    color: 'var(--color-ink)',
    padding: '20px 16px 16px',
    whiteSpace: 'nowrap',
    overflow: 'hidden',
  }

  return (
    <>
      <div style={brandStyles}>Mellia</div>

      <nav style={{ display: 'flex', flexDirection: 'column', gap: '4px', padding: '0 8px' }}>
        {navItems.map((item) => (
          <NavItem key={item.path} item={item} />
        ))}
      </nav>

      <Divider />

      <nav style={{ padding: '0 8px' }}>
        <NavItem item={settingsItem} />
      </nav>

      <div style={{ flexGrow: 1 }} />
    </>
  )
}

function MobileSidebar(): ReactNode {
  const { sidebarOpen, setSidebarOpen } = useNavigationStore()

  const overlayVariants = {
    hidden: { opacity: 0 },
    visible: { opacity: 1 },
  }

  const sidebarVariants = {
    hidden: { x: -SIDEBAR_MOBILE_WIDTH },
    visible: { x: 0 },
  }

  const overlayStyles: CSSProperties = {
    position: 'fixed',
    inset: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.4)',
    zIndex: 999,
  }

  const sidebarStyles: CSSProperties = {
    position: 'fixed',
    top: 0,
    left: 0,
    bottom: 0,
    width: SIDEBAR_MOBILE_WIDTH,
    backgroundColor: 'var(--color-background)',
    boxShadow: 'var(--shadow-elevated)',
    zIndex: 1000,
    display: 'flex',
    flexDirection: 'column',
  }

  return (
    <AnimatePresence>
      {sidebarOpen && (
        <>
          <motion.div
            style={overlayStyles}
            variants={overlayVariants}
            initial="hidden"
            animate="visible"
            exit="hidden"
            transition={{ duration: 0.25 }}
            onClick={() => setSidebarOpen(false)}
            data-testid="sidebar-overlay"
            aria-hidden="true"
          />
          <motion.aside
            style={sidebarStyles}
            variants={sidebarVariants}
            initial="hidden"
            animate="visible"
            exit="hidden"
            transition={{ type: 'tween', duration: 0.25 }}
            role="navigation"
            aria-label="Main navigation"
            data-testid="mobile-sidebar"
          >
            <SidebarContent />
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}

function DesktopSidebar(): ReactNode {
  const sidebarStyles: CSSProperties = {
    position: 'fixed',
    top: 0,
    left: 0,
    bottom: 0,
    width: SIDEBAR_WIDTH,
    backgroundColor: 'var(--color-background)',
    display: 'flex',
    flexDirection: 'column',
    zIndex: 100,
    overflow: 'hidden',
  }

  return (
    <aside
      style={sidebarStyles}
      role="navigation"
      aria-label="Main navigation"
      data-testid="desktop-sidebar"
    >
      <SidebarContent />
    </aside>
  )
}

export function Sidebar(): ReactNode {
  const isDesktop = useIsDesktop()

  if (isDesktop) {
    return <DesktopSidebar />
  }

  return <MobileSidebar />
}

// Export constant for use in AppLayout
export { SIDEBAR_WIDTH }
