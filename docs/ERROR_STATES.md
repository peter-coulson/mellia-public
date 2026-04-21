# Error & Empty States - Design System

Updated: 2026-01-30

## Overview

Error and empty states now use the **wired elements** design language with hand-drawn borders, matching the overall notebook aesthetic of the application.

## Components

### ErrorState

**Location:** `frontend/src/components/feedback/ErrorState.tsx`

**Usage:**
```tsx
import { ErrorState } from '@/components/feedback/ErrorState'

// Basic error
<ErrorState message="Failed to load data. Please try again." />

// With retry
<ErrorState
  message="Failed to load decks. Please try again."
  onRetry={() => refetch()}
/>

// Custom icon
<ErrorState
  message="Network error occurred."
  onRetry={handleRetry}
  icon={<CustomIcon />}
/>
```

**Design:**
- Wrapped in `wired-card` with elevation 2
- Default hand-drawn error icon (circle with exclamation mark)
- Message in Nunito (content font)
- Retry button uses Caveat (handwritten font) with lowercase text
- Button wrapped in `wired-card` with elevation 1
- Error color: `var(--color-error)` (#c25d4b)

### EmptyState

**Location:** `frontend/src/components/feedback/EmptyState.tsx`

**Usage:**
```tsx
import { EmptyState } from '@/components/feedback/EmptyState'

// Basic empty state
<EmptyState
  icon={<LanguagesIcon />}
  title="No languages yet"
  description="Start learning by adding your first language"
/>

// With action button
<EmptyState
  icon={<CardsIcon />}
  title="No cards here"
  description="Add your first card to get started"
  action={{
    label: "add card",
    onClick: handleAddCard
  }}
/>
```

**Design:**
- Wrapped in `wired-card` with elevation 2
- Title in Fraunces (word font) - 1.35rem, weight 600
- Description in Nunito (content font)
- Action button uses Caveat (handwritten font) with lowercase text
- Button wrapped in `wired-card` with elevation 1
- Icon color: `var(--color-ink-light)`

## Design Principles

### Typography Hierarchy

1. **Fraunces (serif)** - Titles and headings
   - EmptyState title: 1.35rem, weight 600

2. **Nunito (sans-serif)** - Body text and descriptions
   - Messages and descriptions: 1rem (error) / 0.95rem (empty)

3. **Caveat (handwriting)** - Action buttons
   - Button text: 1.25rem, weight 600
   - Always lowercase with `text-transform: lowercase`

### Color Usage

- **Error states**: `var(--color-error)` (#c25d4b)
- **Empty state icons**: `var(--color-ink-light)` (#9a8f83)
- **Button text (error)**: `var(--color-error)`
- **Button text (empty)**: `var(--color-ink-medium)` (#5a4f43)

### Structure

Both components follow the same pattern:
```
<outer container> (center alignment, padding)
  <wired-card elevation={2}>
    <inner container> (flex column, center aligned, gap)
      <icon>
      <title> (EmptyState only)
      <message/description>
      <button wrapper> (if action provided)
        <wired-card elevation={1}>
          <button text>
```

## Inline Error Patterns

Some components have specialized inline error states that don't use the full ErrorState component:

### CardImage
- Shows small error icon with optional retry button
- Used within flashcards and card thumbnails
- Location: `frontend/src/components/feedback/CardImage.tsx`

### AudioPlayer
- Error state shows muted icon with regenerate option
- Maintains circular button shape
- Location: `frontend/src/components/feedback/AudioPlayer.tsx`

## Usage Guidelines

### When to use ErrorState
- Full-page errors (failed to load main content)
- Failed API requests for primary data
- Network errors preventing page functionality

### When to use EmptyState
- No data available (new users, empty collections)
- Successful query with zero results
- Optional: Include action button to help users get started

### When NOT to use these components
- Form validation errors (use inline field errors)
- Inline component failures (use component-specific error states)
- Toast notifications (use Toast component)
- Temporary loading states (use Spinner/Skeleton)

## Current Usage

### Pages using ErrorState:
- HomePage (failed to load decks)
- ReviewPage (failed to load review session)
- CardsPage (failed to load cards)
- CreatePage (failed to load next word)

### Pages using EmptyState:
- HomePage (no decks created yet)
- CardsPage (no cards match filters)
- CreatePage (no words in queue, no decks available)

## Migration Notes

**Updated:** 2026-01-30
- Converted both ErrorState and EmptyState to use wired-card elements
- Added hand-drawn error icon
- Standardized typography using design system fonts
- All button text now uses lowercase Caveat
- Maintained accessibility with proper ARIA roles
- Keyboard navigation support for all interactive elements
