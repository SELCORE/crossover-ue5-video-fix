# crossover-ue5-video-fix

Unofficial fix for Unreal Engine 5 games whose in-game **mp4 videos never play** under CrossOver on macOS, which can soft-lock the game wherever progress waits for a video to finish.

> Not affiliated with or endorsed by CodeWeavers. This modifies a file inside your CrossOver.app — use at your own risk.

## Symptom

- In-game video content is missing: characters or scenes that are rendered as mp4 simply don't appear.
- The game stops progressing at that point: buttons don't respond and dialogue doesn't advance, because the game is waiting for the `MediaPlayer` "end reached" event that never comes.
- No crash, no error message.

Confirmed with **PUKEY GODDESS SHOT TRICK** (Steam, UE 5.8). It got stuck at the first drink scene, where the goddess character is a video. It should apply to any UE5 game that plays H.264 mp4 through the Electra media player.

## Cause

UE5's Electra player asks the Media Foundation H.264 decoder for **NV12** output and opens it as a D3D11-aware decoder.

1. CrossOver 26.3's `winegstreamer.dll` contains a macOS-only branch (it checks the host sysname against `Darwin`) that removes NV12 from the decoder's output types. Electra finds no NV12, releases the decoder, and the video never decodes. Only the audio track plays.
2. Simply re-enabling NV12 is not enough. Because the decoder advertises `MF_SA_D3D11_AWARE`, it then tries to allocate an NV12 D3D11 texture, which the Metal translation layer can't create. The result is a crash:
   `MTLTextureDescriptor has invalid pixelFormat (0)`
   (This is presumably why CrossOver disabled NV12 on macOS in the first place.)

## Fix

Three single-byte changes to `winegstreamer.dll`:

| Offset | Change | Effect |
|---|---|---|
| `0x2BAB2` | `75` → `EB` | Don't skip NV12 output on macOS |
| `0x33350` | `01` → `00` | Video decoder reports `MF_SA_D3D_AWARE = 0` |
| `0x33374` | `01` → `00` | Video decoder reports `MF_SA_D3D11_AWARE = 0` |

With D3D awareness off, Electra uses its software path and receives NV12 frames in system memory. Videos play and the game progresses normally.

## Requirements

- macOS, **CrossOver 26.3.0** (build 39832). The script verifies the DLL's SHA-256 and refuses to patch anything else.
- Python 3 (ships with the Xcode Command Line Tools).

## Usage

1. Quit CrossOver and every running Windows program.
2. Allow your terminal to modify apps: **System Settings → Privacy & Security → App Management**, then turn on Terminal (or iTerm, etc.).
3. Run the script:

```bash
python3 patch.py
```

The original DLL is backed up to `~/CrossOver-winegstreamer-backup/winegstreamer.dll.original` before anything is changed.

Check the current state:

```bash
python3 patch.py --check
```

Undo:

```bash
python3 patch.py --restore
```

If CrossOver lives somewhere other than `~/Applications` or `/Applications`, set the path first:

```bash
CROSSOVER_APP=/path/to/CrossOver.app python3 patch.py
```

## Caveats

- **Breaks CrossOver.app's code signature.** `codesign --verify` will report "a sealed resource is missing or invalid". In testing, an already-installed CrossOver kept working. If macOS ever refuses to open it as "damaged", run `--restore`.
- **Applies to every bottle.** Other games that relied on D3D11-accelerated video decoding will decode in software instead. This is usually fine, but it uses more CPU.
- **CrossOver updates overwrite the DLL.** Re-run the script after updating. If the bytes differ in the new version, the script refuses to patch.
- The proper fix belongs in CrossOver itself: the decoder should offer NV12 in system memory on macOS instead of dropping it. Please report it to CodeWeavers if this affects you.

## License

MIT. Covers the script and documentation only. No CrossOver or Wine binaries are distributed here.
