"""
Anki note type definition for vocabulary cards.

Defines the card template with:
- Fields: Word, Translations, Type, Gender, Definition, Example, ExampleEnglish, IPA, Image, WordAudio, SentenceAudio
- Front: Image + monolingual definition
- Back: Word + audio, IPA, type, definition, example with audio (no English)
"""

import genanki

# Stable model ID (must remain constant for Anki to recognize updates)
MODEL_ID = 1607392319

# Field definitions
FIELDS = [
    {"name": "Word"},
    {"name": "Translations"},
    {"name": "Type"},
    {"name": "Gender"},
    {"name": "Definition"},
    {"name": "Example"},
    {"name": "ExampleEnglish"},
    {"name": "IPA"},
    {"name": "Image"},
    {"name": "WordAudio"},
    {"name": "SentenceAudio"},
]

# Card template - Front (image + monolingual definition)
FRONT_TEMPLATE = """
<div class="card front">
  <div class="image-container">
    {{Image}}
  </div>
  {{#Definition}}
  <div class="definition">{{Definition}}</div>
  {{/Definition}}
</div>
"""

# Card template - Back (monolingual, no English)
BACK_TEMPLATE = """
<div class="card back">
  <div class="image-container small">
    {{Image}}
  </div>

  <div class="word-section">
    <div class="word">{{Word}}</div>
    {{#IPA}}<div class="ipa">{{IPA}}</div>{{/IPA}}
    {{#WordAudio}}<div class="audio word-audio">{{WordAudio}}</div>{{/WordAudio}}
  </div>

  {{#Type}}<div class="type">{{Type}}{{#Gender}} ({{Gender}}){{/Gender}}</div>{{/Type}}

  {{#Definition}}
  <div class="definition">{{Definition}}</div>
  {{/Definition}}

  {{#Example}}
  <div class="example">
    <div class="example-text">{{Example}}</div>
    {{#SentenceAudio}}<div class="audio sentence-audio">{{SentenceAudio}}</div>{{/SentenceAudio}}
  </div>
  {{/Example}}
</div>
"""

# Styling
CSS = """
.card {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  font-size: 18px;
  text-align: center;
  color: #2c2416;
  background-color: #faf8f5;
  padding: 20px;
  max-width: 500px;
  margin: 0 auto;
}

.card.front {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 300px;
}

.image-container {
  margin-bottom: 16px;
}

.image-container img {
  max-width: 100%;
  max-height: 350px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.image-container.small img {
  max-height: 200px;
}

.word-section {
  margin-bottom: 12px;
}

.word {
  font-family: 'Georgia', serif;
  font-size: 32px;
  font-weight: bold;
  color: #1a1408;
  margin-bottom: 4px;
}

.ipa {
  font-size: 16px;
  color: #6b5d4d;
  margin-bottom: 8px;
}

.type {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: #8b7355;
  background-color: rgba(139, 115, 85, 0.1);
  padding: 4px 10px;
  border-radius: 12px;
  margin-bottom: 12px;
}

.definition {
  font-size: 16px;
  color: #5a4d3d;
  text-align: left;
  margin-bottom: 16px;
  line-height: 1.5;
}

.example {
  background-color: rgba(139, 115, 85, 0.08);
  border-left: 3px solid #c4a77d;
  padding: 12px 16px;
  border-radius: 0 8px 8px 0;
  text-align: left;
}

.example-text {
  font-size: 16px;
  font-style: italic;
  color: #3d3426;
  margin-bottom: 4px;
  line-height: 1.5;
}

.audio {
  display: inline-block;
  margin: 8px 0;
}

/* Night mode support */
.nightMode .card {
  background-color: #1a1a1a;
  color: #e0d8cc;
}

.nightMode .word {
  color: #f0e8dc;
}

.nightMode .ipa {
  color: #a0927f;
}

.nightMode .type {
  color: #b8a080;
  background-color: rgba(184, 160, 128, 0.15);
}

.nightMode .definition {
  color: #b8a898;
}

.nightMode .example {
  background-color: rgba(184, 160, 128, 0.1);
  border-left-color: #8a7a60;
}

.nightMode .example-text {
  color: #d0c8bc;
}
"""


def create_model() -> genanki.Model:
    """Create the Anki note model (note type) for vocabulary cards."""
    return genanki.Model(
        MODEL_ID,
        "Mellia Vocabulary",
        fields=FIELDS,
        templates=[
            {
                "name": "Recognition",
                "qfmt": FRONT_TEMPLATE,
                "afmt": BACK_TEMPLATE,
            },
        ],
        css=CSS,
    )
