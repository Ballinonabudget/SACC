# Muting Gemini's clips — open for Nitty to revisit

Status: **on by default, still open.** Merged 2026-12-15 so SACC stops paying Gemini for audio,
but Nitty has questions about it. Nothing here is final.

## What's in place
- Proxies sent to Gemini/Vertex are muted: `compress_jordans.py` and `sacc_poc/transcode.py`.
  The store-finding scan (`venue_anchor.py`) was already muted before this.
- Gemini's prompt no longer asks it to listen (`gemini_pipeline.py`).
- Spoken prices come back for free: `local_spoken_price.py` runs Whisper on this Mac on the
  original clip and fills `price_audio` (lowest price said) + `spoken_prices` with seconds.

## How to switch
| Want | Set |
|---|---|
| Send sound to Gemini again | `PROXY_KEEP_AUDIO=1` |
| Turn off the local spoken-price step | `SACC_LOCAL_SPOKEN_PRICES=0` |

Both can be on at once (Gemini hears it, and local Whisper only runs when Gemini found no spoken price).

## What audio was used for (checked 2026-12-14)
1. `price_audio` — spoken price; backup for the hash-wall discount when no tag is readable
   (`kicksdb_enricher.py`). **Replaced by the local step.**
2. `loc_audio` — store from what Nitty says ("filming at Millenia today"). **Retired in v2.1
   (2026-05-15)**; store now comes from GPS / the venue scan. Old rows keep their text.
3. Stage 0 "is someone talking?" check — local webrtcvad. **Unaffected.**

## Open questions (Nitty)
- Did Gemini use sound for anything not written in the prompt (e.g. box-opening sounds helping
  `drop_events` timing, or hearing the shoe name to pick the right model)? Test: run the same
  10 clips with `PROXY_KEEP_AUDIO=1` and without, and compare the JSONs.
- Is the money saved worth it? Compare Gemini bills for a muted batch vs. a batch with sound.
- Should `loc_audio` come back, from the local transcript instead of Gemini?
- Should the local transcript of raw clips be kept beyond prices (searchable in SACC)?
  It must stay in SACC — the wiki holds finished videos only.
