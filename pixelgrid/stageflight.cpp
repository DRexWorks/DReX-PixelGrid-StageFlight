// SPDX-License-Identifier: MPL-2.0
// StageFlight subset of PixelGrid mdmx.rs. See notices/HNode.md.
#define SF_BUILD
#include "stageflight.h"
#include <cstring>

static unsigned crc4(const uint8_t group[6]) {
  unsigned crc = 0;
  for (int i = 0; i < 6; i++)
    for (int bit = 7; bit >= 0; --bit) {
      const bool top = crc & 8;
      crc = ((crc << 1) | ((group[i] >> bit) & 1)) & 15;
      if (top)
        crc ^= 3;
    }
  return crc;
}

// Logical top-left coordinates, as consumed by OBS.
static void blocks(uint8_t *out, unsigned x, unsigned y, unsigned value,
                   int bits) {
  for (int bit = bits - 1; bit >= 0; --bit, y += 4) {
    uint32_t row[4];
    const uint32_t color = (value & (1u << bit)) ? 0xffffffffu : 0xff000000u;
    for (auto &pixel : row)
      pixel = color;
    for (int j = 0; j < 4; ++j)
      std::memcpy(out + 4 * ((y + j) * Width + x), row, sizeof row);
  }
}

int sf_encode(int profile, const uint8_t *dmx, size_t length, uint8_t *rgba,
              size_t capacity) {
  if (!dmx || !rgba || capacity < FrameBytes || profile < Lighting ||
      profile > Auto || length < LightingEnd)
    return 1;
  if (profile == Auto) {
    const auto state = dmx[5 * 512 + 244];
    if (state > 2 && state < 129)
      return 2;
    profile = state <= 2 ? Lighting : All;
  }
  const unsigned end = profile == Lighting ? LightingEnd : PayloadEnd;
  if (length < end)
    return 1;
  std::memset(rgba, 0, FrameBytes);
  for (unsigned i = profile == Drones ? LightingEnd : 0; i < end; i += 6) {
    const unsigned group = i / 6, x = group % 480 * 4, y = group / 480 * 208;
    uint8_t bytes[6] = {};
    // Unowned lanes stay transparent and contribute zero to the CRC.
    for (unsigned lane = 0; lane < 6 && i + lane < end; ++lane) {
      bytes[lane] = dmx[i + lane];
      blocks(rgba, x, y + 32 * lane, bytes[lane], 8);
    }
    blocks(rgba, x, y + 192, crc4(bytes), 4);
  }
  return 0;
}
