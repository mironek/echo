# English pronunciation in other languages - contributor guide

Echo reads English words inside non-English text with English pronunciation, spoken by the
non-English voice ("a Pole who pronounces English well"). Today this works **only for Polish**.
This guide explains how it works and how to add another language (Hindi, Japanese, Chinese,
German, Ukrainian…). It is written so that a human contributor or a coding agent (Claude Code
or similar) can follow it step by step.

If you use an agent: give it this file and say which language to add. Everything it needs is
here and in `server/echo_tts/spokenforeign.py`.

## How it works (Polish today)

All logic is in `server/echo_tts/spokenforeign.py`. It runs from `cleanMarkdown()` in
`server/echo_tts/text.py` when the *English pronunciation* setting is on.

1. **Find English words** in each sentence of the cleaned text:
   - the whole sentence is English (`isEnglishSentence`: at least 2 English stopwords and more
     than native ones, no native-only letters) → every word is English;
   - a code identifier (`getVoice`, `snake_case`) or a word inside `` `code` `` → English;
   - otherwise `isEnglishWord`: a word with native-only letters (`ąęł…`) or on `POLISH_WORDS`
     stays native; a word on `ENGLISH_WORDS` is English; longer words fall back to spelling
     patterns (`ENGLISH_PATTERN` vs `POLISH_PATTERN`).
2. **Function-word rule.** Words on `FUNCTION_WORDS` (*the, on, my, go, no, same…*) are English
   only in a group with an English *content* word ("on click", "the same file"). Alone they
   stay native, because many are also native words (Polish *on* = he, *my* = we, *go* = him,
   *same* = alone).
3. **Group** neighbouring English words (separated only by spaces) into one phrase.
4. **Phonemize** the phrase with espeak `en-us` (the phonemizer Piper itself uses).
5. **Map** English phonemes to the closest phonemes of the target voice (`PHONEME_MAP`,
   `SOFTENING_BEFORE_I`). The native voice was never trained on English phonemes, so unmapped
   ones would sound wrong or be dropped.
6. **Insert** the result as Piper's raw phoneme block `[[ … ]]`. Piper speaks it with the
   native voice; the rest of the sentence is phonemized normally.

Words Echo itself inserts in the native language (path and link descriptions, month names…)
are never treated as English (`nativeVocabulary`).

## Adding a language

Turn the Polish-only constants into a per-language profile, then add a profile for the new
language. Keep Polish behaviour unchanged.

### 1. Profile per language

Today these constants are Polish-specific:

| Constant | Polish value | What a new language needs |
|---|---|---|
| `SUPPORTED_LANGUAGES` | `{"pl"}` | add the language code |
| `PHONEME_MAP` | English → Polish phonemes | English → target phonemes (step 2) |
| `SOFTENING_BEFORE_I` | Polish-specific fix | only if the target has a similar issue |
| `POLISH_LETTERS` | `ąćęłńóśźż` | letters that exist only in the target language |
| `POLISH_WORDS` | native words that look English | the same idea for the target (step 4) |
| `POLISH_PATTERN` | `rz, sz, cz, ów…` | typical spelling of the target, or none |
| `STOPWORDS["pl"]` (in `languages.py`) | used by `isEnglishSentence` | stopwords of the target |

`ENGLISH_WORDS`, `FUNCTION_WORDS` and `ENGLISH_PATTERN` describe English and can stay shared.

A simple shape: a dict `PROFILES = {"pl": {...}, "hi": {...}}`, and `markEnglish(text, language)`
picks the profile by the language code instead of checking `SUPPORTED_LANGUAGES`.

### 2. Phoneme map (the most important part)

1. Find the Piper voice(s) for the language and open the model's `.onnx.json`: its
   `phoneme_id_map` is the list of phonemes the voice knows. Its `espeak.voice` tells which
   espeak voice phonemizes native text.
2. Phonemize a set of English test words with espeak `en-us` (as `englishPhonemes` does) and
   list every phoneme that appears and is **not** in `phoneme_id_map`.
3. Map each of them to the closest phoneme the voice knows. Longer sequences (diphthongs like
   `oʊ`, `eɪ`) go first. Use how native speakers really pronounce English: an Indian-English
   or Japanese-English accent is the goal, not perfect American English.
4. After mapping, every phoneme in the output must be in `phoneme_id_map`. Add a check for this
   in your tests.

### 3. Detecting English words

- **Latin-script languages** (German, French, Spanish, Polish…) need the full logic above:
  English and native words look alike, so lists and spelling patterns decide.
- **Non-Latin scripts** (Hindi - Devanagari, Japanese, Chinese, Russian, Ukrainian, Greek…) are
  much simpler: a Latin-script word inside such text is almost always English (or a code name).
  `isEnglishWord` can return true for any Latin word of 2+ letters, and the function-word rule
  is not needed (there are no native homographs). Watch for romanized native words (Hinglish,
  pinyin, romaji) only if users write them.
- Languages without spaces (Chinese, Japanese): grouping works on Latin runs, which are
  space-separated anyway; make sure `WORD` and the sentence split handle CJK punctuation
  (`。！？`).

### 4. Native words that look English

Collect native words that are spelled like English words and must stay native (Polish: *on, my,
go, no, same, but, plan, test, link…*). Put content words on the native list; English function
words are already handled by the function-word rule. Native speakers will find more over time;
the list is meant to grow.

### 5. Settings and UI

The *English pronunciation* setting is global. Nothing in the UI needs to change; it simply
starts working for the new language's voice. Update the `englishPronunciation` row in the
"Startup settings" table and the sentence in "Development" that say it works only for Polish
(`README.md` and `README.pl.md`).

## Testing

Test without sound, straight on the functions (use the Python from Echo's venv, which has
Piper):

```
cd server
python -c "from echo_tts.spokenforeign import markEnglish; print(markEnglish('<sentence>', '<code>'))"
```

`[[ … ]]` marks text read with English pronunciation. Prepare 20-30 sentences:

- native sentences with no English (must stay unchanged),
- native sentences with single English content words (*update, commit, deploy*),
- English phrases inside native text ("getting started", "pull request"),
- native words that look English (step 4),
- whole English sentences,
- code in backticks and identifiers (`getVoice`, `snake_case`).

Then listen: run the server with the target voice (`python server/main.py --data <test folder>
--port 59200`) and have a native speaker judge whether English words sound natural. A test
without a native speaker's ear is not finished.

## Checklist for a pull request

- [ ] Polish output unchanged (run the Polish test sentences before and after).
- [ ] Every mapped phoneme exists in the voice's `phoneme_id_map`.
- [ ] Test sentences and their output included in the PR description.
- [ ] Listened to by a native speaker.
- [ ] README updated (which languages are supported).
