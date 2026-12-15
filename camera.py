"""Connect to the camera in Sony's service mode, using the bundled pmca library."""
import contextlib
import time

from pmca.usb import MscDevice
from pmca.usb.driver.generic.libusb import MscContext, VendorSpecificContext
from pmca.usb.sony import (
    SONY_ID_VENDOR, SonySenserAuthDevice, SonySenserCamera, SonySenserDevice,
    isSonyMscCamera, isSonyMscUpdaterCamera, isSonySenserCamera,
)


class CameraError(Exception):
    """The camera could not be reached."""


def _find_service_mode():
    context = VendorSpecificContext()
    for device in context.listDevices(SONY_ID_VENDOR):
        if isSonySenserCamera(device):
            return context.openDevice(device)
    return None


def _find_mass_storage():
    context = MscContext()
    for device in context.listDevices(SONY_ID_VENDOR):
        if isSonyMscUpdaterCamera(device):
            continue
        driver = context.openDevice(device)
        try:
            if isSonyMscCamera(MscDevice(driver).getDeviceInfo()):
                return driver
        except Exception:
            continue
    return None


def _open():
    driver = _find_service_mode()
    if driver is not None:
        return driver
    storage = _find_mass_storage()
    if storage is None:
        raise CameraError("No Sony camera found. Is it on, in Mass Storage mode, and using the "
                          "libusb-win32 driver? See README.md, setup step 3.")
    print("Switching the camera to service mode...")
    switch = SonySenserAuthDevice(storage)
    switch.start()
    switch.authenticate()
    for _ in range(20):
        time.sleep(0.5)
        try:
            driver = _find_service_mode()
        except Exception:
            driver = None
        if driver is not None:
            return driver
    raise CameraError("Timed out waiting for service mode. On first use, install the second "
                      "driver now: README.md, setup step 4.")


def read_memory(camera, address, size):
    # The camera never answers the extra USB read that a multiple of 512 causes.
    request = size if size % 512 else size + 8
    return (camera.readMemory(address, request) or b"")[:size]


@contextlib.contextmanager
def connect():
    driver = _open()
    session = SonySenserAuthDevice(driver)
    session.start()
    session.authenticate()
    try:
        yield SonySenserCamera(SonySenserDevice(driver))
    finally:
        session.stop()
        print("Left service mode.")
