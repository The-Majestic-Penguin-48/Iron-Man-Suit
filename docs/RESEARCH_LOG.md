# Research log — rev 0.1.0 (research done 2026-12-17)

How to read this: **Verified** = seen on a manufacturer/retailer page or datasheet during research
(as a search-result snapshot; prices change). **Reported** = from a review, forum or article, not the
manufacturer. **Estimate** = engineering assumption, to be replaced by a measurement at the step listed.
Nothing here was bought or measured yet.

## 1. Facts used in the design

| Topic | Fact used | Status | Source |
|---|---|---|---|
| Jetson Orin Nano Super Dev Kit | $249 | Verified (price) | NVIDIA announcement / [SparkFun listing](https://www.sparkfun.com/nvidia-jetson-orin-nano-developer-kit.html) |
| Jetson power input | DC barrel jack 9–20 V (one thread quotes 7–20 V) per NVIDIA's carrier board specification as cited on the forum; bundled adapter 19 V; 5 A max input; USB-C port is data only. Our 15 V × 3 A contract sits inside both ranges | Reported (NVIDIA forum, citing the carrier spec; the PDF itself not read) — read the carrier board spec from the Jetson Download Center before S22. In the forum report of a power bank that would not start the kit, a passive USB-to-barrel cable was used, which (our inference) only gets 5 V because nothing negotiates USB-PD; our HUSB238 trigger requests 15 V, and S18 measures that voltage at the barrel plug before the Jetson is connected | [Orin Nano dev kit input voltage](https://forums.developer.nvidia.com/t/orin-nano-dev-kit-input-voltage/251158); [Jetson Orin Nano input voltage](https://forums.developer.nvidia.com/t/jetson-orin-nano-input-voltage/298625); [Unable to use power bank](https://forums.developer.nvidia.com/t/unable-to-use-power-bank-for-jetson-orin-nano/255939) |
| Jetson dev kit size | 100 × 79 × 21 mm overall | Verified (NVIDIA user guide) | [NVIDIA hardware layout](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html) |
| Jetson dev kit mounting holes | not given in the user guide; in the carrier board design files. CAD uses the older Jetson Nano kit's 86 × 58 mm pattern, slotted ±3 mm | **Unverified assumption** — measure before printing `back_plate_upper` | [NVIDIA forum: carrier mechanics](https://forums.developer.nvidia.com/t/jetson-orin-nano-carrier-mechanics/339279) |
| Jetson display out | DisplayPort on the dev kit, no USB-C video | Verified (dev kit spec) | NVIDIA dev kit page |
| Jetson mass ~174 g | used in the mass budget | Reported (forum; may be module-only) | weigh on arrival (S22) |
| XREAL One | ~84 g, 50° FOV, 600 nits perceived brightness, USB-C DP Alt Mode input; ~$499 US (review-reported price) | Verified specs (XREAL spec page); price reported | [XREAL One spec](https://tutorials.xreal.com/docs/glasses/one-series/spec); [XREAL store](https://us.shop.xreal.com/); [Tom's Hardware review](https://www.tomshardware.com/peripherals/wearable-tech/xreal-one-review) |
| HDMI → glasses adapter (HUD-003) | Jetson dev kit has no video over USB-C (DisplayPort only); HDMI-only sources need a one-way HDMI→USB-C adapter **with a power input** (the One has no battery) | Verified (NVIDIA user guide; XREAL connection guide). Specific One-compatible product and price still **unverified** | [NVIDIA hardware layout](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html); [XREAL: connect devices](https://tutorials.xreal.com/docs/glasses/one-series/first-use/connect-device); [NVIDIA forum on DP Alt Mode](https://forums.developer.nvidia.com/t/usb-type-c-display-output-support-on-custom-carrier-board-jetson-orin-nano/373862) |
| Anker 737 Power Bank (PowerCore 24K) | 86.4 Wh, $109.99, USB-C PD up to 140 W | Verified (listing) | [anker.com A1289](https://www.anker.com/products/a1289) |
| Anker 737 dimensions / mass | 155.7 × 54.6 × 49.5 mm, 630 g (storefront); 155.8 × 54.5 × 48.8 mm, 607 g (Anker service page). Back-frame cradles cover both with 0.8 mm per side | Verified (two Anker pages disagree by ~1 mm / 23 g) | [anker.com A1289](https://www.anker.com/products/a1289); [Anker service page](https://service.anker.com/product-description/a085g000004xGWmAAM) |
| 15 V fixed PDO on the Anker 737 | USB-C PDOs 5 V 3 A / 9 V 3 A / 15 V 3 A / 20 V 5 A / 28 V 5 A, 140 W max on one port; ~120–122 W total with all ports in use. 15 V × 3 A = 45 W matches the Rail A15 design (83 % at the computed 37 W peak) | Verified (Anker support page; StorageReview spec table agrees). Stability under a 20–37 W load still to bench test in S18 | [Anker support: A1289](https://service.anker.com/product-description/a085g000004xGWmAAM); [StorageReview](https://www.storagereview.com/review/anker-737-power-bank-review); [Notebookcheck](https://www.notebookcheck.net/Anker-737-Power-Bank-PowerCore-24K-portable-gadget-has-140-W-output.640226.0.html) |
| Adafruit HUSB238 PD trigger | $5.95, selectable 5–20 V | Verified | [adafruit.com/product/5807](https://www.adafruit.com/product/5807) |
| Pololu D36V50F5 | $39.95, 5 V 5.5 A buck, EN pin | Verified | [pololu.com/product/4091](https://www.pololu.com/product/4091) |
| Pololu D36V50F EN pin | 100 kΩ pull-up EN→VIN, "enabled by default"; off below 1.2 V, on above 1.35 V. So a contact in series with EN does **not** turn it off → E-stop now cuts VIN | Verified (product page) | [pololu.com/product/4092](https://www.pololu.com/product/4092) |
| Spray can coverage | 12 oz Rust-Oleum 2X / filler primer: 8–12 sq ft per can (retail listings); design uses 10 sq ft and ×1.3 overspray → 48 cans for 2.23 m² | Verified (listings) / estimate (overspray) | [Farm & Fleet 2X primer](https://www.farmandfleet.com/products/644391-rust-oleum-12-oz-painters-touch-2x-ultra-cover-flat-white-spray-primer.html); [Ace 2X](https://www.acehardware.com/p/1395524) |
| Candy red can price | Dupli-Color Metalcast MC200 11 oz $12.99–16.04 | Verified (listings) | [Farm & Fleet](https://www.farmandfleet.com/products/402639-dupli-color-11-oz-red-metalcast-anodized-coating.html); Walmart ~$15.56–16.04 (search snapshot) |
| CAN stub length | ISO 11898: 40 m bus, 0.3 m stubs at 1 Mbit/s; TI: stub delay ≤ 1/3 of transceiver edge time (worked example ~1.3 m). Arms (1.2 m) therefore run the bus out and back instead of as a stub | Verified (TI app notes) | [TI SLLA486A](https://www.ti.com/document-viewer/lit/html/SLLA486A/GUID-66620DAB-AFC0-41A9-B934-92931CA2ED3D); [TI SLLA270](https://www.ti.com/lit/slla270) |
| JST-GH crimp (SSHL-002T-P0.2) | 26–30 AWG, 1 A max → CAN pairs only; power goes on XT30 | Verified (distributor listing) | [RS 1667204](https://uk.rs-online.com/web/p/crimp-contacts/1667204) |
| NeoPixel wiring practice | 1000 µF ≥ 6.3 V across + and − at the strip; 300–500 Ω series resistor on data at the pixel end → SUP-C1000 / SUP-R330, one per chain | Verified (Adafruit guide) | [Adafruit Überguide – powering](https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels) |
| Eaton M22-K01 NC contact block | 3 A at 24 V DC-13 (1.7 A at 42 V) | Verified (datasheet copy + distributor) | [digikey M22-K01](https://www.digikey.ca/en/products/detail/eaton-electrical/M22-K01/25845193) |
| Pololu D36V50F6 | $39.95 (1 pc), status "rationed" | Verified (listing) | [pololu.com/product/4092](https://www.pololu.com/product/4092) |
| Arducam B0196 IMX219 USB UVC camera | ~$31.56 (RobotShop US, out of stock at the time); £28.80 The Pi Hut | Verified (listings) | [Arducam B0196](https://www.arducam.com/product/b0196arducam-8mp-1080p-usb-camera-module-1-4-cmos-imx219-mini-uvc-usb2-0-webcam-board-with-1-64ft-0-5m-usb-cable-for-windows-linux-android-and-mac-os/); [RobotShop](https://www.robotshop.com/products/arducam-8mp-1080p-usb-camera-module) |
| Smooth-On XTC-3D | $30.91 per 24 oz unit | Verified (manufacturer shop) | [shop.smooth-on.com/xtc-3d](https://shop.smooth-on.com/xtc-3d) |
| Adafruit SCD-41 (5190) | $49.95 at Mouser; STEMMA QT cable not included | Verified (distributor listing) | [Mouser 485-5190](https://www.mouser.com/ProductDetail/485-5190) |
| Adafruit MAX98357A (3006) | $5.95 (qty 1–9); 3.2 W into 4 Ω at 5 V | Verified (listing) | [adafruit.com/products/3006](https://www.adafruit.com/products/3006) |
| Adafruit 166 round FSR | now the Alpha MF01A-N-221-A01 (replaces the Interlink 402), $3.95, ~0.3–10 N | Verified (listing) | [adafruit.com/product/166](https://www.adafruit.com/products/166) |
| NeoPixel Ring 12 RGB (1643) | $8.95 (qty 1–9); RGB, so firmware uses NEO_GRB. RGBW versions are 2852/2853 (~$9.50) and would need NEO_GRBW | Verified (listing) | [adafruit.com/products/1643](https://www.adafruit.com/products/1643); [2852](https://www.adafruit.com/products/2852) |
| Pololu SK6812 RGB strip 60 LED/m | 2 m (2527) $33.90, 1 m (2529) $37.53 at qty 1 — the 2 m strip is cheaper; 60 px are needed so 1 m leaves no spares | Verified (listing) | [pololu.com/product/2527](https://www.pololu.com/product/2527); [2529](https://www.pololu.com/product/2529) |
| Adafruit 74AHCT125 (1787) | $1.50 (qty 1–9) | Verified (listing) | [adafruit.com/products/1787](https://www.adafruit.com/products/1787) |
| Waveshare SN65HVD230 CAN board | $4.99, 3.0–3.6 V supply | Verified (manufacturer store) | [waveshare.com](https://www.waveshare.com/product/iot-communication/wired-comm-converter/rs232-rs485-can-dali2/sn65hvd230-can-board.htm) |
| INA260 | $9.95, integrated 2 mΩ shunt, I2C | Verified | [adafruit.com/product/4226](https://www.adafruit.com/product/4226) |
| ESP32-S3-DevKitC-1-N8R8 | ~$20.57 | Verified (regional listing) | [DigiKey](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S3-DEVKITC-1-N8R8/15295894) |
| Feetech ST3215-7.4V (a.k.a. STS3215) | 7.4 V variant (Waveshare SKU 33014): 4–7.4 V, 19.5 kg·cm stall @ 7.4 V, 0.192 s/60°, 12-bit encoder; the 12 V ST3215 (SKU 22414) is a different servo (6–12.6 V, 30 kg·cm @ 12 V). Price US$16.99–21.99 | Verified (Waveshare product page) | [waveshare.com/st3215-servo.htm](https://www.waveshare.com/st3215-servo.htm) |
| Waveshare Bus Servo Adapter (A) | $4.99; for ESP32 hosts wire RX–RX and TX–TX, jumper in position A; input 9–12.6 V listed for ST servos, 5–8.4 V also stated as usable | Verified (store + wiki); echo behaviour on RX still unverified (`STS_ECHO`) | [waveshare.com](https://www.waveshare.com/product/modules/bus-servo-adapter-a.htm); [wiki](https://www.waveshare.com/wiki/Bus_Servo_Adapter_%28A%29) |
| STS register map (torque limit 48, position 56, load 60 …) | used in `firmware/include/stservo.h` | Reported (Feetech SCServo library headers) — verify in S35 | Feetech/Waveshare SCServo library |
| ReSpeaker XVF3800 USB 4-mic | $49.99 launch price, on-board AEC/beamforming | Verified (Seeed) / price varies | [Seeed wiki](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/) |
| MLX90640 55° | Adafruit 4407, $74.95 (4469 is the 110° version) | Verified | [adafruit.com/product/4407](https://www.adafruit.com/product/4407) |
| BME688 | $19.95 | Verified | [adafruit.com/product/5046](https://www.adafruit.com/product/5046) |
| BNO085 | $24.95 | Verified (Mouser listing) | [adafruit.com/product/4754](https://www.adafruit.com/product/4754) |
| VL53L1X | $14.95 | Verified | [adafruit.com/product/3967](https://www.adafruit.com/product/3967) |
| NeoPixel Ring 24 / 16 | $16.95 / $9.95 | Verified | [1586](https://www.adafruit.com/product/1586), [1463](https://www.adafruit.com/product/1463) |
| Noctua NF-A4x10 5V PWM | $16–36 retail; 8.9 m³/h max airflow, 1.95 mm H₂O, 0–5000 rpm, 0.07 A / 0.35 W max, 5.5 V max (the non-PWM 5 V model is 8.2 m³/h, which the first calcs wrongly used) | Verified (Noctua specification page) | [noctua.at spec](https://www.noctua.at/en/products/nf-a4x10-5v-pwm/specifications) |
| Ergodyne Chill-Its 6260 PCM vest | $203.85 | Verified | [ergodyne.com](https://www.ergodyne.com/chill-its-6260-lightweight-phase-change-cooling-vest-rechargeable-ice-packs) |
| Arducam USB IMX219 | ~$46–52 depending on variant | Verified (range) | [arducam.com](https://www.arducam.com/product/arducam-usb-autofocus-imx219-b0292/) |
| Bambu Lab P1S | $349 holiday sale (reported Dec 2026), 256³ mm | Reported | [bambulab.com](https://bambulab.com/) and 3D-printing press |
| SCD41 CO2 | 400–5000 ppm range, I2C 0x62, 5 s periodic mode; commands 0x21B1 / 0xE4B8 / 0xEC05, CRC-8 poly 0x31 init 0xFF | Datasheet values from memory of the Sensirion datasheet — **verify against the current datasheet** in S26 | Sensirion SCD4x datasheet |
| CO2 exposure | 5000 ppm commonly used as 8-h occupational limit | Widely published (OSHA/HSE) | — |
| Heat index | NOAA Rothfusz regression | Published formula | NOAA/NWS |

## 2. Engineering estimates (replace with measurements)

| Estimate | Value | Replace at |
|---|---|---|
| Armor areal density | 0.273 g/cm² (1.6–2 mm PLA/PETG walls) | weigh printed parts (S06–S09) |
| Buck efficiency | 90 % | S21 |
| Jetson average power | 12 W | S22 / S47 logging |
| Bank usable fraction | 85 % | S18 discharge test |
| Fan system derate | 0.5 of free-air | S38 flow/CO2 test |
| Helmet air volume | 4 L | S38 |
| Wearer CO2 output | 0.25 / 0.5 / 1.0 L/min (rest/standing/walking) | literature ranges; S38 measures result |
| PCM vest capacity | ~200 kJ | S47 |
| STS3215 torque at 6 V | scales with voltage (15.8 kg·cm) | S35 force gauge |
| LLM/STT/vision memory and latency | JARVIS_ARCHITECTURE §5 | S39–S41 |

## 3. Alternatives considered

| Need | Chosen | Alternatives and why not (yet) |
|---|---|---|
| Main computer | Jetson Orin Nano Super | Raspberry Pi 5 + AI HAT (cheaper, but no room for local LLM + STT + vision together); mini PC (heavier, hotter, more power) |
| HUD | XREAL One + adapter | Viture / Rokid glasses (same USB-C DP issue); helmet-mounted micro display + optics (custom optics work); phone in helmet (weight, blocks view) |
| Power | 2 × Anker 737 | DIY 4S Li-ion + BMS (needs professional review); V-mount camera batteries (heavy, 14.8 V, more expensive) |
| Body bus | CAN + ESP32-S3 nodes | RS-485 (similar; CAN has arbitration and hardware CRC built in); I2C extenders (fragile) |
| Faceplate actuator | STS3215 bus servos | PWM servos (no load feedback for stall detection); linear actuators (bulk) |
| Cooling | PCM vest + helmet fans | liquid-cooled shirt with pump (more effective, more weight and failure modes — candidate for MK2) |
| Speech | faster-whisper + Piper + openWakeWord | Vosk (lighter, less accurate); cloud STT (needs network) |
| Local LLM | Llama 3.2 3B via Ollama | Qwen/Phi small models (similar class; swap freely in config) |

## 4. Open questions

1. Which powered HDMI→USB-C adapter reliably drives the XREAL One from the Jetson's DP→HDMI chain (and does audio follow)? (S32)
2. The Anker 737 lists a 15 V 3 A PDO; does it hold that contract under a 20–37 W load without renegotiation glitches? (S18)
3. Real helmet CO2 with fans + mouth grille, at rest and standing. (S38)
4. Speech recognition accuracy inside the helmet with fans at 60 %. (S40)
5. Actual Jetson + peripherals power draw in the chosen power mode. (S22, S47)
6. Whether the Waveshare adapter echoes TX on RX (`STS_ECHO`). (S35)
7. ~~Exact SCD41 breakout~~ → Adafruit SCD-41 (5190), $49.95 at Mouser ([listing](https://www.mouser.com/ProductDetail/485-5190)); STEMMA QT cable not included.
8. Mounting holes of the ESP32-S3-DevKitC-1, the Adafruit breakouts (BNO085, BME688, INA260 product pages list none) and the Waveshare SN65HVD230 board (wiki lists none; also whether it carries a 120 Ω terminator). Measure on arrival; until then they mount in printed trays on the 20 mm grid (back_frame.scad), not by guessed screw sizes. Only the Pololu regulators are confirmed: 3 × #2/M2 holes. (S19, S24)
