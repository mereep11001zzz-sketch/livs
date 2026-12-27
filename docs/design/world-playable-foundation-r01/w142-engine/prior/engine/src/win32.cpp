#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "renderer.hpp"
#include <chrono>
#include <cmath>
#include <iostream>

namespace livs {
namespace {
World world;
Pixels frame;
bool keys[256]{}, auto_test=false;
bool second=false, last_move_p=false, last_move_f=false;
const Figure* figure_a=nullptr;
const Figure* figure_b=nullptr;
using Clock=std::chrono::steady_clock;
Clock::time_point previous, deadline;
std::chrono::duration<double> accumulated{};
constexpr std::chrono::duration<double> tick_interval{1.0/hz};
unsigned paints=0, auto_stage=0, auto_start=0;
Point starting_m,starting_f,checkpoint_m;
double swing_p=0,swing_f=0,yaw_p=0,yaw_f=0;
Pixels frame_start;
void present() { frame=render(world,figure_a,figure_b,swing_p,swing_f,yaw_p,yaw_f,1.35); }
void refresh_title(HWND hwnd) {
    SetWindowTextW(hwnd,second?L"LIVS Native | synthetic F | 1/2 select | WASD"
                             :L"LIVS Native | synthetic M | 1/2 select | WASD");
}
void preview_controls(int x,int z) {
    // Interactive manual control of either identity. The independent
    // schedule/save regression remains in the --self-test scenario.
    if(!x&&!z) return;
    auto& actor=second?world.peer:world.player;
    const int step=x&&z?35:movement_step_mm;
    const Point a{actor.x+x*step,actor.z};
    if(walkable(a)) actor=a;
    const Point b{actor.x,actor.z+z*step};
    if(walkable(b)) actor=b;
}
LRESULT CALLBACK wnd_proc(HWND hwnd,UINT event,WPARAM w,LPARAM l) {
    switch(event) {
    case WM_CREATE:
        previous=Clock::now();
        deadline=previous+std::chrono::seconds(8);
        present();
        return SetTimer(hwnd,1,15,nullptr)?0:-1;
    case WM_KEYDOWN:
    case WM_KEYUP:
        if(w==VK_ESCAPE&&event==WM_KEYDOWN) { DestroyWindow(hwnd);return 0; }
        if(w<256) keys[w]=event==WM_KEYDOWN;
        if(event==WM_KEYDOWN&&(w=='1'||w=='2')) { second=w=='2';refresh_title(hwnd); }
        return 0;
    case WM_KILLFOCUS:
        for(bool& k:keys) k=false;
        return 0;
    case WM_TIMER: {
        const auto now=Clock::now();
        if(auto_test&&now>deadline) {std::cerr<<"Windows window-test timed out\n";DestroyWindow(hwnd);return 0;}
        accumulated+=now-previous;
        previous=now;
        if(accumulated>tick_interval*8) accumulated=tick_interval*8;
        unsigned count=0;
        while(accumulated>=tick_interval) {
            const int x=(keys['D']||keys[VK_RIGHT])-(keys['A']||keys[VK_LEFT]);
            const int z=(keys['S']||keys[VK_DOWN])-(keys['W']||keys[VK_UP]);
            const auto p0=world.player,f0=world.peer;
            preview_controls(x,z);
            last_move_p=!(p0==world.player);
            last_move_f=!(f0==world.peer);
            static double phase_p=0,phase_f=0;
            if(last_move_p) {phase_p+=.15;yaw_p=std::atan2(world.player.x-p0.x,world.player.z-p0.z);}
            if(last_move_f) {phase_f+=.15;yaw_f=std::atan2(world.peer.x-f0.x,world.peer.z-f0.z);}
            swing_p=last_move_p?std::sin(phase_p):0.0;
            swing_f=last_move_f?std::sin(phase_f):0.0;
            accumulated-=tick_interval;
            ++count;
        }
        if(count) {
            present();
            InvalidateRect(hwnd,nullptr,FALSE);
            if(auto_test) UpdateWindow(hwnd);
        }
        // Deliver keyboard events through the same HWND window procedure as
        // real keys, without needing the runner's desktop to grant foreground.
        if(auto_test&&auto_stage==0&&IsWindowVisible(hwnd)&&paints) {
            starting_m=world.player;starting_f=world.peer;frame_start=frame;
            auto_start=paints;auto_stage=1;
            SendMessageW(hwnd,WM_KEYDOWN,'D',1);
        } else if(auto_test&&auto_stage==1&&paints>=auto_start+14) {
            SendMessageW(hwnd,WM_KEYUP,'D',0xc0000001);
            if(second || world.player.x<=starting_m.x || !(world.peer==starting_f) ||
               frame==frame_start || !last_move_p) {DestroyWindow(hwnd);return 0;}
            checkpoint_m=world.player;frame_start=frame;
            auto_stage=2;auto_start=paints;
            SendMessageW(hwnd,WM_KEYDOWN,'2',1);
            SendMessageW(hwnd,WM_KEYUP,'2',0xc0000001);
            SendMessageW(hwnd,WM_KEYDOWN,'W',1);
        } else if(auto_test&&auto_stage==2&&paints>=auto_start+14) {
            SendMessageW(hwnd,WM_KEYUP,'W',0xc0000001);
            if(second && world.peer.z<starting_f.z && world.player==checkpoint_m &&
               frame!=frame_start && last_move_f) auto_stage=3;
            DestroyWindow(hwnd);return 0;
        }
        return 0;
    }
    case WM_PAINT: {
        PAINTSTRUCT ps{};
        const HDC dc=BeginPaint(hwnd,&ps);
        RECT area{};GetClientRect(hwnd,&area);
        BITMAPINFO info{};
        info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
        info.bmiHeader.biWidth=frame_width;
        info.bmiHeader.biHeight=-frame_height;
        info.bmiHeader.biPlanes=1;
        info.bmiHeader.biBitCount=32;
        info.bmiHeader.biCompression=BI_RGB;
        const int lines=StretchDIBits(dc,0,0,area.right,area.bottom,0,0,frame_width,frame_height,
            frame.data(),&info,DIB_RGB_COLORS,SRCCOPY);
        if(lines>0) ++paints;
        EndPaint(hwnd,&ps);
        return 0;
    }
    case WM_DESTROY:
        KillTimer(hwnd,1);
        if(auto_test) {
            if(auto_stage==3) std::cout<<"LIVS Native Win32 PASS | HWND visible, GDI present, D moved M, key 2 selected F, W moved F; frame changed for both\n";
            else std::cerr<<"LIVS Native Win32 FAIL | stage "<<auto_stage<<", presents "<<paints<<'\n';
        }
        PostQuitMessage(auto_test&&auto_stage!=3?1:0);
        return 0;
    }
    return DefWindowProcW(hwnd,event,w,l);
}
}
int play_win32(const Figure* model_player,const Figure* model_peer,bool automatic) {
    figure_a=model_player;figure_b=model_peer;auto_test=automatic;
    world.player={-2400,-1000};world.peer={900,-1000};
    auto instance=GetModuleHandleW(nullptr);
    WNDCLASSW klass{};
    klass.lpfnWndProc=wnd_proc;klass.hInstance=instance;
    klass.hCursor=LoadCursor(nullptr,IDC_ARROW);
    klass.lpszClassName=L"LIVSNativePreview";
    if(!RegisterClassW(&klass)) return 1;
    HWND window=CreateWindowExW(0,klass.lpszClassName,L"LIVS Native",
        WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,960,640,
        nullptr,nullptr,instance,nullptr);
    if(!window) return 1;
    refresh_title(window);ShowWindow(window,SW_SHOW);UpdateWindow(window);
    MSG msg{};BOOL status=0;
    while((status=GetMessageW(&msg,nullptr,0,0))>0) { TranslateMessage(&msg);DispatchMessageW(&msg); }
    return status<0?1:static_cast<int>(msg.wParam);
}
}
