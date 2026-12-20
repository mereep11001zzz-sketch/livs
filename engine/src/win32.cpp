#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "renderer.hpp"
#include <chrono>
namespace livs {
namespace {
World world;
Pixels frame;
bool keys[256]{};
using Clock = std::chrono::steady_clock;
Clock::time_point previous;
std::chrono::duration<double> accumulated{};
constexpr std::chrono::duration<double> tick_interval{1.0 / hz};
LRESULT CALLBACK wnd_proc(HWND hwnd, UINT event, WPARAM w, LPARAM l) {
    switch (event) {
    case WM_CREATE:
        previous = Clock::now();
        frame = render(world);
        return SetTimer(hwnd,1,15,nullptr) ? 0 : -1;
    case WM_KEYDOWN:
    case WM_KEYUP:
        if (w==VK_ESCAPE && event==WM_KEYDOWN) { DestroyWindow(hwnd); return 0; }
        if (w<256) keys[w]=event==WM_KEYDOWN;
        return 0;
    case WM_KILLFOCUS:
        for(bool& k:keys) k=false;
        return 0;
    case WM_TIMER: {
        const auto now=Clock::now();
        accumulated+=now-previous;
        previous=now;
        // Discard stale wall clock to avoid an unbounded catch-up after a pause.
        if (accumulated>tick_interval*8) accumulated=tick_interval*8;
        unsigned count=0;
        while(accumulated>=tick_interval) {
            const int x=(keys['D'] || keys[VK_RIGHT]) - (keys['A'] || keys[VK_LEFT]);
            const int z=(keys['S'] || keys[VK_DOWN]) - (keys['W'] || keys[VK_UP]);
            world.step(x,z);
            accumulated-=tick_interval;
            ++count;
        }
        if (count) {
            frame=render(world);
            InvalidateRect(hwnd,nullptr,FALSE);
        }
        return 0;
    }
    case WM_PAINT: {
        PAINTSTRUCT ps{};
        const HDC dc=BeginPaint(hwnd,&ps);
        RECT area{};
        GetClientRect(hwnd,&area);
        BITMAPINFO info{};
        info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
        info.bmiHeader.biWidth=frame_width;
        info.bmiHeader.biHeight=-frame_height;
        info.bmiHeader.biPlanes=1;
        info.bmiHeader.biBitCount=32;
        info.bmiHeader.biCompression=BI_RGB;
        StretchDIBits(dc,0,0,area.right,area.bottom,0,0,frame_width,frame_height,
                      frame.data(),&info,DIB_RGB_COLORS,SRCCOPY);
        EndPaint(hwnd,&ps);
        return 0;
    }
    case WM_DESTROY:
        KillTimer(hwnd,1);
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd,event,w,l);
}
}
int play_win32() {
    auto instance=GetModuleHandleW(nullptr);
    WNDCLASSW klass{};
    klass.lpfnWndProc=wnd_proc;
    klass.hInstance=instance;
    klass.hCursor=LoadCursor(nullptr,IDC_ARROW);
    klass.lpszClassName=L"LIVSNativePreview";
    if (!RegisterClassW(&klass)) return 1;
    HWND window=CreateWindowExW(0,klass.lpszClassName,L"LIVS Native | WASD / arrows",
        WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,960,640,
        nullptr,nullptr,instance,nullptr);
    if (!window) return 1;
    ShowWindow(window,SW_SHOW);
    MSG msg{};
    int status=0;
    while ((status=GetMessageW(&msg,nullptr,0,0))>0) {
        TranslateMessage(&msg); DispatchMessageW(&msg);
    }
    return status<0 ? 1 : static_cast<int>(msg.wParam);
}
}
