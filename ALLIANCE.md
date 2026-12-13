# Who does what: SACC, Nitty's Wiki, Rough Cut, Outlet Plug

Proposed 2026-12-13 by claude at Nitty's request. **Status: approved by Nitty 2026-12-13.**
Copy this file into each app's repo (with Nitty's OK per repo), so every agent works from the same rules.

## The one-sentence split

| App | Owns the question | Works on | Engine |
|---|---|---|---|
| **SACC** | **What shoe is on screen, and where?** | Raw footage, B-roll, photos (Takeout) | Visual AI (YOLO locally, Gemini/Vertex paid) |
| **Nitty's Wiki** | **What did Nitty say, when, and in which video?** | Finished videos (exports, YouTube) | Whisper on this Mac (free) |
| **Outlet Plug** | **What are the facts about this shoe in the market?** | Style codes, release dates, retail, outlet sightings | KicksDB + its own sightings |
| **Rough Cut** | **Make the next video.** | The edit in progress | Reads all three, writes final transcripts into the wiki |

Short version: **SACC = seen. Wiki = said. Outlet Plug = facts. Rough Cut = makes.**
They overlap in *subjects* (shoes, stores, prices), never in *work*. Each subject has one owner.

## Rules

1. **One engine per sense.** Turning audio into text is the wiki's job (free, local Whisper).
   Recognizing a shoe in a picture is SACC's job. Neither app pays an API to do the other's job.
2. **One owner per fact.** Others link to it by key; nobody keeps a second copy.
3. **Raw vs finished.** SACC indexes raw clips and photos. The wiki indexes finished videos.
   A file lives in exactly one index.
4. **Build separately, search together.** Each app keeps its own database and gets
   deep at its own job. They combine through shared keys and one search layer (below),
   not by merging databases now.
5. **Source on every number.** "Seen on shelf" (SACC), "said on camera" (wiki) and
   "retail/release" (Outlet Plug) are shown side by side, never added into one count.

## Overlap found (2026-12-13) and the fix

| Overlap | Today | Fix |
|---|---|---|
| **SACC pays Gemini to listen to audio.** `gemini_pipeline.py` sends clips with sound and asks for `price_audio` and `loc_audio` ("transcribe exactly"). | Paid audio tokens on every clip | Send Gemini **muted** proxies (visual only, cheaper). Spoken prices and place names come from Whisper, run free on this Mac by the wiki's transcriber. |
| **Two shoe tables.** SACC `shoes` (by SKU) and the wiki `shoes` (by name). | Both mostly empty, so no conflict yet | **One shoe registry, owned by SACC**, keyed by style code: SKU, model, colorway. Facts (retail, release) are filled from **Outlet Plug/KicksDB**. The wiki adds only **nicknames** ("Green Screens", "True Blues") and links by style code. |
| **Two store lists.** SACC location codes vs the wiki's 6-store starter list. | Small | **SACC owns the place registry** (codes, branches, defunct stores). The wiki maps Final Cut event names and spoken store names to SACC codes. |
| **Prices in both.** SACC: shelf/tag prices in clips. Wiki: prices said in finals. | Different sources | Keep both, labelled. Comparing them is a feature ("said $110, shelf was $89"). |
| **Backcatalog vs wiki.** Backcatalog was planned to transcribe the back catalog; the wiki now does it from finals. | Two plans for one job | **Decision for Nitty:** retire Backcatalog's transcript job, or keep it only as the YouTube-list importer. |

No overlap: SACC's local triage (YOLO + speech detection) and visual shoe ID; the wiki's
Final Cut export-record reading, transcripts and search.

## Shared keys (how the apps fuse)

| Key | Example | Owner | Used by |
|---|---|---|---|
| **Shoe** = style code | `DN3707-160` + name | SACC registry, facts from Outlet Plug | all |
| **Place** = SACC location code | `NCS-LOOP`, `NIKE-VNL` | SACC | wiki (visits), Outlet Plug (sightings) |
| **Shoot** = Final Cut library + event | `1 Jan 2026 / Nike Clearance Store Loop` | Final Cut (read-only) | SACC (raw clips of that shoot), wiki (finals exported from it) |
| **Video** = YouTube ID | `dQw4w9WgXcQ` (local id until matched) | wiki | Rough Cut, Outlet Plug |
| **Moment** = video + seconds | `video @ 6:57` | wiki (said) / SACC (seen) | search, Rough Cut |

**The shoot is the bridge.** Raw clips come into one Final Cut event (SACC knows the
clips), and the event's projects are exported into finals (the wiki reads Final Cut's
export records). So: a final → its event → every raw clip from that trip, and back.

## Combined search (later, one box)

Typing "Jordan 13 Obsidian B-grade" returns one page with:
- **Said:** every moment Nitty said it, with quote, price said and video (wiki)
- **Seen:** every clip or photo where the shoe is on screen, with shelf price and store (SACC)
- **Facts:** style code, retail, release date, outlet sightings (Outlet Plug)
- **Shoot:** for each video, the event and all its raw footage, even clips the AI missed

Build it as a thin layer that asks each app's API and joins on the keys above. It can
live in the control panel. No app gives up its own database.

## Stats: who counts what

| Stat | Owner |
|---|---|
| Videos and hours per month, library, year; Shorts vs long; upload streaks | Wiki |
| Store **visits that became videos** (Final Cut events), first/last visit | Wiki, using SACC place codes |
| Shoes talked about, times said, prices said, catchphrases | Wiki |
| Shoes **seen** (clips per shoe), shelf prices, hash walls, B-grades on screen | SACC |
| Footage per shoot, per store, per camera | SACC |
| Release dates, retail, time from release to outlet | Outlet Plug |

## Rough Cut and Outlet Plug

- **Rough Cut writes:** after each export, the final transcript (`WikiArchive.swift`) into the
  wiki. That's the only way new videos enter the wiki going forward.
- **Rough Cut reads:** "find B-roll of Jordan 13 Obsidian" → SACC clips; "what did I say
  about it before, and what was the price" → wiki; "when did it release, retail" → Outlet Plug.
- **Outlet Plug reads:** wiki mentions and SACC sightings per style code ("Nitty found it
  at the Loop for $89, 4 months after release").

## Worked example: "every B-grade I've found at the outlets"

1. Wiki: search "B grade" → every moment said, with video, store (event), date and price said.
   Sort by price or by date.
2. SACC: B-grade tag → clips and photos showing B-grade stickers, even where it wasn't said.
3. Shoot bridge: for each wiki hit, open the event's raw clips and scrub near that moment
   for footage that was never tagged.
4. Rough Cut: pulls the list, the clips and the quotes into a new edit.

## Next steps (in order)

1. Nitty approves or edits this file.
2. SACC: mute audio in Gemini calls; read spoken prices from the wiki's transcriber instead.
3. Agree on the place codes: SACC shares its location list; the wiki maps events to it.
4. Shoe registry by style code in SACC; the wiki sends nicknames.
5. Wiki exposes a small read API (already: `/api/search`, `/api/shoe`, `/api/video`);
   SACC exposes the same for clips. Then build the one search box.
