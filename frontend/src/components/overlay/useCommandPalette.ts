import { useState } from 'react'
import { useHotkey } from '@/hooks/useHotkey'

export interface CommandPaletteState {
  isOpen: boolean
  open: () => void
  close: () => void
  toggle: () => void
}

export function useCommandPalette(): CommandPaletteState {
  const [isOpen, setIsOpen] = useState(false)

  // Register Cmd+K hotkey
  useHotkey({
    key: 'k',
    modifiers: ['meta'],
    callback: () => setIsOpen(true),
  })

  return {
    isOpen,
    open: () => setIsOpen(true),
    close: () => setIsOpen(false),
    toggle: () => setIsOpen((prev) => !prev),
  }
}
