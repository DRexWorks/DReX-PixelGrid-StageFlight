// SPDX-License-Identifier: MPL-2.0
#include "../obs/receiver.hpp"
#include <cassert>
#include <vector>
int main(){
    Receiver receiver;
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
}
