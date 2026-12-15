"""Create the original Sony code pages from your OWN camera or firmware download.

clean_hdmi.py does not need these files. They are for people who want to inspect
the code or check the checksums in a58.py.

  py -3.11 make_pages.py --camera            read them from a connected SLT-A58
  py -3.11 make_pages.py --firmware FOLDER   cut them from extracted firmware

Reading the camera changes nothing on it. Every page must match its checksum, or
nothing is saved. The files go into the folder "pages". They are Sony's code:
keep them to yourself and do not publish them.
"""
import sys
from pathlib import Path

from a58 import PAGE_SIZE, PAGES, PatchError, original_page


def from_camera(camera, read):
    return {name: original_page(address, read(camera, address, PAGE_SIZE))
            for name, address, _, _, _ in PAGES}


def from_firmware(folder):
    result = {}
    for name, address, filename, offset, _ in PAGES:
        error = PatchError("%s not found in %s" % (filename, folder))
        for path in sorted(Path(folder).rglob(filename)):
            with path.open("rb") as file:
                file.seek(offset)
                data = file.read(PAGE_SIZE)
            try:
                result[name] = original_page(address, data)
                break
            except PatchError as problem:
                error = problem
        else:
            raise error
    return result


def save(pages, folder):
    folder.mkdir(exist_ok=True)
    for name, data in pages.items():
        path = folder / ("page_%s.bin" % name)
        path.write_bytes(data)
        print("  %s" % path)


def main():
    args = sys.argv[1:]
    target = Path(__file__).parent / "pages"
    try:
        if args == ["--camera"]:
            from camera import CameraError, connect, read_memory
            try:
                with connect() as camera:
                    pages = from_camera(camera, read_memory)
            except CameraError as error:
                print(error)
                return 1
        elif len(args) == 2 and args[0] == "--firmware":
            pages = from_firmware(args[1])
        else:
            print(__doc__)
            return 1
    except PatchError as error:
        print("Nothing saved: %s" % error)
        return 2
    print("All checksums match. Saved:")
    save(pages, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
