#include <memory>
// SPDX-License-Identifier: MPL-2.0
#include "receiver.hpp"
#include <atomic>
#include <chrono>
#include <mutex>
#include <obs-module.h>
#include <string>
#include <thread>
#include <util/platform.h>
#include <vector>
#include <winsock2.h>
#include <ws2tcpip.h>

OBS_DECLARE_MODULE()
MODULE_EXPORT const char *obs_module_description(void) {
  return "DReX PixelGrid StageFlight 3.4 source for stock OBS";
}
struct Source {
  obs_source_t *source;
  std::thread worker;
  std::atomic<bool> stop{false};
  std::mutex lifecycle;
  obs_data_t *saved_settings = nullptr;
  bool release_when_hidden = false;
  explicit Source(obs_source_t *s) : source(s) {}
  ~Source() {
    halt();
    if (saved_settings)
      obs_data_release(saved_settings);
  }
  void halt() {
    stop = true;
    if (worker.joinable())
      worker.join();
    obs_source_output_video(source, nullptr);
  }
  void update(obs_data_t *settings) {
    std::lock_guard<std::mutex> lock(lifecycle);
    halt();
    obs_data_addref(settings);
    if (saved_settings)
      obs_data_release(saved_settings);
    saved_settings = settings;
    release_when_hidden = obs_data_get_bool(settings, "release_when_hidden");
    if (release_when_hidden && !obs_source_showing(source))
      return;
    start(settings);
  }
  void visibility(bool showing) {
    std::lock_guard<std::mutex> lock(lifecycle);
    if (!release_when_hidden)
      return;
    if (!showing) {
      halt();
      blog(LOG_INFO, "[DReX] Source hidden; Art-Net port released");
    } else if (saved_settings && !worker.joinable())
      start(saved_settings);
  }
  void start(obs_data_t *settings) {
    stop = false;

    int mode = int(obs_data_get_int(settings, "profile"));
    if (mode < Lighting || mode > Auto)
      return;
    std::string bind = obs_data_get_string(settings, "bind");
    int port = int(obs_data_get_int(settings, "port"));
    const auto seconds = obs_data_get_int(settings, "timeout_seconds");
    const uint64_t hold = seconds >= 1 && seconds <= 10
                              ? uint64_t(seconds) * 1000
                              : (mode == Drones ? 1000 : 3000);
    worker = std::thread([this, mode, bind, port, hold] {
      Receiver receiver(hold);
      WSADATA wsa{};
      if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
        return;
      }
      SOCKET socket_fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
      sockaddr_in address{};
      address.sin_family = AF_INET;
      address.sin_port = htons((u_short)port);
      if (port < 1 || port > 65535 ||
          inet_pton(AF_INET, bind.c_str(), &address.sin_addr) != 1 ||
          socket_fd == INVALID_SOCKET ||
          ::bind(socket_fd, (sockaddr *)&address, sizeof(address)) != 0) {
        blog(LOG_ERROR,
             "[DReX] Art-Net bind failed at %s:%d (WSA %d); source stopped",
             bind.c_str(), port, WSAGetLastError());
        if (socket_fd != INVALID_SOCKET)
          closesocket(socket_fd);
        WSACleanup();
        return;
      }
      int receive_buffer = 4 * 1024 * 1024;
      if (setsockopt(socket_fd, SOL_SOCKET, SO_RCVBUF,
                     (const char *)&receive_buffer,
                     sizeof(receive_buffer)) != 0)
        blog(LOG_WARNING, "[DReX] Unable to enlarge UDP receive buffer");
      u_long nonblocking = 1;
      if (ioctlsocket(socket_fd, FIONBIO, &nonblocking)) {
        closesocket(socket_fd);
        WSACleanup();
        return;
      }

      constexpr auto width = Width, height = Height;
      std::vector<uint8_t> pixels(FrameBytes);
      bool visible = false;
      while (!stop) {
        auto deadline =
            std::chrono::steady_clock::now() + std::chrono::milliseconds(33);
        for (int i = 0; i < 4096; ++i) {
          uint8_t data[531];
          sockaddr_in sender{};
          int size = sizeof(sender);
          int n = recvfrom(socket_fd, (char *)data, sizeof(data), 0,
                           (sockaddr *)&sender, &size);
          if (n == SOCKET_ERROR)
            break;

          receiver.ingest(data, n, sender.sin_addr.s_addr, sender.sin_port,
                          GetTickCount64());
        }
        if (receiver.render(mode, GetTickCount64(), pixels.data())) {
          obs_source_frame frame{};
          frame.data[0] = pixels.data();
          frame.linesize[0] = width * 4;
          frame.width = width;
          frame.height = height;
          frame.format = VIDEO_FORMAT_RGBA;
          frame.timestamp = os_gettime_ns();
          frame.full_range = true;

          obs_source_output_video(source, &frame);
          visible = true;
        } else if (visible) {
          obs_source_output_video(source, nullptr);
          visible = false;
        }
        std::this_thread::sleep_until(deadline);
      }
      obs_source_output_video(source, nullptr);
      closesocket(socket_fd);
      WSACleanup();
    });
  }
};
static const char *name(void *) { return "DReX StageFlight 3.4"; }
static void *create(obs_data_t *settings, obs_source_t *source) {
  try {
    auto s = std::make_unique<Source>(source);
    s->update(settings);
    return s.release();
  } catch (...) {
    return nullptr;
  }
}
static void destroy(void *data) { delete static_cast<Source *>(data); }
static void update(void *data, obs_data_t *settings) {
  try {
    static_cast<Source *>(data)->update(settings);
  } catch (...) {
    blog(LOG_ERROR, "[DReX] Source update failed");
  }
}
static void show(void *data) {
  try {
    static_cast<Source *>(data)->visibility(true);
  } catch (...) {
    blog(LOG_ERROR, "[DReX] Source show failed");
  }
}
static void hide(void *data) {
  try {
    static_cast<Source *>(data)->visibility(false);
  } catch (...) {
    blog(LOG_ERROR, "[DReX] Source hide failed");
  }
}

