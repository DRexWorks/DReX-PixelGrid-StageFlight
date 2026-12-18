// SPDX-License-Identifier: MPL-2.0
#include "stageflight.h"
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
int main(int argc, char **argv) {
  const std::string names[] = {"lighting", "drones", "all", "auto"};
  int mode = 0;
  if (argc == 4)
    while (mode <= Auto && names[mode] != argv[1])
      ++mode;
  if (argc != 4 || mode > Auto) {
    std::cerr << "Usage: pixelgrid-stageflight lighting|drones|all|auto "
                 "input.dmx output.rgba\n";
    return 1;
  }
  std::ifstream input(argv[2], std::ios::binary);
  std::vector<uint8_t> data(24 * 512 + 1), pixels(FrameBytes);
  input.read(reinterpret_cast<char *>(data.data()), data.size());
  auto n = input.gcount();
  if (input.bad() || (n != 6 * 512 && n != 24 * 512) ||
      sf_encode(mode, data.data(), n, pixels.data(), pixels.size())) {
    std::cerr << "Expected 6 or 24 full universes, sufficient for the selected "
                 "profile and a valid Auto selector.\n";
    return 2;
  }
  std::ofstream out(argv[3], std::ios::binary);
  out.write(reinterpret_cast<const char *>(pixels.data()), pixels.size());
  out.close();
  if (!out) {
    std::cerr << "Cannot write output.\n";
    return 3;
  }
  return 0;
}
