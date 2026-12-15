"""Clean, full-width HDMI for the Sony SLT-A58.

  py -3.11 clean_hdmi.py             turn clean HDMI on
  py -3.11 clean_hdmi.py --status    show the state, change nothing
  py -3.11 clean_hdmi.py --restore   turn it off again

Changes 10 bytes in the camera's memory. Nothing is written to flash or settings.
Taking the battery out for 10 seconds also undoes it.
"""
import sys

from a58 import EDITS, PatchError, change, check, count_patched


def run(camera, read, args):
    print("Checking the camera's memory:")
    try:
        check(camera, read)
    except PatchError as error:
        print("  %s" % error)
        print("Nothing was written.")
        return 2
    if "--status" not in args:
        try:
            change(camera, read, "--restore" not in args)
        except PatchError as error:
            print("Failed: %s" % error)
            return 3
    count = count_patched(camera, read)
    print("")
    print("Clean HDMI is " + ("OFF" if count == 0 else "ON" if count == len(EDITS) else "PARTLY ON"))
    if not args:
        print("Now unplug USB, turn the camera off and on, and connect HDMI.")
        print("Use 16:9 for a full-width picture. Menus are not visible on HDMI.")
    return 0


def main():
    args = sys.argv[1:]
    if len(args) > 1 or not set(args) <= {"--status", "--restore"}:
        print(__doc__)
        return 1
    from camera import CameraError, connect, read_memory
    try:
        with connect() as camera:
            return run(camera, read_memory, args)
    except CameraError as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
