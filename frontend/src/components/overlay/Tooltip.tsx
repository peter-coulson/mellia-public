import type { CSSProperties, ReactNode } from 'react'
import * as TooltipPrimitive from '@radix-ui/react-tooltip'

export interface TooltipProps {
  content: ReactNode
  children: ReactNode
  side?: 'top' | 'bottom' | 'left' | 'right'
}

const contentStyles: CSSProperties = {
  padding: '8px 12px',
  backgroundColor: 'var(--color-ink)',
  color: 'var(--color-surface)',
  borderRadius: 'var(--radius-sm)',
  boxShadow: 'var(--shadow-md)',
  fontFamily: 'var(--font-body)',
  fontSize: '0.8125rem',
  lineHeight: 1.4,
  maxWidth: '240px',
  zIndex: 400,
}

const arrowStyles: CSSProperties = {
  fill: 'var(--color-ink)',
}

export function TooltipProvider({ children }: { children: ReactNode }) {
  return <TooltipPrimitive.Provider delayDuration={300}>{children}</TooltipPrimitive.Provider>
}

export function Tooltip({ content, children, side = 'top' }: TooltipProps) {
  return (
    <TooltipPrimitive.Root>
      <TooltipPrimitive.Trigger asChild>{children}</TooltipPrimitive.Trigger>
      <TooltipPrimitive.Portal>
        <TooltipPrimitive.Content side={side} sideOffset={5} style={contentStyles}>
          {content}
          <TooltipPrimitive.Arrow style={arrowStyles} width={10} height={5} />
        </TooltipPrimitive.Content>
      </TooltipPrimitive.Portal>
    </TooltipPrimitive.Root>
  )
}
