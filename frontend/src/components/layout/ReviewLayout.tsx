/**
 * ReviewLayout - Immersive full-screen layout for SRS review
 *
 * Features:
 * - Paper texture background
 * - Dog-ear close button in top-left corner
 * - No header bar or navigation
 * - Centered content area
 */

import { type CSSProperties, type ReactNode } from 'react'
import { motion } from 'framer-motion'
import { PaperBackground } from '@/components/background/PaperBackground'
import { SketchyCloseButton } from '@/components/sketchy/SketchyCloseButton'

export interface ReviewLayoutProps {
  children: ReactNode
  onClose: () => void
}

const containerStyles: CSSProperties = {
  position: 'fixed',
  inset: 0,
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: 'var(--color-background)',
  zIndex: 100,
}

const contentStyles: CSSProperties = {
  flex: 1,
  display: 'flex',
  flexDirection: 'column',
  overflow: 'auto',
}

export function ReviewLayout({ children, onClose }: ReviewLayoutProps): ReactNode {
  return (
    <motion.div
      style={containerStyles}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.2 }}
    >
      <PaperBackground />
      <SketchyCloseButton onClick={onClose} />
      <main style={contentStyles}>{children}</main>
    </motion.div>
  )
}
