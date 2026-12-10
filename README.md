<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
  <img src="assets/logo-light.png" alt="Echo" width="128">
</picture>

# Echo

**English** | [Polski](README.pl.md)

A Claude Code plugin (terminal and the Claude desktop app, Code tab) that **reads Claude's replies aloud** with local neural [Piper](https://github.com/OHF-Voice/piper1-gpl) voices. Speech is generated entirely on your computer: your text is never sent anywhere.

Works on Windows, macOS and Linux (tested on Windows; macOS and Linux are supported but not tested yet).

**Private and local by design:**

- **Nothing leaves your computer** - no cloud, no account, no cost. Speech is generated locally.
- **Local only** - the speech server listens on `127.0.0.1`, so it cannot be reached from the network.
- **No tracking** - no telemetry, no analytics, your conversations are never sent anywhere.
- **Self-contained** - Python environment and voices live in the plugin's own data folder; nothing is installed system-wide.
- **Does not touch Claude's answers** - it only reads them aloud (details: "What Echo changes in Claude Code" below).

## Installation

**Requirements:** Python 3.9 or newer ([python.org](https://www.python.org/downloads/)). On Linux you also need an audio player: `paplay` (PulseAudio/PipeWire), `pw-play`, `aplay` or `ffplay`.

In Claude Code (terminal or VS Code), type these two commands in the message box - they work in every version:

```
/plugin marketplace add mironek/echo
```

```
/plugin install echo@echo
```

`echo@echo` means: the `echo` plugin from the marketplace named `echo`. Newer versions of Claude Code also accept a single command: `/plugin install echo --marketplace mironek/echo`.

From the command line:

```
claude plugin marketplace add mironek/echo
claude plugin install echo@echo
```

In the desktop app: **+** next to the message box → **Plugins** → **Add marketplace**, enter `mironek/echo`, then **Add plugin** next to Echo. A plugin installed in the desktop app works in VS Code too (the same Claude Code settings).

**Right after installing:** if the Echo bar does not appear on its own, type `/reload-plugins` in the message box (or start a new chat) - Claude Code loads new plugins only then.

### Updating

Claude Code does not update plugins from third-party marketplaces on its own - background auto-update is off by default and only you can turn it on. Ways to get a new version of Echo:

- **From Echo:** the **Check for updates** button in Echo settings (⚙, *General* group) or `/echo update`. Echo refreshes its marketplace and updates itself with the `claude` command, then asks you to type `/reload-plugins`.
- **Automatically:** type `/plugin`, open the **Marketplaces** tab, select `echo` and turn auto-update on. Claude Code then checks for new versions in the background.
- **From the command line:**

```
claude plugin marketplace update echo
claude plugin update echo@echo
```

If the **Update** button in the plugin list stays inactive, the marketplace has not been refreshed yet - Claude Code still sees the old version. Refresh the marketplace first (any of the ways above).

### What Echo changes in Claude Code

When you install a plugin, Claude Code warns that plugins can change how it works - so here is exactly what Echo does. Echo only reads Claude's visible replies to speak them on your computer and passes every reply on unchanged; the one thing it adds is a single sentence in Claude's instructions asking it to write messages meant for you as visible text, so they can be read aloud.

- **It reads:** your submitted prompts (only to know when a new answer starts), Claude's replies and their live stream (passed on untouched, nothing is added, removed or rewritten).
- **It changes:** one added sentence in Claude's system instructions - nothing else in your prompts, Claude's replies, tools or files.
- **It runs:** a local speech server (Python) that listens only on `127.0.0.1`; on first run it installs Piper from PyPI and downloads voices from Hugging Face.
- **It never:** collects telemetry, tracks you or sends your conversations anywhere.

### First run

Echo sets everything up by itself in the plugin's data folder; the bar shows the progress:

1. it finds Python and creates its own environment (venv),
2. it installs Piper (`pip install piper-tts`): this takes a few minutes, only the first time,
3. it starts the local speech server,
4. it downloads the basic voice pack: English (Ryan) and Polish (MC Speech), about 60 MB each. More voices are one click away in the languages pane,
5. it shows **Echo is ready** with a **Start Echo** button - Echo starts reading only after you press it (once; later sessions start on their own).

Pop-up notifications tell you about each step. Until you press **Start Echo**, Echo reads nothing and changes nothing in Claude Code.

Right after installation: English interface, **All** mode, Voice **Auto**, **Soft** sounds, **30 days** of memory - all of it is set by the `startup.json` file (below).

If something is missing (for example Python), the bar shows a message and a **Start** button to try again.

### Startup settings (`startup.json`)

The `startup.json` file in the plugin folder sets how Echo works right after installation, with no configuration at all. Changes to the file apply to settings the user has not changed yet (a new installation); users change their own choices in ⚙. Keys starting with `_` are comments.

| Key | Default | Meaning |
|---|---|---|
| `uiLanguage` | `"en"` | Echo interface language: `en`, `pl`, `de`, `fr`, `it`, `es`, `pt`, `ru`, `uk`, `ja`, `zh` |
| `readingMode` | `"live"` | Auto-read mode: `manual` (Manual), `thinking` (Thinking), `final` (Final; the older `auto` also works), `live` (All) |
| `answerCue` | `true` | Play the **result** sound when Claude finishes (`true`/`false`; `false` keeps only the start and end sounds) |
| `voice` | `"auto"` | Voice: `auto` (detects the language of the reply) or a language code, for example `pl` |
| `fallbackLanguage` | `"system"` | Language used when Auto cannot detect the text: `system` (the system language, if it has an installed voice) or a language code |
| `speed` | `1.0` | Reading speed, 0.8-2.0 |
| `sounds` | `"soft"` | Sounds: `off`, `soft`, `bell`, `drop` |
| `memoryDays` | `30` | How long to keep each chat's answer, in days: `0` (off), `7`, `30`, `90` |
| `visualizer` | `"wave"` | Reading visualizer: `off`, `wave`, `bars`, `dot` |
| `pathReading` | `"descriptive"` | How file paths are read: `literal` (as written), `descriptive` (drive, folders, file name, without `\`, `_` and `-`) or `nameOnly` (file name only) |
| `linkReading` | `"descriptive"` | How web links are read: `literal` (the address as written), `descriptive` (what it is and where, e.g. "repository echo by mironek", "video on YouTube") or `nameOnly` (just what it is, e.g. "repository echo"); IDs and codes are never read in the last two. Clickable links (http/https, Markdown links) start with "link to" when `announceLinks` is on, plain text like `www.example.com` never does |
| `announceLinks` | `true` | Say "link to" before clickable links (`true`/`false`) |
| `readingIndicator` | `"arrow"` | Marker of the section being read in the reply: `off`, `italic`, `lines` (a horizontal line above and below the section) or `arrow` ("▶" at the start of the section) |
| `keyDictation` | `true` | Hold-to-talk key for dictation in the Claude app (Windows) |
| `dictationKey` | `106` | Key code of that key (Windows virtual-key code; `106` = Num *, `163` = Right Ctrl; codes as for `shortcutPrevKey`) |
| `dictationSendKey` | `109` | Key held when releasing the dictation key to send the message (`109` = Num -, `161` = Right Shift, `16` = either Shift) |
| `dictationScope` | `"claude"` | Where the dictation key works: `claude` (only when the Claude app is in front) or `global` (in any program; the Claude window must be on screen, it can be covered but not minimized) |
| `keyShortcuts` | `true` | Keyboard shortcuts for reading (Windows): previous section, play/pause, next section, stop (when nothing is playing: play from the start) |
| `shortcutPrevKey`, `shortcutToggleKey`, `shortcutNextKey`, `shortcutStopKey`, `shortcutMuteKey` | `549`, `524`, `551`, `557`, `558` | Keys of the shortcuts: Windows virtual-key code, plus `512` for the numpad key only or `256` for the separate key only (keys like Delete and Num Del share a code); `0` = no key. Defaults: Num 4, Num 5, Num 6, Num 0, Num Del with NumLock off |
| `shortcutScope` | `"claude"` | Where the shortcuts work: `claude` (only when the Claude app is in front) or `global` (in any program) |
| `englishPronunciation` | `true` | Read English words (code, file names, link names, English sentences, common English words) with English pronunciation in a Polish voice (`true`/`false`; Polish only for now) |
| `visualizerColor` | `"orange"` | Visualizer color: `orange`, `white`, `blue`, `teal`, `green`, `lime`, `purple`, `pink`, `red`, `yellow` or your own `#hex` |
| `defaultVoices` | Ryan, MC Speech | Voices downloaded on first run (keys from the Piper catalog) |

**How Echo picks a voice with no settings:** in Auto mode it detects the language of the reply among the languages that have an installed voice (Polish text - Polish voice, English text - English voice). When the language cannot be detected, it uses `fallbackLanguage`, and when that has no voice - the first installed language. Within a language it reads with the voice chosen in ⚙, or without a choice - the first installed one (MC Speech for Polish, Ryan for English). Messages that arrive before the voices are downloaded wait and are read as soon as the first voice is ready.

### Installing from npm

The `claude-echo-tts` package contains the same plugin. A marketplace can point to it instead of the repository:

```json
{
  "name": "echo-npm",
  "owner": { "name": "<author>" },
  "plugins": [{ "name": "echo", "source": { "source": "npm", "package": "claude-echo-tts" } }]
}
```

## The Echo bar

The bar above the message box:

| Element | What it does |
|---|---|
| Section list (e.g. 3/12 and the start of the section, right after ❮ ▶ ❯) | Picks a section: while reading, Echo reads it right away; otherwise it only selects it (▶ starts there) |
| Auto-read mode (after the section list) | The same list as in ⚙ → *Auto-read mode*: change the mode on the fly (Manual / Thinking / Final / All) |
| 🔊 / 🔇 (after the auto-read mode) | Mute: 🔊 means Echo works as usual; click it and it turns into 🔇 - Echo stays silent on its own: it reads nothing automatically and plays no result sound, whatever the auto-read mode (the mode does not change). Muting while reading pauses at once. ▶ still reads |
| ❮ and ❯ | Previous and next section; while reading, they read it right away. While reading they stop at the first and last section; when stopped, they wrap around (from the first ❮ goes to the last, from the last ❯ to the first) |
| ▶ / ⏸ | Reads the current section from its start / pauses it |
| ⏹ | Stops reading and goes back to the first section (dimmed when nothing is being read) |
| Keyboard shortcuts (Windows) | With ⚙ → *Navigation keys* on, ❮, ▶/⏸, ❯ and ⏹ have keys too; the stop key pressed again starts reading; the mute key switches 🔊/🔇. By default the numpad with NumLock off (Num 4, Num 5, Num 6, Num 0, laid out like the buttons, and Num Del for mute); when the numpad types digits, it works as usual. *Change* assigns another key; a key that already has another Echo role (dictation, send, another shortcut) is taken from it, and that role stays without a key. *Key detection* chooses whether they work only in Claude or everywhere |
| Status (right, before ⚙) | While reading, an animated speech visualizer (Wave, Bars or Dot - choose in ⚙ → Visualizer); otherwise grey text: paused, ready, installing a voice |
| ⚙ | Opens/closes the **Echo settings** pane next to the chat (it scrolls on its own, the bar stays in place): in groups - **General**: Interface, Version and Check for updates; **Reading**: Voice, + Add voice, Speaker, Speed, Auto-read mode (Manual / Thinking / Final / All, see "When Echo reads" below), Result sound, Reading marker, English pronunciation, Path reading, Link reading, Announce links, Memory and Clear all; **Dictation** (Windows); **Navigation** (Windows): Navigation keys, Previous section, Play/pause, Next section, Start/stop, Mute, Key detection; **Extras**: Sounds, Visualizer, Color |
| Voice | **Auto** (detects the language of the reply) or a specific language and voice, for example "Polish: Bass"; the change applies immediately |
| Speaker | Appears under Voice when the chosen model has several speakers (for example Semaine: Obadiah, Poppy…) |
| + Add voice (under Voice) | Switches to the languages pane (the settings pane closes; reopen it with ⚙) |
| Speed (e.g. 1.0×) | Reading speed, 0.8× - 2.0×; the change applies immediately, even mid-sentence |
| Interface | Language of the bar, settings and Echo messages |
| ? | Opens this help |

### How Echo collects text

Every question you send starts fresh: Echo stops reading, clears the previous answer (the counter shows 0/0, the buttons are inactive) and waits for Claude's messages. Messages delivered to Claude while it works (notifications, system reminders, queued questions) do not clear the current answer. Each of Claude's messages is split into **sections** and added to the end of the reading queue; the counter grows as they arrive.

A section is one paragraph, heading, list item (nested ones too) or table row - each on its own, however short, so you can jump straight to the line you want. Paragraphs longer than about four lines are split between sentences into parts of similar length. Code blocks, link addresses and formatting are skipped. Subagent messages are not read.

### When Echo reads

| Mode | What happens |
|---|---|
| **All** | Every message from Claude is read as soon as it appears. If another one arrives while reading, Echo reads it after the current one - in order, without skipping. A quiet sound separates the messages |
| **Final** | While Claude works, nothing is read on its own, but the sections are collected and you can play them with ▶. When Claude finishes, Echo starts reading from the **first section of the final answer** - the text written after the last tool use, that is the summary with the results (with no tools: from section 1). Earlier sections stay: go back to them with ❮. An interrupted answer (for example when you stop Claude) is not read on its own |
| **Thinking** | Echo reads only what Claude writes **while working**: a message is read once a tool use follows it, so it is certain it is not the final answer. When Claude finishes, the final answer is not read: Echo plays the **result** sound (after finishing the message it is reading) and ▶ waits at the first section of the answer |
| **Manual** | Echo never reads on its own. ▶ reads from the current section to the end of the queue - at any time when there are sections, also while Claude is working. When Claude finishes, the **result** sound plays and ▶ waits at the first section of the final answer |

When you leave the chat Echo is reading in the Claude app - another chat, settings, Plugins, search - Echo **pauses** (with the end sound); ▶ in that chat resumes. Minimizing the app or switching to another program does not pause: Echo keeps reading in the background.

After a pause (⏸) new messages are only added to the queue; resume with ▶. The last answer is remembered separately for each chat (see "Answer memory" below).

### Dictation (Windows)

When you dictate in the Claude app (the microphone button), Echo **pauses reading at once**, without the end sound - otherwise dictation would pick up Echo's voice. The current section stays, so ▶ resumes it.

**Hold-to-talk key** (⚙ → **Dictation**: *Hold-to-talk key*, *Hold key*, *Send with key*, *Key detection*; off by default): hold the key (default **Right Ctrl**) to dictate, release it to stop - the text stays in the message box. **Record and send**: hold the send key (default **Right Shift**) when you release the dictation key - Echo waits for the dictated text and sends the message. You can press and let go of the send key while dictating (changing your mind); only its state at the release counts, and releasing both keys together (the send key up to 0.4 s earlier) also sends. Whatever is in the message box is sent, even if nothing new was dictated; an empty message is not.

- The key starts dictation only when the Claude app is in front and a chat with a message box is open (not in Plugins, settings or search). Once recording, you can switch to other windows - only releasing the key matters.
- **Key detection** → *Everywhere*: the key works in any program (a browser, an editor). Echo records in the Claude window in the background and the program you are in keeps the focus. The Claude window must be on screen with a chat open - it can be covered by other windows, but not minimized.
- A dictation key that types a character (e.g. `/` or `~`) still types it: a short tap gives the character back, and so does typing fast (`/e` without releasing `/`); only holding it starts dictation.
- A short tap never records. Another key (other than the send key) pressed before recording starts or within its first second (e.g. Ctrl+C) makes it a normal shortcut: nothing is recorded or sent.
- **Change** assigns a key (the dictation key or the send key): press it (Esc cancels). Letters, digits, Enter, Space, Esc, Tab and the Windows keys can't be used.
- Echo presses the app's own "Press and hold to record" button for you (no cursor movement), so you see the dictated text exactly as with the button.

### Sounds

Sounds mark the **start and end of reading**, not every section:

- **start** (rising tones) - Echo starts reading after silence,
- **end** (falling tones) - the queue is finished or reading was paused or stopped,
- **between messages** (a single, quieter tone) - only in All mode, when Echo moves on to Claude's next message,
- **result** (three rising tones) - Claude finished the work: in All and Final modes it plays instead of the start (or between-messages) sound right before the final answer; in Manual and Thinking modes it plays on its own (after the current reading) and ▶ waits at the answer. It does not play when you move between sections or when Claude was interrupted. Turn it off in ⚙ → **Result sound**: then the final answer starts with the usual start sound and reading ends with the end sound.

In ⚙, the **Sounds** list lets you choose a set: **Soft** (default), **Bell** or **Drop** - you hear a sample when you pick one - or **Off** to read without sounds. The files `sounds/<set>/start.wav`, `end.wav`, `between.wav` and `answer.wav` are in the plugin's data folder; the server creates missing ones itself, and you can replace them with your own.

### Visualizer

While reading, a small animation in the logo color appears in place of the status text and reacts to the **actual loudness of the speech** - pauses, stresses, sentence endings. In ⚙ → **Visualizer**: **Wave** (default; fades out smoothly at the edges), **Bars**, **Dot** (the most discreet) or **Off**, and next to it **Color**: the logo orange (default), white, blue, teal, green, lime, purple, pink, red or yellow.

Fine-tuning is in `hooks/config.ts`:

- `VISUAL_GAIN` - how strongly each effect reacts to loudness (above 1 amplifies, below 1 softens),
- `VISUAL_SIZE` - wave and bars: width in pixels, dot: maximum diameter,
- `VISUAL_FPS` - animation frames per second (at most 30 - the server measures loudness 30 times a second),
- `VISUAL_BAR_JITTER` - small, quick movements of the bars, so they keep moving even when the speech is loud,
- `VISUAL_COLORS` - the list of colors.

It costs almost nothing: the server computes the loudness envelope of a section once (about 20 ms), and the plugin sends one SVG image per section. The app plays the animation by itself, smoothly, without redrawing the bar frame by frame. In the terminal (no graphics) the status text "reading · language" is shown instead.

### Answer memory

Echo remembers **the last answer separately for each chat** (each conversation in the Claude Code history - in the app, the terminal and VS Code). When you come back to a chat, ▶ plays its last answer, not an answer from another chat. Each chat keeps one answer: a new question replaces the previous one.

Only the **text** of the answer is saved (a small JSON file per chat, in the `history/` folder of the plugin data), not the audio: sections are turned into speech on the fly, into temporary files deleted right after they are read.

In ⚙ → **Memory**:

- **7 / 30 / 90 days** - how long to keep a chat's answer after its last change (30 days by default). Older ones are deleted automatically: when the server starts and once a day. Come back to a project after 10-15 days and you can listen to what it was about; after that the answer is gone.
- **Off** - nothing is written to disk, and answers already saved are deleted right away. Echo remembers answers only until the speech server stops; after a restart every chat starts from scratch.
- **Clear all** - immediately deletes the remembered answers of all chats (from disk and memory) and stops reading.

Echo is for listening as you go, not for archiving conversations - that is why it keeps only the last answer and cleans up after itself.

When one chat is reading and Claude is answering in another, the other chat's answer is only saved (it does not interrupt the reading); listen to it with ▶ in that chat. Pressing ▶, ❮ ❯ or ⏹ in a chat switches Echo to that chat.

### Language and voice

In ⚙, the **Voice** list sets the language and voice Echo reads with:

- **Auto** - Echo detects the language of each reply and reads it with a voice for that language,
- **a specific language and voice** (for example "Polish: Bass") - everything is read with that voice, including text in another language.

The change applies immediately, even while reading.

**Default voice for Auto:** the voice you choose for a language is remembered. Choose, for example, "English: Ryan" and then go back to "Auto" - from now on Auto reads English replies with Ryan (and so on, separately for each language). Without such a choice Auto uses the first installed voice of the language. In the Voice and Speaker lists the default voice (and speaker) of a language is marked with ◉.

**A language with no voice:** when a reply is written in a script that no installed voice can read (Japanese, Chinese, Korean, Cyrillic, Greek, Arabic, Hebrew, Hindi, Thai, Georgian), Echo does not read it with a foreign voice - the bar shows "no voice: <language>". Once you install a voice in the **+** pane, the reply is read right away. A single foreign word in a sentence does not change the language of the whole text.

The **Interface** list changes the language of Echo itself (bar, settings, panes, messages, `/echo` command words): English (default), Polish, German, French, Italian, Spanish, Portuguese, Russian, Ukrainian, Japanese and Chinese. The choice is remembered for later sessions.

You set the language of Claude's replies in Claude Code itself (`"language"` in `settings.json`); Echo only reads what Claude writes.

### What Echo adds to Claude's instructions

Echo reads only the visible text of a reply (white), never Claude's thinking (grey, collapsible). So that nothing meant for you ends up in the thinking, Echo adds one short sentence to Claude's system instructions: everything meant for the user - including short updates between steps - must be plain text. It changes nothing else in how Claude behaves.

If a message still ends up in the thinking, the app shows it in the chat anyway. Echo recognises such a fragment: real thinking reaches plugins empty (encrypted), while a fragment visible in the chat has content. So Echo reads thinking blocks that have content (without code blocks, up to 1500 characters) like regular messages; in `reading.log` they are marked `thinking (live, read)`.

## Languages pane

A list of all languages in the Piper catalog: installed ones first, then alphabetically. On the right of each language row you can see how many voices it has (and how many of them are installed, for example "2/5 voices").

- **▸** - expands the language's voices: name, region, quality, size, number of speakers,
- **◉ / ○** (at the start of an installed voice's row, in line with the language arrow; voices that are not installed have a gap there) - ◉ marks the default voice of the language that Auto uses; clicking ○ makes that voice the default. For a model with several speakers every speaker has its own dot; the dot next to the model itself picks the remembered speaker or the first one,
- **Download ⤓** (next to a voice, on the right) - downloads that voice,
- **Remove ✕** - removes an installed voice,
- **Downloading …** - the voice is being downloaded (several download one after another),
- **▸ next to a voice** - a model with several speakers (for example Semaine: Obadiah, Poppy, Prudence, Spike) lists their names. The whole model is downloaded and removed at once, because all speakers are in one file.

Voices are downloaded one by one, not a whole language at once.

Auto detection recognises: Polish, English, German, French, Italian, Spanish, Portuguese, Czech, Dutch, Swedish, Russian, Ukrainian, Chinese and Japanese. Choose other languages manually.

## Echo commands

Type them in the message box. The words work in English and in the interface language:

| Command | What it does |
|---|---|
| `/echo` | Opens the languages pane |
| `/echo pause` | Pause |
| `/echo resume` | Reads the current section from its start |
| `/echo next` | Next section |
| `/echo prev` | Previous section |
| `/echo stop` | Stop |
| `/echo replay` | Reads the last answer again |
| `/echo languages` | Opens the languages pane |
| `/echo restart` | Restarts the speech server (if something gets stuck) |
| `/echo update` | Refreshes the marketplace and updates Echo to the latest version |
| `/echo help` | This help |

## Files

| Location | Contents |
|---|---|
| plugin folder: `hooks/` | The plugin: bar, panes, commands (TypeScript) |
| plugin folder: `server/` | Local speech server (Python, 127.0.0.1:59125) |
| plugin data folder: `venv/` | Python with Piper |
| plugin data folder: `voices/` | Downloaded voices |
| plugin data folder: `config.json` | Settings: language, speed, chosen voices |
| plugin data folder: `server.log` | Server log (errors) |
| plugin data folder: `history/` | The last answer of each chat (text, one file per chat), deleted after the time set in ⚙ → Memory |
| plugin data folder: `reading.log` | Reading log: new question (reset), each of Claude's messages and what happened to it, sections read, pauses, settings changes |

The plugin data folder is created by Claude Code (`CLAUDE_PLUGIN_DATA`); it is kept when the plugin is updated.

## Privacy

- The speech server listens only locally (`127.0.0.1`) and cannot be reached from the network. It also refuses requests sent by web pages in a browser.
- The internet is used only for installation: Piper from PyPI (first run) and the voice catalog and voices from Hugging Face (`rhasspy/piper-voices`).
- Japanese voices install a pronunciation module when they are installed (`pyopenjtalk-plus` from PyPI).

## Development

Code structure:

- `hooks/` - the plugin (TypeScript): `register.tsx` connects the events, `ui/` holds the bar and pane components, `locales/` the translations (every new text in all languages), `config.ts` the settings, `styles.ts` the shared look, `visualizer.ts` the SVG visualizer.
- `server/` - the speech server (Python, Piper): `main.py` and the `echo_tts/` package.
- `startup.json` - settings for a new installation.

English pronunciation works only with Polish voices so far. Want it in your language? [docs/english-pronunciation.md](docs/english-pronunciation.md) explains how it works and how to add a language - step by step, also for a coding agent.

During development the plugin loads from its folder through `CLAUDE_CODE_PLUGIN_DIRS` (with `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` changes load by themselves).

```
npm install
npm run check
```

## License

Echo code: MIT. Echo does not include Piper: [piper-tts](https://github.com/OHF-Voice/piper1-gpl) (GPL-3.0) is installed separately from PyPI on first run. Voices have their own licenses - check the voice card on Hugging Face before commercial use.
