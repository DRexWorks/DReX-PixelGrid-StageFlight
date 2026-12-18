// SPDX-License-Identifier: MPL-2.0
#include "../obs/receiver.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
int main(){
    Receiver receiver(1000);
    uint8_t p[530]={'A','r','t','-','N','e','t',0,0,80,0,14,255,0,5,0,2,0};
    std::vector<uint8_t> frame(FrameBytes);
    assert(!receiver.ingest(p,529,1,2,101));
    assert(receiver.ingest(p,530,1,2,101));
    assert(!receiver.ingest(p,530,1,2,102));
    p[12]=1;
    p[18+244]=255;
    assert(!receiver.ingest(p,530,2,2,103));
    assert(receiver.ingest(p,530,1,2,104));
    assert(receiver.render(Auto,104,frame.data()));
    assert(frame[208*Width*4+3]==255);
    assert(!receiver.render(Auto,1104,frame.data()));
    p[14]=24;
    assert(!receiver.ingest(p,530,1,2,1105));
    p[14]=0;
    assert(receiver.ingest(p,530,2,2,1105));
    assert(receiver.render(All,1105,frame.data()));
    assert(!receiver.render(Auto,1105,frame.data()));

    // A static QLC+ Standard cue refreshes every two seconds. Other
    // universes may continue to change while U6 is idle.
    Receiver console;
    p[14]=5;
    p[18+242]=255;
    assert(console.ingest(p,530,1,2,100));
    assert(console.render(Lighting,100,frame.data()));
    if (!console.render(Lighting,1600,frame.data())) {
        std::fprintf(stderr,"Static QLC+ cue disappeared before its 2s refresh\n");
        return 2;
    }
    assert(console.data[2802]==255);
    p[14]=0;
    assert(console.ingest(p,530,1,2,1800));
    assert(console.render(All,2099,frame.data()));
    assert(console.data[2802]==255);
    p[14]=5;
    p[12]=2;
    assert(console.ingest(p,530,1,2,2150));
    assert(console.render(Auto,2150,frame.data()));
    assert(console.data[2802]==255);
    p[12]=3;
    p[18+242]=p[18+244]=0;
    assert(console.ingest(p,530,1,2,2170));
    assert(console.render(All,2170,frame.data()));
    assert(console.data[2802]==0 && console.data[2804]==0);
    assert(!console.render(All,5170,frame.data()));
    assert(console.ingest(p,530,3,4,5171));
    p[14]=0;
    assert(console.ingest(p,530,3,4,8000));
    assert(!console.render(Auto,8171,frame.data()));
    assert(console.render(Lighting,8171,frame.data()));
    assert(!console.render(Lighting,11000,frame.data()));
}
