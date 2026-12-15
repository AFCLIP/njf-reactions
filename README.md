# NJF reactions

Short Nick Fuentes reaction clips ready to post as replies: "shut the fuck up", "who cares", "you fucking idiot", "are you insane" and more.

- **Browse them all in [`index.html`](index.html):** download the pack (Code > Download ZIP, or `git clone`), unzip, and double-click `index.html`. Search what he says or a mood ("idiot", "who cares", "wtf"), filter by tag, hover to preview, click to play with sound, and download or copy the line.
- **Every clip is in [`clips/`](clips/).** Click one, then use the download button.
- **[`index.md`](index.md)** lists them all with the exact words, the length, a mood tag and the source post.
- **[`sheet.jpg`](sheet.jpg)** is a contact sheet of the whole pack.

Tags: `shut-up`, `dismiss`, `insult`, `disbelief`, `sarcasm`, `told-you`. A name ending in `-v-cap` is a vertical 9:16 version with his words captioned.

The clips come from @asukagrypr's posts of the show and keep the original framing, with no logo card. New ones get added over time; `git pull` (or download again) to get them.

## For the maintainer

`react.py` builds the pack. It needs the word-timed clip library from the main AF Clipping project (`njfedit/library/`), so it only runs there:

    python -P njfreact/react.py pull <words>      find a clip in the pack
    python -P njfreact/react.py find <phrase>     search every clip in the library
    python -P njfreact/react.py cut <n> <name> --tags <tag>
    python -P njfreact/react.py index             rebuild index.md and sheet.jpg
    python -P njfreact/page.py                    rebuild index.html (lists only committed clips)

`reactions.json` records where each clip came from (post id, start and end in seconds).
