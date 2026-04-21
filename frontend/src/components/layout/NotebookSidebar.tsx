/**
 * NotebookSidebar - Handwritten navigation sidebar
 *
 * Displays navigation links in a casual, handwritten style
 * matching the notebook aesthetic.
 *
 * On mobile: slides in from left with overlay
 * On desktop: always visible
 */

import type { CSSProperties, ReactNode } from 'react'
import { NavLink } from 'react-router-dom'

const sidebarStyles: CSSProperties = {
  width: '200px',
  padding: '2rem 1.5rem',
  display: 'flex',
  flexDirection: 'column',
  gap: '1rem',
  background: 'var(--color-surface)',
  zIndex: 100,
}

const sidebarMobileStyles: CSSProperties = {
  ...sidebarStyles,
  position: 'fixed',
  top: 0,
  left: 0,
  bottom: 0,
  transform: 'translateX(-100%)',
  transition: 'transform 0.25s ease',
  boxShadow: '4px 0 20px rgba(0, 0, 0, 0.1)',
}

const sidebarMobileOpenStyles: CSSProperties = {
  ...sidebarMobileStyles,
  transform: 'translateX(0)',
}

const overlayStyles: CSSProperties = {
  position: 'fixed',
  inset: 0,
  background: 'rgba(0, 0, 0, 0.3)',
  zIndex: 99,
  opacity: 0,
  visibility: 'hidden',
  transition: 'opacity 0.25s ease, visibility 0.25s ease',
}

const overlayOpenStyles: CSSProperties = {
  ...overlayStyles,
  opacity: 1,
  visibility: 'visible',
}

const titleStyles: CSSProperties = {
  fontFamily: 'var(--font-word)',
  fontSize: '1.6rem',
  fontWeight: 700,
  color: 'var(--color-ink)',
  marginBottom: '1rem',
}

const navListStyles: CSSProperties = {
  listStyle: 'none',
  display: 'flex',
  flexDirection: 'column',
  gap: '0.5rem',
}

const navItemBaseStyles: CSSProperties = {
  fontFamily: 'var(--font-handwritten)',
  fontSize: '1.3rem',
  fontWeight: 500,
  color: 'var(--color-ink-tertiary)',
  textDecoration: 'none',
  padding: '0.25rem 0',
  cursor: 'pointer',
  transition: 'color 0.15s ease',
}

const navItemActiveStyles: CSSProperties = {
  ...navItemBaseStyles,
  color: 'var(--color-ink)',
  fontWeight: 700,
}

interface NavItemProps {
  to: string
  children: ReactNode
  onClick?: () => void
}

function NavItem({ to, children, onClick }: NavItemProps) {
  return (
    <li>
      <NavLink
        to={to}
        style={({ isActive }) => (isActive ? navItemActiveStyles : navItemBaseStyles)}
        onClick={onClick}
      >
        {children}
      </NavLink>
    </li>
  )
}

interface NotebookSidebarProps {
  title?: string
  isOpen?: boolean
  onClose?: () => void
  isMobile?: boolean
}

export function NotebookSidebar({
  title = 'Mellia',
  isOpen = false,
  onClose,
  isMobile = false,
}: NotebookSidebarProps) {
  const handleNavClick = () => {
    if (isMobile && onClose) {
      onClose()
    }
  }

  if (isMobile) {
    return (
      <>
        {/* Overlay */}
        <div
          style={isOpen ? overlayOpenStyles : overlayStyles}
          onClick={onClose}
          aria-hidden="true"
        />

        {/* Sidebar */}
        <aside style={isOpen ? sidebarMobileOpenStyles : sidebarMobileStyles}>
          <h1 style={titleStyles}>{title}</h1>
          <nav>
            <ul style={navListStyles}>
              <NavItem to="/" onClick={handleNavClick}>
                decks
              </NavItem>
              <NavItem to="/create" onClick={handleNavClick}>
                create
              </NavItem>
              <NavItem to="/cards" onClick={handleNavClick}>
                cards
              </NavItem>
              <NavItem to="/queue" onClick={handleNavClick}>
                queue
              </NavItem>
              <NavItem to="/settings" onClick={handleNavClick}>
                settings
              </NavItem>
            </ul>
          </nav>
        </aside>
      </>
    )
  }

  return (
    <aside style={sidebarStyles}>
      <h1 style={titleStyles}>{title}</h1>
      <nav>
        <ul style={navListStyles}>
          <NavItem to="/">decks</NavItem>
          <NavItem to="/create">create</NavItem>
          <NavItem to="/cards">cards</NavItem>
          <NavItem to="/queue">queue</NavItem>
          <NavItem to="/settings">settings</NavItem>
        </ul>
      </nav>
    </aside>
  )
}

/**
 * MenuButton - Hamburger menu button for mobile
 */

const menuButtonStyles: CSSProperties = {
  position: 'fixed',
  top: '1rem',
  left: '1rem',
  width: '44px',
  height: '44px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  background: 'var(--color-surface)',
  border: 'none',
  borderRadius: 'var(--radius-md)',
  boxShadow: 'var(--shadow-md)',
  cursor: 'pointer',
  zIndex: 50,
}

interface MenuButtonProps {
  onClick: () => void
}

export function MenuButton({ onClick }: MenuButtonProps) {
  return (
    <button type="button" style={menuButtonStyles} onClick={onClick} aria-label="Open menu">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
        <path
          d="M3 6h18M3 12h18M3 18h18"
          stroke="var(--color-ink)"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    </button>
  )
}
