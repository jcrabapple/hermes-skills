# DDR4 SPD decode cheat-sheet (JEDEC standard, byte offsets 0-indexed)

Read from `/sys/bus/i2c/drivers/ee1004/*/eeprom` (512 bytes, world-readable on this system).

## Key bytes

| Byte | Field | Notes |
|---|---|---|
| 0 | Bytes used / CRC coverage | 0x08 typical |
| 1–2 | SPD revision | |
| 3 | DRAM type | 0x0C = DDR4 |
| 4 | Module type | low nibble: 0x03 = UDIMM, 0x01 = SO-DIMM, 0x02 = RDIMM |
| 5 | SDRAM density + banks | density field: 4 = 4Gb, 5 = 8Gb, 6 = 16Gb |
| 8 | Module organization | SDRAM width bits (3 = x8) |
| 12 | Ranks / package mapping | revision-sensitive — see caveat |
| ~329 | Module part number | 18-char maker part number near here; scan a window |
| 388+ | XMP 2.0 profile | speed, CL timings, voltage |

## Practical guidance

- **Part number first.** Grab the printable uppercase run from bytes ~320–345, decode it via the maker's spec page: that page states kit size, module config (e.g. 2×8GB), speed, CL timings, and XMP voltage definitively.
- **Hand-decoded rank/size bytes are unreliable** across SPD revisions (offset shifts between versions). The part number wins every conflict.
- Quick part-number extraction:
  ```python
  data = open(path, 'rb').read()
  import re
  print(re.findall(rb'[A-Z0-9]{10,}', data))
  ```
- Speed class comes from the XMP profile or the part-number suffix (e.g. `3200C16` = DDR4-3200 CL16), not the JEDEC base table.