static obs_properties_t *properties(void *) {
  auto *p = obs_properties_create();
  auto *list =
      obs_properties_add_list(p, "profile", "StageFlight 3.4",
                              OBS_COMBO_TYPE_LIST, OBS_COMBO_FORMAT_INT);
  obs_property_list_add_int(list, "Lighting", Lighting);
  obs_property_list_add_int(list, "Drones only", Drones);
  obs_property_list_add_int(list, "All", All);
  obs_property_list_add_int(list, "Auto (U6.245)", Auto);
  obs_properties_add_bool(p, "release_when_hidden",
                          "Stop binding to port when source is hidden");
  obs_properties_add_text(p, "bind", "Transport Setup: Art-Net bind IPv4",
                          OBS_TEXT_DEFAULT);
  obs_properties_add_int(p, "port", "Art-Net port", 1, 65535, 1);
  obs_properties_add_int(p, "timeout_seconds",
                         "Input timeout (seconds, 0 = automatic)", 0, 10, 1);
  return p;
}
static void defaults(obs_data_t *s) {
  obs_data_set_default_int(s, "profile", All);
  obs_data_set_default_string(s, "bind", "127.0.0.1");
  obs_data_set_default_int(s, "port", 6454);
}
bool obs_module_load(void) {
  obs_source_info info{};
  info.id = "drex_stageflight_34";
  info.type = OBS_SOURCE_TYPE_INPUT;
  info.output_flags = OBS_SOURCE_ASYNC_VIDEO;
  info.get_name = name;
  info.create = create;
  info.destroy = destroy;
  info.show = show;
  info.hide = hide;
  info.update = update;
  info.get_properties = properties;
  info.get_defaults = defaults;
  obs_register_source(&info);
  return true;
}
