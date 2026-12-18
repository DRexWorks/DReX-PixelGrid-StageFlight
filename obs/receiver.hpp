// SPDX-License-Identifier: MPL-2.0
#pragma once
#include "stageflight.h"
#include <algorithm>
#include <array>
#include <cstring>

struct Receiver {
  // Standard Art-Net output from QLC+ refreshes a held cue every 2 s.
  // Keep a margin for scheduling jitter. A received zero is still immediate.
  explicit Receiver(uint64_t hold = 3000) : hold_ms(hold) {}
  const uint64_t hold_ms;
  std::array<uint8_t, 24 * 512> data{};
  uint64_t seen[24]{};
  unsigned sequence[24]{};
  uint64_t last = 0;
  uint32_t sender = 0;
  uint16_t port = 0;

  bool ingest(const uint8_t *p, int n, uint32_t ip, uint16_t src,
              uint64_t now) {
    if (n < 18 || memcmp(p, "Art-Net\0\x00\x50", 10) ||
        ((p[10] << 8) | p[11]) < 14)
      return false;
    unsigned u = p[14] + 256 * p[15];
    int size = p[16] * 256 + p[17];
    if (u >= 24 || size < 2 || size > 512 || size % 2 || n != 18 + size)
      return false;
    if (last && now - last < hold_ms && (ip != sender || src != port))
      return false;
    // Allow sequence resynchronization after a quiet interval independently
    // of how long the previous values are displayed.
    if (now - seen[u] < std::min<uint64_t>(1000, hold_ms) && sequence[u] && p[12]) {
      unsigned delta = (255 + p[12] - sequence[u]) % 255;
      if (!delta || delta > 127)
        return false;
    }
    sender = ip;
    port = src;
    last = seen[u] = now;
    sequence[u] = p[12];
    auto dest = data.data() + u * 512;
    memcpy(dest, p + 18, size);
    memset(dest + size, 0, 512 - size);
    return true;
  }
  bool render(int mode, uint64_t now, uint8_t *out) {
    for (unsigned u = 0; u < 24; u++)
      if (!seen[u] || now - seen[u] >= hold_ms) {
        std::fill_n(data.data() + 512 * u, 512, uint8_t{0});
        sequence[u] = 0;
      }
    if (!last || now - last >= hold_ms ||
        (mode == Auto && (!seen[5] || now - seen[5] >= hold_ms)))
      return false;
    return sf_encode(mode, data.data(), data.size(), out, FrameBytes) == 0;
  }
};
