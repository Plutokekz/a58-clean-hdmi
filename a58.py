"""What the patch changes, and how the camera's memory is checked. No USB code.

Sony's code is not included. Each 4 KiB memory page is identified by its SHA-256
checksum, taken from the official SLT-A58 firmware 1.01.
"""
import hashlib

PAGE_SIZE = 4096

# name, address in camera memory, firmware file, offset in that file, SHA-256
PAGES = [
    ("overlay", 0x83475000, "av-cam.bin", 0x34000,
     "6fe50d74973e7b0b5fc4552fe97adce4dd9ac009f128c0faf43ac54ac9dc2bb3"),
    ("layout1", 0x82a39000, "libObj.so", 0x30f000,
     "4f32288402066c1df1d3e2421a7cc67538d93d82010791f817ef88e4d8de761d"),
    ("layout2", 0x82a3e000, "libObj.so", 0x310000,
     "529082565c469be5b2ce6c2807da3fe75d3d06d69f2953228f5c9d4e3f6bf7e6"),
]

# address, original bytes, patched bytes
EDITS = [
    (0x83475ca8, bytes.fromhex("08d1"), bytes.fromhex("08e0")),  # overlays off on HDMI
    (0x82a39d68, bytes.fromhex("447e"), bytes.fromhex("0124")),  # 16:9 fills the screen
    (0x82a39dae, bytes.fromhex("847f"), bytes.fromhex("0124")),
    (0x82a3e9a4, bytes.fromhex("447e"), bytes.fromhex("0124")),
    (0x82a3e9ea, bytes.fromhex("847f"), bytes.fromhex("0124")),
]


class PatchError(Exception):
    """The camera's memory is not as expected, or a write failed."""


def original_page(address, data):
    """Return the page with our edits undone. Raise if it is not Sony's 1.01 code."""
    name, _, _, _, checksum = next(p for p in PAGES if p[1] == address)
    if len(data) != PAGE_SIZE:
        raise PatchError("page %s: incomplete read" % name)
    page = bytearray(data)
    for edit, original, patched in EDITS:
        offset = edit - address
        if 0 <= offset < PAGE_SIZE:
            if bytes(page[offset:offset + len(original)]) == patched:
                page[offset:offset + len(original)] = original
    if hashlib.sha256(page).hexdigest() != checksum:
        raise PatchError("page %s at 0x%08x is not the expected SLT-A58 code" % (name, address))
    return bytes(page)


def check(camera, read):
    """Verify every page before anything is written."""
    for name, address, _, _, _ in PAGES:
        original_page(address, read(camera, address, PAGE_SIZE))
        print("  page %s: OK" % name)


def count_patched(camera, read):
    return sum(read(camera, a, len(new)) == new for a, _, new in EDITS)


def change(camera, read, turn_on):
    """Write all edits, or undo the ones made here if a write fails."""
    done = []
    try:
        for address, original, patched in EDITS:
            want = patched if turn_on else original
            before = read(camera, address, len(want))
            if before == want:
                continue
            if before not in (original, patched):
                raise PatchError("0x%08x holds unexpected bytes" % address)
            done.append((address, before))
            camera.writeMemory(address, want)
            if read(camera, address, len(want)) != want:
                raise PatchError("0x%08x could not be written" % address)
    except Exception as error:
        failed = []
        for address, before in reversed(done):
            try:
                camera.writeMemory(address, before)
                if read(camera, address, len(before)) != before:
                    failed.append(address)
            except Exception:
                failed.append(address)
        if failed:
            raise PatchError("%s; undo FAILED, take the battery out for 10 seconds" % error) from error
        raise PatchError("%s; changes undone" % error) from error
