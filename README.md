![Meter Reader](docs/images/icon.png)

# Meter Reader · 0.2.1

[Deutsch](README.de.md) · [Installation](INSTALL.md#english) · [User guide](GUIDE.md) · [Security](SECURITY.md#english)

Meter Reader reads an **Ernst Heitland M100 water meter** from photos in Home Assistant. It marks the detected digits and pointers on the image so you can compare the reading with the physical meter. Image processing runs locally in Home Assistant. The camera supplies snapshots and lighting.

**Recognition is experimental.** Check readings regularly, especially after moving the camera. Do not use these readings for billing, leak protection or automatic shutoff.

![Meter Reader device page showing the water total, usage and controls with example readings](docs/images/device-en.png)

## What you need

- Home Assistant **2026.12.3 or later**, administrator access and a browser that can open a second tab.
- An M100 with five black number wheels and four red pointers. [Suggest a different meter](CONTRIBUTING.md#english).
- A fixed camera registered in Home Assistant that delivers a fresh, upright **640 × 480 JPEG up to 2 MiB** on request. The entire dial must be visible and evenly lit. Use one camera per meter.

You can keep compatible camera firmware. If you need a snapshot camera, see the [ESPHome migration guide](MIGRATION.md#english). Meter Reader needs no separate computer, MQTT broker or cloud service. Home Assistant includes Pillow and may download NumPy during installation.

## Set up the meter

1. Back up Home Assistant, [install the integration](INSTALL.md#english) and restart. Open **Settings → Devices & services → Add integration → Meter Reader**.
2. Select the camera and profile. Leave the setup dialog open. If the calibration wizard does not open automatically, use the button in step 2.
3. Take a reference photo, mark the five wheel centres and four pointer pivots, and verify the result. **Only then use about one litre of water.** Take a second photo, compare it with the physical meter and select **Set meter reading** within 15 minutes of the first photo.
4. Return to the first tab. Check the starting value, schedule and usage sensors, then confirm. New meters default to automatic readings every five minutes. You can choose any whole number of minutes from 1 to 1440.

![Calibration wizard with the five wheels and four pointer pivots marked on a synthetic meter](docs/images/calibration-en.png)

## Understand the first reading

The second photo sets the starting value. For example, 333.3635 m³ becomes 333.363 m³. Water used between the two photos is excluded. Press **Read now** or wait one interval. A reading of 333.364 m³ gives **1 L** of usage. An unchanged whole-litre reading gives **0 L**.

For the Energy dashboard, choose only **Total water meter reading** as the water source for this meter. Separate sensors show usage this hour, today, yesterday, this week, this month and this year.

Use **Visit** on the device or **Configure → Calibration wizard** to recalibrate without changing the total. Under **Configure**, you can change the camera, schedule, image retention and usage sensors, run a test or correct the last reading. [Read about gaps, corrections and diagnostics](GUIDE.md).

## Data and privacy

A measurement requests up to three images. A change in the reading requires two distinct photos that agree to the whole litre. Meter Reader checks for repeated images and keeps the original and annotated images in memory for up to 15 minutes. Opening an image does not trigger a capture.

Calibration, the confirmed total, usage figures and the latest observation time survive restarts. Home Assistant may also record sensor history. Meter Reader does not upload images or restrict other applications’ access to the camera. [Storage and permissions](SECURITY.md#english) · [Changes](CHANGELOG.md)
