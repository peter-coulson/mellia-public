# Frontend Design System

React + TypeScript web app with a hand-drawn notebook aesthetic.

## Design Philosophy

"A well-loved notebook, not a digital recreation of paper."

The UI feels warm and handcrafted—sketchy borders, paper textures, and handwritten touches. Nothing looks machine-perfect. The design invites interaction rather than demanding reverence.

## Visual Foundation

### Sketchy Aesthetic

Hand-drawn appearance using:
- **Wired Elements** (`wired-card`, `wired-checkbox`) for sketchy borders
- **SVG strokes** with `strokeDasharray="2 3"` for organic lines
- **Paper texture** overlay via SVG `feTurbulence` filter
- **Slight rotations** on cards for scattered, natural feel

### Typography (3-Font System)

| Font | Purpose | CSS Variable |
|------|---------|--------------|
| **Fraunces** (serif) | Vocabulary words, titles | `--font-word` |
| **Nunito** (sans) | Definitions, UI text, labels | `--font-content` |
| **Caveat** (handwritten) | Buttons, tabs, hints | `--font-handwritten` |

Typography classes in `styles/typography.css` (e.g., `.type-word`, `.type-button`).

### Color Palette

Warm cream backgrounds, brown-based ink, terracotta accents. Teacher's red pen aesthetic for ratings.

#### Ink Colors (4-Weight Hierarchy)

| Token | Hex | Contrast | Purpose |
|-------|-----|----------|---------|
| `--color-ink` | `#1a1510` | 13.8:1 | Vocabulary words, headings, key values |
| `--color-ink-secondary` | `#4a4035` | 5.8:1 | Definitions, body text, buttons |
| `--color-ink-tertiary` | `#5f5548` | 4.5:1 | IPA, labels, metadata |
| `--color-ink-subtle` | `#9a8f83` | 2.2:1 | Hints, dividers, disabled (decorative only) |

All contrasts measured against lightest background (`#faf8f3`). Tertiary meets AAA compliance for all text sizes.

**Source:** `styles/tokens.css` defines all color tokens (`--color-background`, `--color-ink`, `--color-accent`, etc.)

### Shadows & Depth

Paper-on-paper shadows for layered notebook feel. Three elevation levels for wired-cards.

**Source:** `styles/tokens.css` (`--shadow-paper`, `--shadow-sm/md/lg`)

## Motion

- **Interactions:** <200ms (feels instant)
- **Transitions:** 250-300ms with ease-out
- **Library:** Framer Motion for springs, hover/tap states, scroll animations
- **Accessibility:** Respect `prefers-reduced-motion`

Key patterns:
- `whileHover={{ scale: 1.05 }}` / `whileTap={{ scale: 0.95 }}` on buttons
- Spring physics for dock-style magnification (landing carousel)
- Subtle scale/opacity transitions on card reveals

## Icons

**Phosphor Icons** (`@phosphor-icons/react`) - clean, consistent icon set.

Common icons: `Play`, `Pause`, `X`, `ArrowRight`, `Check`, `SpeakerHigh`, `ArrowClockwise`

## Component Architecture

```
components/
├── sketchy/     # Hand-drawn primitives (SketchyCard, SketchyButton, SketchyInput)
├── base/        # Standard controls (Button, Input, Badge, IconButton)
├── cards/       # Deck/flashcard display (DeckCard, SketchyFlashcard)
├── feedback/    # Audio, toasts, loading states
├── layout/      # Page structure, bottom sheets
└── landing/     # Marketing/showcase components
```

### Key Components

| Component | Purpose |
|-----------|---------|
| `SketchyCard` | Wired-card wrapper with elevation (1-3) |
| `SketchyButton` | Handwritten-style action button |
| `SketchyFlashcard` | Two-sided review card (front: clue, back: answer) |
| `DeckCard` | Study deck with due count and rotation |
| `SketchyAudioButton` | Circular play button with loading/error states |

## Layout Patterns

- **AppLayout:** Collapsible sidebar + main content
- **ImmersiveLayout:** Full-screen focus mode (review, add words)
- **Master-Detail:** Two-column browse (queue, cards)

Mobile: overlay sidebar, bottom sheets. Desktop: persistent sidebar, modals.

## Responsive

| Breakpoint | Target |
|------------|--------|
| < 768px | Mobile |
| 768-1024px | Tablet |
| > 1024px | Desktop |

Touch targets: minimum 44px on mobile.

## Styling Approach

- **CSS custom properties** for all tokens (no Tailwind)
- **Inline style objects** referencing tokens: `color: 'var(--color-ink)'`
- **Global styles** in `styles/global.css` (reset, form elements, wired-elements)

## Source Files

| File | Contains |
|------|----------|
| `styles/tokens.css` | Colors, fonts, shadows, radii, focus rings |
| `styles/typography.css` | Typography utility classes |
| `styles/global.css` | Reset, paper texture, component base styles |
| `index.html` | Google Fonts imports |
