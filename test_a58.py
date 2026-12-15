"""Offline tests with made-up pages. No camera and no Sony files needed."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import a58
import clean_hdmi
import make_pages


def fake_pages():
    """Random-looking pages holding the original bytes at each edit."""
    pages = {}
    for number, (_, address, _, _, _) in enumerate(a58.PAGES):
        page = bytearray((i * 7 + number) & 0xff for i in range(a58.PAGE_SIZE))
        for edit, original, _ in a58.EDITS:
            if address <= edit < address + a58.PAGE_SIZE:
                page[edit - address:edit - address + len(original)] = original
        pages[address] = page
    return pages


class Camera:
    def __init__(self):
        self.pages = fake_pages()
        self.writes = []
        self.fail_at = -1

    def writeMemory(self, address, data):
        if len(self.writes) == self.fail_at:
            self.fail_at = -1
            raise RuntimeError("injected failure")
        self.writes.append((address, bytes(data)))
        self.pages[address & ~0xfff][address & 0xfff:(address & 0xfff) + len(data)] = data


def read(camera, address, size):
    return bytes(camera.pages[address & ~0xfff][address & 0xfff:(address & 0xfff) + size])


class Tests(unittest.TestCase):
    def setUp(self):
        fakes = fake_pages()
        table = [(n, a, f, o, hashlib.sha256(fakes[a]).hexdigest()) for n, a, f, o, _ in a58.PAGES]
        for module in (a58, make_pages):
            patcher = mock.patch.object(module, "PAGES", table)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.camera = Camera()
        self.original = {a: bytes(p) for a, p in self.camera.pages.items()}

    def now(self):
        return {a: bytes(p) for a, p in self.camera.pages.items()}

    def test_on_changes_ten_bytes_and_restore_undoes_them(self):
        self.assertEqual(0, clean_hdmi.run(self.camera, read, []))
        self.assertEqual(10, sum(len(d) for _, d in self.camera.writes))
        self.assertEqual(5, a58.count_patched(self.camera, read))
        self.assertEqual(0, clean_hdmi.run(self.camera, read, ["--restore"]))
        self.assertEqual(self.original, self.now())

    def test_status_never_writes(self):
        self.assertEqual(0, clean_hdmi.run(self.camera, read, ["--status"]))
        self.assertEqual([], self.camera.writes)

    def test_on_twice_writes_nothing_new(self):
        clean_hdmi.run(self.camera, read, [])
        self.camera.writes.clear()
        self.assertEqual(0, clean_hdmi.run(self.camera, read, []))
        self.assertEqual([], self.camera.writes)

    def test_any_other_code_is_refused(self):
        for address in self.original:
            camera = Camera()
            camera.pages[address][0x20] ^= 0xff
            self.assertEqual(2, clean_hdmi.run(camera, read, []))
            self.assertEqual([], camera.writes)

    def test_unexpected_bytes_at_an_edit_are_refused(self):
        address = a58.EDITS[0][0]
        self.camera.pages[address & ~0xfff][address & 0xfff] ^= 0xff
        self.assertEqual(2, clean_hdmi.run(self.camera, read, []))
        self.assertEqual([], self.camera.writes)

    def test_short_read_is_refused(self):
        self.assertEqual(2, clean_hdmi.run(self.camera, lambda c, a, s: read(c, a, s)[:-1], []))
        self.assertEqual([], self.camera.writes)

    def test_failed_write_is_undone(self):
        self.camera.fail_at = 2
        self.assertEqual(3, clean_hdmi.run(self.camera, read, []))
        self.assertEqual(self.original, self.now())

    def test_pages_from_patched_camera_are_original(self):
        clean_hdmi.run(self.camera, read, [])
        pages = make_pages.from_camera(self.camera, read)
        self.assertEqual(sorted(self.original.values()), sorted(pages.values()))

    def test_pages_from_firmware_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            images = {}
            for _, address, filename, offset, _ in a58.PAGES:
                image = images.setdefault(filename, bytearray())
                image.extend(bytes(max(0, offset + a58.PAGE_SIZE - len(image))))
                image[offset:offset + a58.PAGE_SIZE] = self.original[address]
            for filename, image in images.items():
                (Path(folder) / "sub").mkdir(exist_ok=True)
                (Path(folder) / "sub" / filename).write_bytes(image)
            self.assertEqual(3, len(make_pages.from_firmware(folder)))

    def test_missing_or_wrong_firmware_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(a58.PatchError):
                make_pages.from_firmware(folder)
            (Path(folder) / "av-cam.bin").write_bytes(bytes(0x40000))
            with self.assertRaises(a58.PatchError):
                make_pages.from_firmware(folder)


if __name__ == "__main__":
    unittest.main()
