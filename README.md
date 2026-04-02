# Same Name Render

Free Blender addon. Render output automatically matches your `.blend` filename.

No setup. No tokens. No templates. Just hit render.

## Problem

Blender names render output `0001-0308.mp4` by default. You rename it manually every time. When you render again — the old file gets overwritten.

## Solution

| Feature | What it does |
|---|---|
| **Auto Name from File** | `SC_02_03.blend` → `SC_02_03.mp4` |
| **Auto Increment Version** | `_v001`, `_v002`, `_v003`… — never overwrites previous renders |
| **Remove Frame Range** | Removes `0001-0308` from video filenames (single file output only) |
| **Subfolder** | Saves renders to a `/render` folder next to your `.blend` file |

## Before / After

```
BEFORE                              AFTER
SC_02_03.blend                      SC_02_03.blend
  └─ 0001-0308.mp4   (what?)         └─ render/
                                           ├─ SC_02_03_v001.mp4
                                           ├─ SC_02_03_v002.mp4
                                           └─ SC_02_03_v003.mp4
```

## Install

1. Download `same_name_render.py`
2. Blender → Edit → Preferences → Add-ons → Install
3. Select the file → enable the checkbox

Settings appear in **Output Properties → Same Name Render**.

## Compatibility

Blender 3.0+

Works with any render format: MP4, AVI, PNG, EXR, JPEG, TIFF, etc.

## License

MIT
