// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <cstddef>
#include <cstdint>
#ifdef SF_BUILD
#define SF_API __declspec(dllexport)
#else
#define SF_API __declspec(dllimport)
#endif
enum Profile { Lighting, Drones, All, Auto };
constexpr unsigned Width = 1920, Height = 1080, FrameBytes = Width * Height * 4;
constexpr unsigned LightingEnd = 2880, PayloadEnd = 11881;
// Input starts at logical U1.1. Returns zero on success, leaving output
// untouched on error.
extern "C" SF_API int sf_encode(int profile, const uint8_t *dmx, size_t length,
                                uint8_t *rgba, size_t capacity);
