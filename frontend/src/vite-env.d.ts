/// <reference types="vite/client" />

// Type declarations for wired-elements web components
import 'react'

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'wired-card': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          elevation?: string | number
        },
        HTMLElement
      >
      'wired-button': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          elevation?: string | number
          disabled?: boolean
        },
        HTMLElement
      >
      'wired-input': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          placeholder?: string
          disabled?: boolean
          type?: string
          value?: string
        },
        HTMLElement
      >
      'wired-divider': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          elevation?: string | number
        },
        HTMLElement
      >
      'wired-checkbox': React.DetailedHTMLProps<
        React.HTMLAttributes<HTMLElement> & {
          checked?: boolean
          disabled?: boolean
          name?: string
        },
        HTMLElement
      >
    }
  }
}
