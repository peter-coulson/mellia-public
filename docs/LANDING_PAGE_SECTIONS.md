# Landing Page Sections

## Core Positioning

- **Primary value**: Memory creation — tying flashcards to visual memories is the optimal way to learn vocabulary
- **Secondary value**: Effortless — you create the memory, we handle everything else
- **Target users**: Language learners who use Anki or want quality flashcards
- **Tone**: Upfront, clear, honest. No gimmicks. Build trust.
- **Don't push**: AI — show the result, not the technology

## SEO

Optimise for brand discovery only:
- Target keywords: "Mellia", "Mellia App"
- Title tag: `Mellia - Effortless Vocabulary Flashcards for Language Learners`
- H1 containing brand name
- Not targeting generic "flashcard" or "vocabulary app" searches

## Page Structure

```
Hero + Carousel (final — see LandingPage.tsx)
  ↓
┌─────────────────────────────────────┐
│  HOW IT WORKS (3-step flow)         │
│  1. Find Your Word                  │
│  2. Create Your Memory ← KEY        │
│  3. Generate                        │
├─────────────────────────────────────┤
│  ANATOMY OF A CARD                  │
│  Front/back + supporting elements   │
├─────────────────────────────────────┤
│  INTERACTIVE DEMO                   │
│  Try creating a card                │
├─────────────────────────────────────┤
│  ANKI EXPORT                        │
│  Works with your existing workflow  │
├─────────────────────────────────────┤
│  PRICING                            │
│  Simple pricing, everything included│
└─────────────────────────────────────┘
  ↓
Footer
```

---

## The Memory Science Framework

Two distinct mechanisms make Mellia effective:

### Layer 1: Creation = Encoding

The act of making a card is itself a memorable experience:

- **Investment** — Thinking about the word, crafting a prompt
- **Choice** — Selecting a visual style
- **Anticipation** — Wondering what the image will look like
- **Surprise** — The reveal of the generated image
- **Ownership** — This is YOUR mental image, not generic stock

This emotional and cognitive investment creates a strong encoding event. The card isn't just data — it's an experience you had.

### Layer 2: Review = Retrieval

The card structure reconnects you to the creation memory:

- **Front:** The arbitrary foreign word
- **Back:** Your image (the memory you created)

The review process: **"What memory did I create for this word?"**

Word triggers image. Image triggers meaning. That's the retrieval path.

### Layer 3: Supporting Elements

Audio, IPA, example sentences complete the card but aren't the primary memory mechanism:

- Correct pronunciation from day one
- Context for natural usage
- Reference material for deeper learning

---

## Section 1: How It Works

Three steps, with Step 2 carrying the most visual weight.

### Step 1: Find Your Word

**Purpose:** Show entry points (search or queue)

**Messaging:**
- Light touch, not the focus
- "Search for any word, or take the next one from your frequency queue"

---

### Step 2: Create Your Memory

**Purpose:** The money section. Explain why the creation process matters.

**Messaging themes:**
- The prompt is YOUR mental image, your association
- More detail in your prompt = stronger memory
- Style selection adds personal expression
- The surprise of the result creates emotional encoding

**Key copy directions:**
- "You describe the memory. We bring it to life."
- "The more vivid your prompt, the stronger your recall."
- "This isn't a generic image — it's your imagination, visualized."

**Elements to include:**
- Example card (back visible) with its prompt shown
- Copy explaining why the prompt matters
- Style selection preview (small swatches or thumbnails)
- Optional: Brief science callout (blockquote style)

---

### Step 3: Generate

**Purpose:** Emphasize effortlessness — one click, everything done.

**Messaging:**
- "Press generate. We handle everything else."
- Light touch, quick read
- Reinforces the "effortless" positioning

---

## Section 2: Anatomy of a Card

**Purpose:** Show what you get and why each element matters for memory.

**Key concept:** Front/back structure is the retrieval mechanism

### Front Side

- The arbitrary foreign word
- Clean, focused — just the word
- "What memory did I create for this?"

### Back Side (The Reveal)

**Primary: Your image**
- The memory you created
- This is the retrieval anchor

**Supporting elements:**

| Element | What | Why |
|---------|------|-----|
| Native audio | Multiple voices, accents | Correct pronunciation from day one |
| IPA transcription | Phonetic notation | Self-correct without audio |
| Example sentence | Natural context | Words in isolation don't stick |
| Definition | Clear meaning | Disambiguation, reference |

**Messaging for supporting elements:**
- Frame as "everything a flashcard needs" but secondary to the image
- These complete the card for serious language learning
- Brief, not a feature dump

---

## Section 3: Interactive Demo

**Purpose:** Let visitors try creating a card without signing up

**Behaviour:**
- Same experience as logged-in app
- Language selection + word input
- Full card creation flow
- Cards not saved to account (session/local state only)
- Prompt to sign up after creation

---

## Section 4: Anki Export

**Purpose:** Key differentiator for target audience (Anki users)

**Messaging:**
- "Works with Anki"
- Export with all metadata intact — images, audio, IPA, example sentences
- "Your workflow stays the same, but card creation becomes effortless"

---

## Section 5: Pricing

**Purpose:** Clear, simple pricing

**Messaging:**
- One plan, everything included
- Monthly ($7.99) or annual ($71.99, 3 months free)
- "Get started" CTA

---

## Open Questions

- [ ] Exact copy for Step 2 (needs wordsmithing)
- [ ] Which example card to feature (language, word, prompt)
- [ ] Style swatches: Show actual generated images or abstract?
- [ ] Science callout: Include or keep implicit in the copy?

---

## Implementation Notes

Replaces `ScienceSection`, `ExportSection`, and `FeaturesSection` in `LandingPage.tsx`.

New sections to build:
- `HowItWorksSection` (3 steps)
- `CardAnatomySection` (front/back)
- `InteractiveDemoSection` (card creation flow)
- `AnkiExportSection` (brief callout)
