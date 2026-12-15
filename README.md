# Clean HDMI for the Sony SLT-A58

This script gives the SLT-A58 a clean HDMI picture. You can then use the camera as a webcam with a capture card.

- The HDMI picture shows no text, icons, or focus squares.
- In 16:9, the picture has no black borders and fills 1920x1080.

![HDMI picture before and after running the script](demo.gif)

This recording is shorter than the real procedure. The borders go away when you disconnect the USB cable. The text and icons go away after you turn the camera off and on. Keep the battery in the camera.

The script changes only the memory (RAM) of the camera. It does not install software on the camera. If you remove the battery, the change goes away.

> **Use this script at your own risk.** It is an unofficial tool that uses the service mode of the camera. The author tested it on one SLT-A58 with firmware 1.01, and it worked.
>
> AI tools helped with the research, code, tests, and documents. AI tools can make mistakes. [RESEARCH.md](RESEARCH.md) gives the research history and the failed candidates.

## What you need

- A Sony SLT-A58 with a charged battery
- A Windows PC
- A USB data cable (some USB cables can only charge)
- An HDMI capture card or an HDMI screen
- All the files in this folder

## Setup

Do this setup one time.

### 1. Install Python

1. Download Python 3.11 from [python.org](https://www.python.org/downloads/windows/).
2. Install Python. Keep the "py launcher" option selected.
3. Open PowerShell and make sure that this command shows the version:

```powershell
py -3.11 --version
```

### 2. Install the Python packages

Open PowerShell in this folder. Run this command:

```powershell
py -3.11 -m pip install -r requirements.txt
```

### 3. Install the USB driver for normal mode

Windows uses the camera as a USB drive. The script must have direct USB access, so you must replace the Windows driver.

You must install the driver two times. In service mode, Windows sees the camera as a second device.

> **Caution:** Make sure that you select the camera in Zadig. If you replace the driver of a keyboard, mouse, or disk, that device stops working.

1. In the camera menu, set **USB Connection** to **Mass Storage**.
2. Turn on the camera.
3. Connect the camera to the PC with the USB cable.
4. Download [Zadig](https://zadig.akeo.ie/) and start it.
5. Select **Options > List All Devices**.
6. Select the camera in the list.
7. Make sure that the USB ID starts with `054C`. This is the ID of Sony.
8. Select **libusb-win32** to the right of the green arrow. Do not select WinUSB or libusbK.
9. Click **Replace Driver**. Wait until Zadig is done.

### 4. Install the USB driver for service mode

1. Open PowerShell in this folder. Run this command. It does not change the camera memory:

   ```powershell
   py -3.11 clean_hdmi.py --status
   ```

2. Wait for the `Timed out` message. This message is usual the first time, because the second device does not have a driver.
3. Keep the camera connected.
4. In Zadig, select the new Sony device. Its USB ID is `054C 02A9` or `054C 0336`.
5. Select **libusb-win32** again.
6. Click **Install Driver** or **Replace Driver**.
7. Run the command from step 1 again. Make sure that the output ends with these lines:

   ```text
   Clean HDMI is OFF
   Left service mode.
   ```

Windows keeps the two drivers. You do not have to do this setup again on this PC.

## Use

| Task | Command |
| --- | --- |
| Turn on clean HDMI | `py -3.11 clean_hdmi.py` |
| Show the status and change nothing | `py -3.11 clean_hdmi.py --status` |
| Turn off clean HDMI | `py -3.11 clean_hdmi.py --restore` |

After you turn on clean HDMI, do these steps:

1. Disconnect the USB cable.
2. Turn the camera off and on. Do not remove the battery.
3. Connect the HDMI cable. The text and icons can show for a moment.
4. Set the camera to 16:9 to get a full-width picture.

Clean HDMI stays on when you turn off the camera. If you remove the battery or it becomes empty, run the command again.

The camera menus also do not show on HDMI. The LCD is off while HDMI is connected. To change the camera settings, disconnect the HDMI cable.

## Problems

| Message or problem | Solution |
| --- | --- |
| `No module named 'usb'` or `'Cryptodome'` | Do setup step 2 again. |
| `NoBackendError` or `No backend available` | The libusb-win32 driver is missing. Do setup step 3 again. |
| `No Sony camera found` | Make sure that the camera is on. Make sure that the USB cable can send data. Set USB Connection to Mass Storage. Then do setup step 3 again. |
| `Timed out` | Keep the camera connected and do setup step 4. |
| `is not the expected SLT-A58 code` | The script wrote nothing. Remove the battery for 10 seconds and try again. If the message shows again, the script does not support this camera or firmware. |
| The status is ON, but text and icons still show | Disconnect the USB cable. Turn the camera off and on. Then connect HDMI again. |
| The picture still has black borders | Set the camera to 16:9. |
| The camera does not respond | Disconnect the USB cable. Remove the battery for 10 seconds. |

## Use the camera as a USB drive again

With the libusb-win32 driver, Windows does not show the camera as a drive. You can use a card reader, or you can remove the driver:

1. Connect the camera in Mass Storage mode.
2. Open **Device Manager**.
3. Find the camera below **libusb-win32 devices**.
4. Right-click the camera and select **Uninstall device**.
5. Select the option to delete the driver software.
6. Disconnect the camera and connect it again.

## Supported cameras

The script supports only the SLT-A58. The author tested firmware 1.01. The applicable parts of firmware 1.0 are identical, so firmware 1.0 should also work, but nobody tested it. Other camera models need a different patch.

Before the script writes data, it compares the camera memory with checksums of the original Sony code. If they are different, the script stops.

## Make the original code pages

This section is for developers. You do not need these files to use the script.

This folder does not contain Sony firmware. The file `a58.py` contains only SHA-256 checksums and the few bytes that the script changes. If you have the camera, you can make the original pages from the camera or from the Sony firmware update.

> **Caution:** Do not publish the files in the `pages` folder. They contain Sony code. The `.gitignore` file keeps them out of Git.

To read the pages from your camera, run this command. It does not change the camera memory:

```powershell
py -3.11 make_pages.py --camera
```

To get the pages from the firmware update, do these steps:

1. Download `Update_SLTA58V101.exe` (version 1.01) from the Sony support site.
2. Extract the file with [fwtool.py](https://github.com/ma1co/fwtool.py). This update file needs the changes in [pull request 57](https://github.com/ma1co/fwtool.py/pull/57).
3. Run this command with the path of the extracted folder. The script finds `av-cam.bin` and `libObj.so` in that folder:

```powershell
py -3.11 make_pages.py --firmware C:\path\to\extracted
```

The script examines each page. If a checksum is different, the script saves nothing. If all checksums are correct, it saves the files in the `pages` folder.

To run the offline tests, use `py -3.11 -m unittest test_a58`.

## How it works

| Change | Location | Result |
| --- | --- | --- |
| 2 bytes | `av-cam.bin`, display driver | The camera does not turn on the overlay layer for HDMI. The LCD and the viewfinder do not change. |
| 8 bytes | `libObj.so`, layout lookup | In 16:9, the camera uses the automatic full-size layout. The original layout has a fixed size with borders. |

## Disclaimer

This is an unofficial project. It is not affiliated with, endorsed by, or supported by Sony. Sony and α are trademarks of Sony Group Corporation.

## Credits

The USB code is from [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) by ma1co (MIT, see `pmca/LICENSE.txt`). This folder contains only the necessary parts, without changes.
