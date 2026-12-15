# SLT-A58 clean HDMI: research notes

Updated: 2026-12-15

## AI assistance notice

AI tools helped with the research, code, tests, and documents.
AI tools can make mistakes.
A human must check the code and the test evidence.
Do not treat an AI statement as proof that a change is safe.

The packaged script has passed offline tests.
The author also tested it on one SLT-A58 with firmware 1.01, and it worked.
This repository does not include a capture or log of that test.

## Goal

The goal is a 1920x1080 HDMI picture without text, icons, or a focus square.
Autofocus, exposure, and other camera functions must keep working.
The change must stay in RAM.
Do not change the camera's flash memory.

## Safety rules

- Keep a private backup of your camera unchanged.
- Do not write flash memory.
- Check the live code pages before each write.
- Stop if a page has unexpected data.
- Restore the original bytes after each experiment.
- Remove the battery for 10 seconds if the camera stops responding.
- Do not confuse a RAM restore with recovery from a bad flash.

A normal standby can keep RAM changes.
A battery pull for 10 seconds removes them.
A bad flash recovery procedure does not exist yet.

## How the work progressed

### 1. Reference data

The official 1.01 firmware and a private backup of the author's own camera served as references.
The relevant files in both were identical.
These references made it possible to check every later change against the stock code.
They did not provide a tested recovery procedure.

### 2. Static display analysis

`libObj.so` contained the layout and OSD-area logic.
The stock HDMI captures matched fixed layouts with borders.
Layout 1 calculated a full 1920x1080 output for 16:9.
Four 2-byte edits selected that layout instead of the fixed layouts.

The first overlay research followed the OSD-area records.
Each record had a line-output flag and a panel flag.
Later work followed overlay enable requests in `av-cam.bin`.
A separate layout command sent only values 0 and 1 in the traced path.
No "no overlays" layout value was found there.

### 3. The live RAM test loop

PMCA service mode gave access to the running camera's memory.
A read-only check found the expected stock code pages in RAM.
Development scripts could then change a few bytes and restore them without flash writes.

The full-width layout edit worked on the physical camera.
The 16:9 picture changed from 1440x810 with borders to full 1920x1080.
This was the first confirmed display improvement.

### 4. Failed overlay candidates

The first 35-byte package combined the layout edits with an OSD-area edit.
The layout improved, but the text and AF square stayed on HDMI.

A later candidate changed four 2-byte sites in `av-cam.bin`.
All four writes and readbacks succeeded.
The edits stayed active after mode-dial changes, a photo, and HDMI reconnects.
The visible output still did not change.
`NO CARD`, the AF square, and exposure information stayed visible.

That candidate was not sufficient.
A failed test does not prove that other edits will work.
The failed candidate is not part of this package.

### 5. The edits in this package

The failed candidate edited four sites that selected the line-only overlay state.
This package uses one branch edit at a different address in `av-cam.bin`.
The stock bytes and the page checksum match the official driver.
This repository does not include the development history for this edit.

| Purpose | Firmware file and offset | RAM address | Stock | Patched |
| --- | --- | --- | --- | --- |
| HDMI overlay path | `av-cam.bin` `0x34ca8` | `0x83475ca8` | `08 d1` | `08 e0` |
| 16:9 layout | `libObj.so` `0x30fd68` | `0x82a39d68` | `44 7e` | `01 24` |
| 16:9 layout | `libObj.so` `0x30fdae` | `0x82a39dae` | `84 7f` | `01 24` |
| 16:9 layout | `libObj.so` `0x3109a4` | `0x82a3e9a4` | `44 7e` | `01 24` |
| 16:9 layout | `libObj.so` `0x3109ea` | `0x82a3e9ea` | `84 7f` | `01 24` |

The overlay edit is not one of the four edits in the failed candidate.
Together, the edits removed the overlays and black bars on the author's camera.

## Package safeguards

The package contains no Sony firmware.
It contains SHA-256 checksums for the required stock pages.

`make_pages.py` can create the pages from the owner's camera or firmware files.
Do not publish the generated pages.
They contain Sony's code.

Before a write, `a58.py` checks each complete 4 KiB page.
It accepts stock bytes or the expected patched bytes at the edit sites.
It rejects unrelated changes.
`clean_hdmi.py` checks readbacks and tries to undo its own writes after a failure.
A rollback is best effort, not a guarantee.

The offline tests cover page checks, apply, restore, repeated apply, short reads, bad pages, and failed writes.
They do not test the physical HDMI result.

## Disclaimer

This is an unofficial project.
It is not affiliated with, endorsed by, or supported by Sony.
Sony and α are trademarks of Sony Group Corporation.
