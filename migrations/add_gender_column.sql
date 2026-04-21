-- Migration: Add grammatical gender column to dictionary_senses
-- Date: 2025-02-02
-- Description: Adds gender column to store grammatical gender (m, f, mf, n, m-p, f-p)
--              for nouns extracted from Wiktionary data.
--
-- After running this migration, reload the dictionary to populate gender data:
--   python -m src.dictionary.loader --language es
--   python -m src.dictionary.loader --language de

-- Add gender column (NULL for non-nouns or when gender data unavailable)
ALTER TABLE dictionary_senses ADD COLUMN IF NOT EXISTS gender TEXT;
