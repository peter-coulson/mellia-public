# Expansion Plans

Future capabilities beyond MVP: native mobile apps, offline mode, and macOS app.

**Status:** Not in MVP. This document captures planned expansion features.

---

## Overview

| Expansion | Description | Technology |
|-----------|-------------|------------|
| **Apple Sign-In** | Sign in with Apple OAuth | Supabase Auth |
| **Native Mobile** | iOS and Android apps | Capacitor |
| **Offline Mode** | Full offline functionality | SQLite + sync engine |
| **macOS App** | Desktop app with native features | Tauri |

All expansions share the same React codebase with platform-specific adaptations.

---

## Table of Contents

1. [Apple Sign-In](#apple-sign-in)
2. [Native Mobile Apps](#native-mobile-apps)
3. [Offline Architecture](#offline-architecture)
4. [macOS App](#macos-app)
5. [Initial Sync & Progressive Download](#initial-sync--progressive-download)
6. [Timeline](#timeline)

---

# Apple Sign-In

Add Sign in with Apple as an OAuth option alongside Google and email/password.

## Requirements

- Apple Developer Account ($99/year)
- App ID with Sign in with Apple capability
- Services ID for web authentication
- Private key for token signing

## Setup Steps

1. **Create App ID** in Apple Developer Console with Sign in with Apple enabled
2. **Create Services ID** for web auth, configure redirect URL to Supabase callback
3. **Generate private key** for Sign in with Apple
4. **Configure Supabase** with Services ID, Team ID, Key ID, and private key

## Implementation

Frontend auth store already supports Apple Sign-In pattern. When ready:

1. Enable Apple provider in Supabase Dashboard
2. Add Apple credentials from Apple Developer Console
3. Restore `signInWithApple` action in auth store
4. Add Apple button to login/welcome pages

---

# Native Mobile Apps

iOS and Android apps via Capacitor, extending the web MVP with native capabilities.

## Platform Detection

```typescript
// src/lib/platform.ts
export type Platform = 'web' | 'ios' | 'android' | 'macos';

export function getPlatform(): Platform {
  if (window.__TAURI__) return 'macos';
  if (window.Capacitor?.isNativePlatform()) {
    return Capacitor.getPlatform() as 'ios' | 'android';
  }
  return 'web';
}

export const isNative = () => ['ios', 'android'].includes(getPlatform());
export const isDesktop = () => ['web', 'macos'].includes(getPlatform());
export const isMobile = () => ['ios', 'android', 'web'].includes(getPlatform());
```

## Native Interaction Patterns

Patterns that differ from web MVP:

### Long-Press Actions

Replace overflow menu `[⋯]` with native long-press:

```typescript
// Mobile: Native action sheet via Capacitor
import { ActionSheet, ActionSheetButtonStyle } from '@capacitor/action-sheet';

async function showWordActions(word: Word, mode: 'queue' | 'skipped') {
  const result = await ActionSheet.showActions({
    title: word.word,
    options: mode === 'queue' ? [
      { title: 'Add to Priority' },
      { title: 'Skip Word', style: ActionSheetButtonStyle.Destructive },
      { title: 'Cancel', style: ActionSheetButtonStyle.Cancel },
    ] : [
      { title: 'Restore All Senses' },
      { title: 'Cancel', style: ActionSheetButtonStyle.Cancel },
    ],
  });
  // Handle result.index
}
```

### Haptic Feedback

```typescript
import { Haptics, ImpactStyle } from '@capacitor/haptics';

// On skip action
await Haptics.impact({ style: ImpactStyle.Medium });

// On undo
await Haptics.notification({ type: 'success' });
```

### Pull-to-Refresh

Native pull-to-refresh instead of refresh button:

```typescript
import { useCallback } from 'react';

function QueueScreen() {
  const { refetch } = useQuery(['queue']);

  const handleRefresh = useCallback(async () => {
    await refetch();
  }, [refetch]);

  return (
    <IonContent>
      <IonRefresher slot="fixed" onIonRefresh={handleRefresh}>
        <IonRefresherContent />
      </IonRefresher>
      {/* List content */}
    </IonContent>
  );
}
```

### Bottom Sheets

Native bottom sheets for filters instead of modals:

```typescript
import { BottomSheet } from '@capacitor/bottom-sheet';  // or custom implementation

function FilterSheet({ isOpen, onClose, onSelect }) {
  // Native feeling bottom sheet with drag-to-dismiss
}
```

### Drag-to-Reorder

Priority queue items can be reordered with drag handles:

```typescript
import { DndContext, closestCenter } from '@dnd-kit/core';
import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable';

function PriorityList({ items, onReorder }) {
  return (
    <DndContext onDragEnd={handleDragEnd}>
      <SortableContext items={items} strategy={verticalListSortingStrategy}>
        {items.map(item => (
          <SortableWordRow key={item.id} item={item} />
        ))}
      </SortableContext>
    </DndContext>
  );
}
```

### Swipe Gestures

Sidebar closes with swipe left:

```typescript
import { useGesture } from '@use-gesture/react';

function Sidebar({ isOpen, onClose }) {
  const bind = useGesture({
    onDrag: ({ movement: [mx], cancel }) => {
      if (mx < -50) {
        cancel();
        onClose();
      }
    },
  });

  return <aside {...bind()}>{/* Sidebar content */}</aside>;
}
```

## Native Libraries

| Purpose | Library |
|---------|---------|
| Action sheets | `@capacitor/action-sheet` |
| Haptics | `@capacitor/haptics` |
| Network detection | `@capacitor/network` |
| Local storage | `@capacitor-community/sqlite` |
| File system | `@capacitor/filesystem` |
| App lifecycle | `@capacitor/app` |
| Background tasks | `@capacitor/background-task` |
| Gestures | `@use-gesture/react` |
| Drag and drop | `@dnd-kit/core` |

---

# Offline Architecture

Local-first architecture enabling full functionality without network connectivity.

## Core Principles

1. **Local is truth** — UI reads from local database, never waits for network
2. **Optimistic updates** — Actions apply immediately, sync in background
3. **Queue everything** — Mutations stored locally, processed when online
4. **Graceful degradation** — Features work offline, enhance when connected

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Device                                          │
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │              │    │              │    │              │                   │
│  │   React UI   │◄──►│   Zustand    │◄──►│ React Query  │                   │
│  │              │    │  (UI State)  │    │  (Data)      │                   │
│  │              │    │              │    │              │                   │
│  └──────────────┘    └──────────────┘    └──────┬───────┘                   │
│                                                  │                           │
│                                                  ▼                           │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                         Data Layer                                     │  │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                │  │
│  │  │             │    │  Mutation   │    │ Generation  │                │  │
│  │  │   SQLite    │◄──►│   Queue     │    │   Queue     │                │  │
│  │  │  (Local DB) │    │             │    │             │                │  │
│  │  │             │    └──────┬──────┘    └──────┬──────┘                │  │
│  │  └─────────────┘           │                  │                        │  │
│  │                            └────────┬─────────┘                        │  │
│  │                                     ▼                                  │  │
│  │                            ┌─────────────┐                             │  │
│  │                            │    Sync     │                             │  │
│  │                            │   Engine    │                             │  │
│  │                            └──────┬──────┘                             │  │
│  └───────────────────────────────────┼───────────────────────────────────┘  │
│                                      │                                       │
└──────────────────────────────────────┼───────────────────────────────────────┘
                                       │
                                       ▼
                    ┌──────────────────────────────────────┐
                    │              Supabase                 │
                    │  ┌──────────┐  ┌──────────┐          │
                    │  │ Postgres │  │ Storage  │          │
                    │  │          │  │ (Images) │          │
                    │  └──────────┘  └──────────┘          │
                    └──────────────────────────────────────┘
```

## Platform Storage

| Platform | Data Storage | Technology |
|----------|--------------|------------|
| iOS/Android | SQLite | `@capacitor-community/sqlite` |
| macOS (Tauri) | SQLite | Native Rust SQLite |
| Web (future) | IndexedDB | `idb` library |

## Local Database Schema

```sql
-- User preferences (synced)
CREATE TABLE preferences (
  id TEXT PRIMARY KEY DEFAULT 'user',
  pronunciation_region TEXT DEFAULT 'colombian',
  audio_voice TEXT DEFAULT 'dorothy',
  image_style TEXT DEFAULT 'ghibli',
  updated_at TEXT NOT NULL
);

-- Decks
CREATE TABLE decks (
  id TEXT PRIMARY KEY,
  language TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  sync_status TEXT DEFAULT 'synced'  -- 'synced' | 'pending' | 'conflict'
);

-- Cards
CREATE TABLE cards (
  id TEXT PRIMARY KEY,
  deck_id TEXT NOT NULL REFERENCES decks(id),
  word TEXT NOT NULL,
  sense_id TEXT NOT NULL,
  meaning TEXT NOT NULL,
  definition TEXT,
  example TEXT,
  ipa TEXT,
  image_prompt TEXT,
  image_style TEXT,
  image_url TEXT,
  image_status TEXT DEFAULT 'queued',  -- 'queued' | 'generating' | 'ready' | 'error'
  audio_word_url TEXT,
  audio_example_url TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  sync_status TEXT DEFAULT 'pending'
);

-- SRS review data
CREATE TABLE reviews (
  id TEXT PRIMARY KEY,
  card_id TEXT NOT NULL REFERENCES cards(id),
  ease_factor REAL DEFAULT 2.5,
  interval_days INTEGER DEFAULT 0,
  repetitions INTEGER DEFAULT 0,
  status TEXT DEFAULT 'learning',  -- 'learning' | 'active' | 'mature'
  learning_step INTEGER DEFAULT 0,
  next_review TEXT,
  last_review TEXT,
  updated_at TEXT NOT NULL,
  sync_status TEXT DEFAULT 'synced'
);

-- Queue state (which senses are skipped/priority)
CREATE TABLE queue_state (
  id TEXT PRIMARY KEY,  -- Format: "{language}:{word}:{sense_id}"
  language TEXT NOT NULL,
  word TEXT NOT NULL,
  sense_id TEXT NOT NULL,
  status TEXT NOT NULL,  -- 'queued' | 'priority' | 'skipped' | 'added'
  priority_order INTEGER,  -- For ordering priority items
  updated_at TEXT NOT NULL,
  sync_status TEXT DEFAULT 'pending'
);

-- Mutation queue (pending changes to sync)
CREATE TABLE mutation_queue (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  payload TEXT NOT NULL,  -- JSON
  created_at TEXT NOT NULL,
  status TEXT DEFAULT 'pending',  -- 'pending' | 'processing' | 'failed'
  retry_count INTEGER DEFAULT 0,
  last_error TEXT
);

-- Generation queue (pending image/audio generation)
CREATE TABLE generation_queue (
  id TEXT PRIMARY KEY,
  card_id TEXT NOT NULL REFERENCES cards(id),
  type TEXT NOT NULL,  -- 'image' | 'audio_word' | 'audio_example'
  prompt TEXT,  -- For images
  text TEXT,    -- For audio
  style TEXT,   -- For images
  created_at TEXT NOT NULL,
  status TEXT DEFAULT 'queued',  -- 'queued' | 'processing' | 'complete' | 'failed'
  retry_count INTEGER DEFAULT 0,
  last_error TEXT
);

-- Indexes
CREATE INDEX idx_cards_deck ON cards(deck_id);
CREATE INDEX idx_reviews_next ON reviews(next_review);
CREATE INDEX idx_queue_state_language ON queue_state(language, status);
CREATE INDEX idx_mutation_queue_status ON mutation_queue(status, created_at);
CREATE INDEX idx_generation_queue_status ON generation_queue(status, created_at);
```

## Mutation Queue

All data-modifying actions are queued locally before syncing.

```typescript
type Mutation =
  | { type: 'create_card'; payload: CreateCardPayload }
  | { type: 'review_card'; payload: ReviewPayload }
  | { type: 'skip_sense'; payload: SkipSensePayload }
  | { type: 'restore_sense'; payload: RestoreSensePayload }
  | { type: 'skip_word'; payload: SkipWordPayload }
  | { type: 'restore_word'; payload: RestoreWordPayload }
  | { type: 'reorder_priority'; payload: ReorderPayload }
  | { type: 'update_preferences'; payload: PreferencesPayload }
  | { type: 'create_deck'; payload: CreateDeckPayload };
```

### Idempotency

All mutations include a client-generated ID. Server uses this for idempotency:
- If mutation with same ID already processed, return success without re-applying
- Prevents duplicate card creation on retry
- Prevents duplicate review recording

## Generation Queue

Image and audio generation requests queued separately from data mutations.

### Flow

1. User creates card offline
2. Card saved to local DB with `image_status: 'queued'`
3. Generation request added to `generation_queue`
4. UI shows "Waiting for connection" placeholder
5. Network returns → generation processor starts
6. Request sent to generation API
7. On success: download asset, update card, mark complete
8. On failure: increment retry, try again (max 3 retries)

### Retry Strategy

| Attempt | Delay |
|---------|-------|
| 1 | Immediate |
| 2 | 30 seconds |
| 3 | 5 minutes |
| Failed | Manual retry required |

## Sync Engine

Bidirectional sync between local SQLite and Supabase.

### Sync Triggers

- Network status changes (offline → online)
- App returns to foreground
- Periodic sync when online (every 5 minutes)
- Manual pull-to-refresh

### Conflict Resolution: Last-Write-Wins

When the same record is modified on multiple devices:

1. Server tracks `updated_at` for each record
2. On sync, compare local and remote `updated_at`
3. Most recent timestamp wins
4. Losing changes are discarded

This is acceptable because:
- Review data: Most recent review is always correct
- Queue state: Order of operations doesn't matter
- Preferences: User expects most recent setting

## Offline UI States

### Network Status Indicator

```
┌─────────────────────────────────┐
│ ☁️ Offline · Changes will sync  │
├─────────────────────────────────┤
│  [≡]  Cards                     │
│  ...                            │
```

### Pending Generation Placeholder

```
┌─────────────────────────────────┐
│        ┌─────────────────┐      │
│        │       ☁️        │      │
│        │                 │      │
│        │  Waiting for    │      │
│        │  connection     │      │
│        │                 │      │
│        │  Image will     │      │
│        │  generate       │      │
│        │  automatically  │      │
│        └─────────────────┘      │
│                                 │
│  llamar  /ʝaˈmaɾ/              │
└─────────────────────────────────┘
```

### Sync Status

```
Sidebar footer:
┌─────────────┐
│ Settings    │
│ ↻ Syncing...│
└─────────────┘
```

### Components

```typescript
interface BadgeProps {
  variant: 'pending' | 'learning' | 'active' | 'mature' | 'offline';
  // offline variant: orange with ☁️ icon
}

interface CardImageProps {
  status: 'loading' | 'ready' | 'error' | 'queued';
  // queued: shows offline placeholder
}
```

---

# Initial Sync & Progressive Download

When a user logs in on a new device with existing data (e.g., 1000 cards).

## Problem

Downloading 1000 images upfront would be:
- ~500MB-2GB of data
- Minutes to hours of waiting
- Bad first experience

## Solution: Progressive Download

```
First sync:
1. Download metadata only (cards, reviews, queue state) — fast, ~1MB
2. App is immediately usable
3. Images download progressively in background
4. Prioritize by what user needs soonest
```

### Download Priority

| Priority | What | Why |
|----------|------|-----|
| 1 | Cards due today | Needed for immediate review |
| 2 | Cards due this week | Likely to be reviewed soon |
| 3 | Cards currently visible | User is looking at them |
| 4 | Remaining cards | Background, low priority |

### First Launch UI

```
┌─────────────────────────────────────────────────────────────┐
│  [≡]                                                        │
│                                                             │
│                          Mellia                          │
│                          ✦                                  │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Spanish Vocab                            [+ Add]   │   │
│  │  12 due • 156 cards                                 │   │
│  │  ↓ Downloading images (23 of 156)...               │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

Review works immediately if due cards are downloaded.

### Settings: Download Preferences

```
Settings → Storage:
┌─────────────────────────────────────────────────────────────┐
│  OFFLINE STORAGE                                            │
│  ─────────────────────────────────────────────────────────  │
│  Downloaded: 847 of 1,024 images (1.2 GB)                  │
│  [Download All]  [Clear Cache]                              │
│                                                              │
│  Auto-download:                                              │
│    ○ Due cards only (recommended)                           │
│    ○ All cards                                              │
│    ○ None (stream when online)                              │
└─────────────────────────────────────────────────────────────┘
```

---

# macOS App

Native macOS application using Tauri.

## Why Tauri

| Factor | Tauri | Electron |
|--------|-------|----------|
| Bundle size | ~15MB | ~150MB |
| Memory usage | Lower (system WebView) | Higher (bundled Chromium) |
| Startup time | Faster | Slower |
| Native feel | Better | Adequate |

## Project Structure

```
mellia/
├── src/                    # Shared React app
│   ├── components/
│   ├── pages/
│   └── ...
├── src-tauri/              # Tauri-specific (Rust)
│   ├── src/
│   │   ├── main.rs
│   │   ├── menu.rs         # Native menu bar
│   │   ├── dock.rs         # Dock badge
│   │   └── notifications.rs
│   ├── Cargo.toml
│   └── tauri.conf.json
├── capacitor/              # Mobile-specific
└── package.json
```

## Keyboard Shortcuts

All web shortcuts preserved, plus macOS-specific:

| Shortcut | Action |
|----------|--------|
| `⌘Q` | Quit application |
| `⌘W` | Close window |
| `⌘H` | Hide application |
| `⌘M` | Minimize window |
| `⌘1-4` | Navigate to Decks/Cards/Queue/Skipped |

## Enhanced Animations

Desktop provides more rendering headroom:

```typescript
// Page transitions with spring physics
const pageTransition = {
  initial: { opacity: 0, x: 20, filter: 'blur(4px)' },
  animate: { opacity: 1, x: 0, filter: 'blur(0px)' },
  exit: { opacity: 0, x: -20, filter: 'blur(4px)' },
  transition: { type: 'spring', stiffness: 300, damping: 30 },
};

// 3D card flip for review
const cardFlip = {
  front: { rotateY: 0 },
  back: { rotateY: 180 },
  transition: { type: 'spring', stiffness: 200, damping: 25 },
};
```

## Dock Badge

Show cards due for review:

```rust
#[tauri::command]
pub fn set_dock_badge(count: Option<u32>) {
    // Set dock badge to show due count
}
```

## Native Notifications

```rust
#[tauri::command]
pub fn show_notification(title: String, body: String) {
    Notification::new("com.spanishcards.app")
        .title(&title)
        .body(&body)
        .show()
        .unwrap();
}
```

| Trigger | Title | Body |
|---------|-------|------|
| Cards due | "Time to review!" | "You have 12 cards due" |
| Streak at risk | "Keep your streak!" | "Review today to maintain your 5-day streak" |
| Generation complete | "Cards ready" | "3 new card images generated" |

## Menu Bar Widget (v2)

```
┌─────────────────┐
│ 🎴 12 due       │
├─────────────────┤
│ Spanish Vocab   │
│   12 cards due  │
│   [Start Review]│
├─────────────────┤
│ Open App        │
│ Quit            │
└─────────────────┘
```

## Build & Distribution

```bash
# Development
npm run tauri dev

# Production
npm run tauri build
# Output: Mellia.app
```

**Distribution:** Direct download + Sparkle for auto-updates. Consider Mac App Store later.

---

# Timeline

| Phase | Focus | Platforms |
|-------|-------|-----------|
| **MVP** | Web app, online-only | Desktop + mobile browsers |
| **Expansion 1** | Native mobile apps | iOS, Android (Capacitor) |
| **Expansion 2** | Offline mode | All platforms |
| **Expansion 3** | macOS app | macOS (Tauri) |

### Expansion 1: Native Mobile

- Capacitor wrapper
- Native action sheets, haptics, pull-to-refresh
- App Store / Play Store distribution
- Push notifications for review reminders

### Expansion 2: Offline Mode

- SQLite local storage
- Mutation queue for offline actions
- Generation queue for images/audio
- Sync engine with conflict resolution
- Progressive image download

### Expansion 3: macOS App

- Tauri wrapper
- Enhanced animations
- Dock badge, native notifications
- Menu bar widget (v2)
