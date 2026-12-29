# Set up and verify Meter Reader

[Deutsch](GUIDE.de.md) · [Installation](INSTALL.md#english) · [Security](SECURITY.md#english)

## Calibrate the meter in Home Assistant

**Take the reference photo first. Then use about one litre of water and take the second photo.** Plan for normal water use within 15 minutes, for example by filling a watering can. Only water that passes through the meter between the two photos counts towards the check.

Sign in as an administrator. Go to **Settings → Devices & services → Add integration → Meter Reader** and choose a name, camera and meter profile. To recalibrate an existing meter, select **Configure → Calibration wizard** on its integration entry.

During setup, Home Assistant opens the wizard in a new tab or window after you select the camera. If your browser blocks it, use the button in step 2 of 4 of the Home Assistant setup dialog. For recalibration, open the link in the dialog. **Keep the original dialog open until you have finished working in the wizard.** The wizard is available only during setup or recalibration. If you close the dialog too soon, start again from the integration.

Only one calibration can run per meter. HA dialogs expire after 15 minutes of inactivity. With **Visit** the timer starts at the reference photo. You have 15 minutes from that photo during setup. Recalibration follows the configured image lifetime of 1–15 minutes.

![Marked number wheels and pointer pivots during initial setup](docs/images/calibration-en.png)

1. **Take a reference photo.** Close live camera views and pause other capture schedules for the same camera. Select **Capture reference** to request a single photo. Meter Reader pauses manual and scheduled readings for this entry during the session, which lasts up to 15 minutes.
2. **Mark the wheels and pointers.** Mark the centres of wheels Z1–Z5 from left to right. Then mark the pointer pivots from top right to bottom left in descending order of scale, starting with 100 L and continuing with 10 L, 1 L and 0.1 L. Drag a circle or its label to move it. Use the arrow keys for fine adjustments. To replace a point, select it, press **Delete point** or the **Delete** key and click its new position. When you recalibrate, the wizard loads your previous points. The M100 template assumes a dial radius of about 50 pixels in a 640 × 480 image.
3. **Check the first result.** Compare the annotated image with the original. Confirm only if the digits and pointer directions match. Editing a point runs the analysis again on the same photo.
4. **Check the second photo.** After using about one litre of water, select **Capture second image**. Check the image and confirm the reading. The wizard discards fractions of a litre from each reading before subtracting them. If the smallest pointer is close to a boundary, the reader may omit the last decimal place.
5. **Compare the second result with the photo and the physical meter.** If the reading is correct, tick the second box. During setup, select **Set meter reading**. When recalibrating, select **Save calibration** to update the marked positions only. If you move a point, repeat the second check.
6. **Return to the first tab.** For example, a verified reading of 333.3635 m³ becomes 333.363 m³. Review **Read automatically** and the interval of 1–1440 whole minutes. New meters default to automatic readings every five minutes. Choose the usage sensors and confirm the summary in step 4.

### Why is the second checkbox disabled?

The whole-litre reading must increase by a plausible amount. For a reference of 333.3714 m³, the next whole-litre mark is 333.372 m³. At 333.3719 m³, only the tenths of a litre have changed. Once the meter reaches the displayed mark, press **Capture second image** again. The original photo and points remain available during the session.

The wizard also blocks saving if the camera returns an identical JPEG, if the reading decreases or jumps unexpectedly, or if the whole-litre reading is uncertain. Check the camera for stale images and confirm that the marks are in the right places. Near a graduation mark, the smallest pointer may be too close to call. If the uncertainty crosses a whole-litre boundary near 0 or 10, the reader rejects the entire reading. Try again after using a little water.

## From the first reading to the Energy dashboard

**When does usage appear?** The total appears as soon as setup finishes. The second photo supplies the starting value. The difference between the two calibration photos is for verification only. The next accepted reading updates the total and shows the first usage figure. For example, an increase from 333.363 to 333.365 m³ gives 2 L. If the whole-litre value stays the same, usage is 0 L.

**Recalibration** preserves existing readings. The next regular reading therefore includes water used during recalibration.

**Upgrades** preserve your settings and existing total. If the starting value is missing, the first valid manual or scheduled reading sets it automatically. Usage appears after the next accepted reading. If calibration is missing, open **Configure → Calibration wizard** first.

1. Open the device under **Settings → Devices & services → Meter Reader**. Each entry uses one registered camera. Renaming a camera preserves its registry ID. To replace a camera on the same meter use **Configure → Camera and profile** and save a verified calibration. Use a separate entry for a different physical meter.
2. Press **Read now**. Compare the five wheels and four pointers on the physical meter with the original and annotated images. Repeat after using a known amount of water. Reflections, a shifted mount or stale images can cause errors even when the reading passes the plausibility checks.
3. Use **Configure → Confirm or correct the meter reading** only if you need to correct the total. Check the physical meter and enter the corrected value in m³ to three decimal places without rounding up. Select **Verified at the meter and ready to apply** and submit the form.
4. Each accepted manual or scheduled reading now updates the total. Open **Configure → Schedule readings** to enable automatic readings. The default interval is five minutes. The first automatic reading takes place after one interval. Turning off the schedule still allows manual readings.
5. In the Energy dashboard settings, select only **Total water meter reading** as the water source for this meter. Its device class is `water`, its state class is `total` and its unit is m³. A downward correction can produce a negative difference. Statistics may take time to appear.

## Entities per device

Use **Controls** to read now, switch automatic readings on or off and change the interval. **Sensors** shows the total, usage, status and last successful reading. Open the timestamp entity for details. **Diagnostic** contains both images, the optical reading, timing and error data.

[Device](docs/images/device-en.png) · [Diagnostics](docs/images/diagnosis-en.png) · [Mobile](docs/images/mobile-en.png)

| Entity or group | What it shows or does |
|---|---|
| Read now | Requests a reading using up to three snapshots. |
| Optical reading, Reading status | The optical estimate with up to four decimal places and the result of the latest check. |
| Total water meter reading | The starting value followed by accepted readings in m³ to whole-litre precision. |
| Usage since last reading | Litres used since the previous accepted reading. Unknown at first and zero when the reading stays the same. |
| Original image, Annotated image | The most recent usable JPEG and its overlay, if available. Images remain in memory for up to 15 minutes. |
| Last successful reading, Image memory | The time of the last successful optical reading and the size of the stored images in KiB. |
| Last reading · Processing time, Last reading · Capture attempts | Analysis time for the last image evaluated in the last completed measurement in milliseconds and the number of capture attempts in the last completed measurement. Processing time excludes the camera delay. |
| Usage sensors | Current hour, today, yesterday, week, month and year in litres. |
| Read automatically, Reading interval | A change starts a new interval. Manual readings work with automatic readings off. |
| Last attempt, Next reading | Attempt start and next scheduled reading when enabled. |
| Monitoring since, Opening reading today, Opening reading time | Start of measurement and last known observation before today. Older entries may lack this information. |
| Measurements today | Successful plus failed measurements since local midnight. Each completed measurement counts once, even with multiple capture attempts. |
| Successful today, Failed today, Success rate today | One result per completed cycle including retries. No rate before the first result. |
| Consecutive failures, Last error, Last error time | Success clears the streak and retains the most recent error. |

Use **Visit** on the device for direct calibration or **Configure → Calibration wizard** with the dialog open. **Image retention** sets 1–15 minutes including verification time. **Diagnostics and function test** requests one image on confirmation. Tests and calibration do not count as cycles. Under **Configure → Usage sensors**, select the periods you want from the six available options. Totals continue independently. Enable user-disabled entities individually in Home Assistant. Selection changes may cause a reload.

### Check the Energy dashboard

Compare readings at local day boundaries and the end of the selected interval. For example, 333.388 → 333.488 → 333.518 m³ gives 100 and 30 litres. Check the source, unit, additional meters and entity history after renames. Recorder starts its sum at zero with the first valid reading. Energy adds changes including negative corrections. Five-minute and hourly statistics can lag. Corrections affect HA at publication time while Meter Reader corrects the original observation.

The example below shows 32 L of usage followed by a correction of −2 L. The total is 30 L (0.03 m³). Both bars contribute to the total.

![Water usage with a positive bar and a negative correction, using example data](docs/images/energy-en.png)

Usage is unknown until a difference exists and before an observation in a new period. Yesterday requires an observation before yesterday and one during that day. Check the age of the opening reading and the latest success. Totals only extend to that observation.

Periods follow the Home Assistant time zone. Weeks start on Monday. The two occurrences of a repeated hour at the end of daylight saving time count separately. The first period covers only the time since the first stored reading.

Meter Reader assigns the entire difference to the period in which it accepts the next reading, even after midnight or an outage. For example, the entire difference between 23:58 and 00:03 counts towards the new day. It cannot determine when the water was used between photos. Longer intervals give less precise timing.

## Troubleshooting and corrections

- **Incorrect latest total** · Pause the schedule. Under **Configure → Confirm or correct the meter reading**, enter the correct value for the original reading time. Use 0 to 99999.999 m³ with a decimal point or comma. The **Minimum correction** field shows the previous distinct reading. Enter that exact value to undo a false increase. A dash means there is no previous reading and the minimum is 0 m³. Confirming an unchanged total preserves the last difference and period totals. Meter Reader recalculates the affected totals and keeps the optical estimate separate.
- **Earlier errors** · Meter Reader does not keep a full reading history. Review the affected hours in Home Assistant's statistics tools, including any adjustment caused by your correction. Avoid direct database edits. The integration does not handle meter replacements or rollovers automatically. If several readings are wrong, keep automatic readings off while you investigate.
- **Whole litres unconfirmed** · If water is running, all three photos may show different whole-litre readings. Wait for the flow to stop and press **Read now** again. A new reading requires two different photos with the same whole-litre value.
- **Identical photo – freshness unknown** · Check whether the camera is returning a cached image. A stationary meter can also produce identical JPEGs. The integration rejects a photo if its fingerprint matches that of the last accepted photo. The comparison starts afresh after a reload or restart. A fresh image showing the same reading can confirm 0 L of usage.
- **Camera unavailable or image too dark** · Check the camera, lighting and image format. A new measurement clears the previous images and suggested reading. A new suggestion appears only after a successful check. The last confirmed total remains available.
- **Uncertain pointer, sudden jump or decrease** · If the marks are too far apart, centre the camera over the meter and move it farther away. Recalibrate after adjusting the mount. If the reader can resolve only whole litres, check the status and the time of the last successful reading.
- **Missing Energy source** · Check that you have a total and that Recorder includes the total sensor. Check for statistics errors. Using the total and its derived usage as separate sources would count the same water twice.
- **Restart or removal** · The total and usage figures survive a restart. Images and optical estimates start empty. Removing the integration entry deletes its local reading data and calibration. Recorder data and backups have separate retention policies.

[Home Assistant Energy FAQ](https://www.home-assistant.io/docs/energy/faq/) · [Water](https://www.home-assistant.io/docs/energy/water/)
