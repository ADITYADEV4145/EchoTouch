// Software-only randomized malformed packet/lifecycle test. No actuator HAL.
#include "../../firmware/phase9/controller.hpp"
#include <cassert>
#include <cstdint>
#include <cstdio>
static int no_actuator(uint8_t mask, uint8_t) { assert(mask == 0); return true; }
int main() {
    uint32_t random = 12077;
    auto next = [&]() { random = random * 1664525u + 1013904223u; return random; };
    for (unsigned boot = 1; boot <= 100; ++boot) {
        auto* c = new phase9::Controller(no_actuator, 1, boot, true, false);
        for (unsigned n = 0; n < 100; ++n) {
            uint8_t in[80], out[40] = {};
            for (auto& b : in) b = uint8_t(next() >> 16);
            c->tick(n * 10);
            c->command(in, int(next() % 81), n * 10, false, out);
            assert(c->wrist.mask == 0);
            if (n % 7 == 0) c->disconnect();
        }
        c->stop();
        delete c;
    }
    std::puts("PASS:100 software boots,10000 unauthorized malformed packets,zero actuator masks");
}
