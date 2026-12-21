# ALYN pool game – KiCad design (reconstructed)

Reconstructed from `docs/alyn_docs/pdf/*` (OrCAD schematic PDFs), `CPU Interfaces.Alyn Pool.05-05-2025.docx`
and the Zephyr device tree `game-controller/boards/nucleo_f429zi.overlay`.
Open `alyn.kicad_pro` in KiCad 8. **Generated, not yet opened in KiCad** (KiCad was not installed where this was produced) – if a file
fails to load, re-run the generator and tell me the error.

```
python3 cad/tools/gen_kicad.py      # regenerates everything in cad/
```

## Contents

| File | Source | What |
|---|---|---|
| `alyn.kicad_sch` | – | root, 7 hierarchical sheets |
| `system_block.kicad_sch` | SCHEMATIC1(TOP), STATION | blocks + numbered cables (C15, C20, 6.3.x, 7.1, 14.x, 24.3, #38, #40) |
| `controller_nucleo.kicad_sch` | overlay, Elec J3 | CN10 interface to the driver (with Zephyr GPIO names), keypad/joystick connector |
| `underwater_driver.kicad_sch` | Under Water Driver-Elec (05-05-2025) | 8 station drivers (DMG3414 + IRF9610), RGB sink drivers, current sense, SW_STATE conditioning, J1/J2/J3 |
| `station_sensor.kicad_sch` | STATION.pdf | station PCB: J1/J2 16-way, J3 address, J4 RGB flex, J5 reed switch |
| `cable_sensor_chain.kicad_sch` | STATION, block diagram | cables 6.3.3, #38, #40, RGB flex (16-conductor 1:1, same nets as driver/stations) |
| `cable_led_panel.kicad_sch` | docx §1 | CN7 -> LED panel PUT_IN / PUT_OUT harness |
| `cable_cn9_driver.kicad_sch` | docx §2 | CN9 -> driver INPUT-1..16 harness (older revision) |
| `bom.csv`, `netlist.csv`, `cables.csv` | generated | BOM, net -> pins, cable wire tables |
| `legacy_mega_shield/` | uP-Interface.pdf (Feb 2025) | separate project: Arduino Mega 2560 shield, LCD/7-segment drive, power-on switch |

Every pin has a net label, so connectivity does not depend on wire geometry. Symbols are simple embedded ones (rectangles for FETs);
footprints are suggestions (`DMG3414UQ-7` SOT-23, `IRF9610` TO-220, 0805 resistors, 1206 for the 63R segment resistors).
No PCB layout is included: the sources contain no board file, only schematics.

## Things I had to interpret – please check

1. **Two controller generations.** The Zephyr overlay and the Elec drawing (J3 -> CN10) use STATION-0..7 = PE7, PD12, PD11, PE10, PE2, PE12, PE14, PA0 and R/G/B = PB0, PF13, PE0.
   The CN9 cable table in the docx uses PA3, PC0, PC3, PF3 ... and PA7/PF2/PF1/PF0 (which collide with mux/keypad pins in the overlay). I treated the overlay as current and the CN9 cable as the old revision (kept in its own isolated nets `CN9_*`).
2. **Station SW_STATE.** The PDFs disagree (driver J2 pin 16 = SW_STATE, station mini-drawing pin 16 = spare, pin 1 = ANODE-N/SW_STATE). I used the driver's J2 map for J1/J2 on the station and tied SW_STATE to LED-ANODE through a 0R placeholder (`R94S`). R43/R44 (both 10k ANODE-N <-> LED-ANODE) are drawn once as R44.
3. **Driver details unclear in the PDF:** R116 overlaps R79 (assumed G -> Station_Sense_B_OR_G); D11 printed twice (blue indicator = D13 here); zener pin order for BZX84C5V6 (K=3, A=1) must be checked against the datasheet.
4. **Nucleo CN7 colours:** only R1 (PB5), mux A..D, CLK, LAT, OE have CPU pins in the docx; G1, B1, R2, G2, B2 are open on the CPU end.
5. **ADC signals:** overlay has ADC1 channels on PB1, PA1, PA4, but not which signal is on which (RGB_CURRENT_SENSE, DIG_SW_STATE, ADDR_STATE are the candidates). PA4 is also SPI1 NSS.
6. **Legacy shield:** D4 direction assumed 12V -> VIN (11.3V); the two P-MOSFETs for the 7-segment digits have no part number in the PDF; display module pinouts are not in the docs (nets left open).
7. Crossed-out items in the sources (charger PN9, "Kumkum" socket PN21, J11, J1 pin 2) are left out or marked NC.
