/**
 * CardCreationFlow - Section A container
 *
 * Card creation demo with three steps:
 * 1. Setup: Language, word, sense, style selection (static)
 * 2. Prompt: Scroll-linked typing of image prompt
 * 3. Image: Front/back flashcard display (static)
 */

import { useRef, type CSSProperties, type ReactNode } from 'react'
import { useScroll, useReducedMotion } from 'framer-motion'
import { CreationStep } from './CreationStep'
import { SetupStep } from './SetupStep'
import { PromptStep } from './PromptStep'
import { ImageStep } from './ImageStep'

// ============================================
// Styles
// ============================================

const containerStyles: CSSProperties = {
  position: 'relative',
}

// ============================================
// Component
// ============================================

export function CardCreationFlow(): ReactNode {
  const prefersReducedMotion = useReducedMotion() ?? false

  // Refs for each step section
  const setupRef = useRef<HTMLDivElement>(null)
  const promptRef = useRef<HTMLDivElement>(null)
  const imageRef = useRef<HTMLDivElement>(null)

  // Track scroll progress for prompt step only
  const { scrollYProgress: promptProgress } = useScroll({
    target: promptRef,
    offset: ['start center', 'end center'],
  })

  // If reduced motion, show all content immediately without scroll animations
  if (prefersReducedMotion) {
    return (
      <section style={containerStyles}>
        <CreationStep height="auto" ref={setupRef}>
          <SetupStep />
        </CreationStep>
        <CreationStep height="auto" ref={promptRef}>
          <PromptStep progress={promptProgress} reducedMotion />
        </CreationStep>
        <CreationStep height="auto" ref={imageRef}>
          <ImageStep />
        </CreationStep>
      </section>
    )
  }

  return (
    <section style={containerStyles}>
      {/* Step 1: Setup - static display */}
      <CreationStep height="auto" ref={setupRef}>
        <SetupStep />
      </CreationStep>

      {/* Step 2: Prompt - scroll-linked typing */}
      <CreationStep height="200vh" ref={promptRef}>
        <PromptStep progress={promptProgress} />
      </CreationStep>

      {/* Step 3: Image - static display */}
      <CreationStep height="auto" ref={imageRef}>
        <ImageStep />
      </CreationStep>
    </section>
  )
}
