import * as RadixSelect from '@radix-ui/react-select'
import type { CSSProperties } from 'react'

interface SelectProps<T extends string> {
  label?: string
  value: T
  options: Array<{ value: T; label: string }>
  onChange: (value: T) => void
  disabled?: boolean
}

const containerStyles: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: '6px',
  width: '100%',
}

const labelStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '14px',
  fontWeight: 600,
  color: 'var(--color-ink)',
}

const triggerStyles: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  color: 'var(--color-ink)',
  backgroundColor: 'var(--color-surface)',
  border: 'var(--border-light)',
  borderRadius: 'var(--radius-md)',
  padding: '10px 12px',
  width: '100%',
  cursor: 'pointer',
  outline: 'none',
  transition: 'border-color 0.15s ease, box-shadow 0.15s ease',
}

const triggerDisabledStyles: CSSProperties = {
  ...triggerStyles,
  backgroundColor: 'var(--color-paper)',
  opacity: 0.6,
  cursor: 'not-allowed',
}

const contentStyles: CSSProperties = {
  overflow: 'hidden',
  backgroundColor: 'var(--color-surface)',
  borderRadius: 'var(--radius-md)',
  boxShadow: 'var(--shadow-lg)',
  border: 'var(--border-subtle)',
  zIndex: 1000,
}

const viewportStyles: CSSProperties = {
  padding: '4px',
}

const itemStyles: CSSProperties = {
  fontFamily: 'var(--font-body)',
  fontSize: '15px',
  color: 'var(--color-ink)',
  borderRadius: 'var(--radius-sm)',
  display: 'flex',
  alignItems: 'center',
  padding: '10px 12px',
  position: 'relative',
  userSelect: 'none',
  cursor: 'pointer',
  outline: 'none',
}

function ChevronDownIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M6 9L12 15L18 9"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function ChevronUpIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M18 15L12 9L6 15"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function CheckIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M20 6L9 17L4 12"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function Select<T extends string>({
  label,
  value,
  options,
  onChange,
  disabled = false,
}: SelectProps<T>) {
  return (
    <div style={containerStyles}>
      {label && <span style={labelStyles}>{label}</span>}
      <RadixSelect.Root value={value} onValueChange={onChange} disabled={disabled}>
        <RadixSelect.Trigger
          style={disabled ? triggerDisabledStyles : triggerStyles}
          onFocus={(e) => {
            if (!disabled) {
              e.currentTarget.style.borderColor = 'var(--color-accent)'
              e.currentTarget.style.boxShadow = '0 0 0 3px var(--color-accent-light)'
            }
          }}
          onBlur={(e) => {
            e.currentTarget.style.borderColor = ''
            e.currentTarget.style.boxShadow = ''
          }}
        >
          <RadixSelect.Value />
          <RadixSelect.Icon style={{ marginLeft: '8px', color: 'var(--color-ink-tertiary)' }}>
            <ChevronDownIcon />
          </RadixSelect.Icon>
        </RadixSelect.Trigger>

        <RadixSelect.Portal>
          <RadixSelect.Content style={contentStyles} position="popper" sideOffset={4}>
            <RadixSelect.ScrollUpButton
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                height: '25px',
                cursor: 'default',
                color: 'var(--color-ink-tertiary)',
              }}
            >
              <ChevronUpIcon />
            </RadixSelect.ScrollUpButton>

            <RadixSelect.Viewport style={viewportStyles}>
              {options.map((option) => (
                <RadixSelect.Item
                  key={option.value}
                  value={option.value}
                  style={itemStyles}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundColor = 'var(--color-accent-light)'
                    e.currentTarget.style.color = 'var(--color-accent)'
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundColor = 'transparent'
                    e.currentTarget.style.color = 'var(--color-ink)'
                  }}
                  onFocus={(e) => {
                    e.currentTarget.style.backgroundColor = 'var(--color-accent-light)'
                    e.currentTarget.style.color = 'var(--color-accent)'
                  }}
                  onBlur={(e) => {
                    e.currentTarget.style.backgroundColor = 'transparent'
                    e.currentTarget.style.color = 'var(--color-ink)'
                  }}
                >
                  <RadixSelect.ItemText>{option.label}</RadixSelect.ItemText>
                  <RadixSelect.ItemIndicator
                    style={{
                      position: 'absolute',
                      right: '12px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      color: 'var(--color-accent)',
                    }}
                  >
                    <CheckIcon />
                  </RadixSelect.ItemIndicator>
                </RadixSelect.Item>
              ))}
            </RadixSelect.Viewport>

            <RadixSelect.ScrollDownButton
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                height: '25px',
                cursor: 'default',
                color: 'var(--color-ink-tertiary)',
              }}
            >
              <ChevronDownIcon />
            </RadixSelect.ScrollDownButton>
          </RadixSelect.Content>
        </RadixSelect.Portal>
      </RadixSelect.Root>
    </div>
  )
}
