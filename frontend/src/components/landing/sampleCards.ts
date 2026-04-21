import type { ShowcaseCard } from './CardShowcase'

/**
 * Sample cards for the landing page carousel.
 *
 * Each card represents a personal childhood memory to demonstrate
 * how Mellia creates memorable visual associations for vocabulary.
 *
 * displayPrompt: Short version shown on the card (personal, evocative)
 * generationPrompt: Full prompt used for image generation (more descriptive)
 * style: Image style code (ghibli, simpsons, rick_morty, marvel_comic)
 */
export interface LandingCard extends ShowcaseCard {
  displayPrompt: string
  generationPrompt: string
  style: 'ghibli' | 'simpsons' | 'rick_morty' | 'marvel_comic'
}

// Base URL for the public R2 bucket serving landing page media.
// Set VITE_LANDING_MEDIA_URL in .env to override (e.g. https://pub-<hash>.r2.dev).
const LANDING_MEDIA_URL = (
  import.meta.env.VITE_LANDING_MEDIA_URL ?? 'https://your-landing-media.example.com'
).replace(/\/$/, '')

const img = (name: string) => `${LANDING_MEDIA_URL}/landing/images/${name}`
const audio = (name: string) => `${LANDING_MEDIA_URL}/landing/audio/${name}`

export const SAMPLE_CARDS: LandingCard[] = [
  {
    id: '1',
    word: 'mariposa',
    ipa: 'ma.ɾi.ˈpo.sa',
    definition: 'butterfly',
    language: 'Spanish',
    prompt: 'a butterfly on my hand',
    displayPrompt: 'a butterfly on my hand',
    generationPrompt:
      "A young child's hand extended with fingers spread, a delicate orange monarch butterfly gently landing on their fingertip, in a sun-dappled garden full of wildflowers and lavender, grandmother's weathered cottage with climbing roses in the soft-focus background, warm golden afternoon light filtering through the trees",
    style: 'ghibli',
    imageUrl: img('mariposa.webp'),
    audioUrl: audio('mariposa.mp3'),
  },
  {
    id: '2',
    word: 'Fahrrad',
    ipa: 'ˈfaːɐ̯ˌʁaːt',
    definition: 'bicycle',
    language: 'German',
    prompt: 'learning to ride my bike',
    displayPrompt: 'learning to ride my bike',
    generationPrompt:
      "A determined child on a red bicycle with training wheels just removed and lying on the ground nearby, parent's hands visible just letting go of the seat, quiet tree-lined suburban street with golden autumn leaves scattered on the pavement, late afternoon shadows stretching long, expression of nervous excitement on the child's face",
    style: 'simpsons',
    imageUrl: img('fahrrad.webp'),
    audioUrl: audio('fahrrad.mp3'),
  },
  {
    id: '3',
    word: 'étoile',
    ipa: 'e.twal',
    definition: 'star',
    language: 'French',
    prompt: 'counting stars with mom',
    displayPrompt: 'counting stars with mom',
    generationPrompt:
      "A mother and young child lying side by side on a plaid blanket in a meadow at night, both pointing up at a vast sky filled with countless twinkling stars and the Milky Way visible, warm summer evening with fireflies dancing around them, tall grass swaying gently, expression of wonder and closeness, the mother's arm around the child",
    style: 'ghibli',
    imageUrl: img('étoile.webp'),
    audioUrl: audio('étoile.mp3'),
  },
  {
    id: '4',
    word: 'gelato',
    ipa: 'dʒeˈlaːto',
    definition: 'ice cream',
    language: 'Italian',
    prompt: 'my first ice cream',
    displayPrompt: 'my first ice cream',
    generationPrompt:
      "A small child sitting on a colorful striped beach towel holding a melting strawberry gelato cone with sprinkles, ice cream dripping down their hand, bright summer day with turquoise ocean waves in background, a half-built sandcastle with a tiny flag beside them, beach umbrella providing shade, pure joy on the child's face, seagulls in the distance",
    style: 'rick_morty',
    imageUrl: img('gelato.webp'),
    audioUrl: audio('gelato.mp3'),
  },
  {
    id: '5',
    word: 'lluvia',
    ipa: 'ˈʎu.βja',
    definition: 'rain',
    language: 'Spanish',
    prompt: 'dancing in the rain',
    displayPrompt: 'dancing in the rain',
    generationPrompt:
      'A child with arms outstretched and face turned up to the sky in pure bliss, dancing barefoot in warm summer rain on a quiet residential street, splashing in puddles with abandon, rain boots discarded nearby, a rainbow beginning to form in the clearing sky behind them, droplets catching the light, wet hair plastered to their forehead with a huge smile',
    style: 'marvel_comic',
    imageUrl: img('lluvia.webp'),
    audioUrl: audio('lluvia.mp3'),
  },
  {
    id: '6',
    word: 'Drachen',
    ipa: 'ˈdʁaxən',
    definition: 'kite',
    language: 'German',
    prompt: 'flying kites with grandpa',
    displayPrompt: 'flying kites with grandpa',
    generationPrompt:
      "A child running across a green hillside with grandfather watching proudly, flying a colorful diamond-shaped kite with long streaming rainbow tails against a bright blue sky with puffy white clouds, windy spring day with their hair and clothes blown by the breeze, the kite string taut in the child's small hands, wildflowers dotting the grass",
    style: 'rick_morty',
    imageUrl: img('drachen.webp'),
    audioUrl: audio('drachen.mp3'),
  },
  {
    id: '7',
    word: 'ballon',
    ipa: 'ba.lɔ̃',
    definition: 'balloon',
    language: 'French',
    prompt: 'my red balloon',
    displayPrompt: 'my red balloon',
    generationPrompt:
      "A small child clutching the string of a bright red helium balloon tightly in both hands at a carnival at dusk, ferris wheel glowing with colorful lights in the background, cotton candy vendor's cart nearby with pink clouds of spun sugar, carousel horses visible, the child looking up at the balloon with protective determination, magical twilight atmosphere with string lights everywhere",
    style: 'simpsons',
    imageUrl: img('ballon.webp'),
    audioUrl: audio('ballon.mp3'),
  },
  {
    id: '8',
    word: 'praia',
    ipa: 'ˈpɾajɐ',
    definition: 'beach',
    language: 'Portuguese',
    prompt: 'sandcastles with dad',
    displayPrompt: 'sandcastles with dad',
    generationPrompt:
      "A child and father kneeling together building an elaborate sandcastle with towers and a moat, waves gently lapping at the shore nearby threatening to reach their creation, golden hour sunset light casting long shadows, colorful beach umbrellas and towels in the distance, bucket and shovel tools scattered around, both concentrating intensely, father guiding the child's hands to place a shell decoration on top",
    style: 'marvel_comic',
    imageUrl: img('praia.webp'),
    audioUrl: audio('praia.mp3'),
  },
]
