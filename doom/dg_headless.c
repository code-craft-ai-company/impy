// A doomgeneric front end without a window, for tests: time advances one tic per frame, keys come from
// a file of "tic key 1|0" lines, and chosen frames are written as PPM pictures.
// Licensed under the GNU GPL version 2 or later, like Doom itself.
//   -ticks N         stop after N tics        -keys FILE     play these keys
//   -shot TIC FILE   save that frame (may be repeated)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "doomgeneric.h"
static uint32_t ms; static int tic, limit = 350, nk, ki, ns, argc_; static char **argv_;
static struct { int tic, key, down; } keys[4096];
static struct { int tic; const char *file; } shots[64];
void DG_Init(void) {}
void DG_SleepMs(uint32_t n) { ms += n; }
uint32_t DG_GetTicksMs(void) { return ms; }
void DG_SetWindowTitle(const char *t) { (void)t; }
int DG_GetKey(int *down, unsigned char *key) { if (ki < nk && keys[ki].tic <= tic) { *down = keys[ki].down; *key = keys[ki].key; ki++; return 1; } return 0; }
void DG_DrawFrame(void) {
    for (int i = 0; i < ns; i++) if (shots[i].tic == tic) {
        FILE *f = fopen(shots[i].file, "wb"); if (!f) { perror(shots[i].file); exit(1); }
        fprintf(f, "P6\n%d %d\n255\n", DOOMGENERIC_RESX, DOOMGENERIC_RESY);
        for (int p = 0; p < DOOMGENERIC_RESX * DOOMGENERIC_RESY; p++) { uint32_t c = DG_ScreenBuffer[p]; fputc(c >> 16 & 255, f); fputc(c >> 8 & 255, f); fputc(c & 255, f); }
        fclose(f);
    }
}
int main(int argc, char **argv) {
    argc_ = argc; argv_ = argv; setvbuf(stdout, NULL, _IOLBF, 0);
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-ticks") && i + 1 < argc) limit = atoi(argv[i + 1]);
        if (!strcmp(argv[i], "-shot") && i + 2 < argc && ns < 64) { shots[ns].tic = atoi(argv[i + 1]); shots[ns++].file = argv[i + 2]; }
        if (!strcmp(argv[i], "-keys") && i + 1 < argc) { FILE *f = fopen(argv[i + 1], "r"); if (!f) { perror(argv[i + 1]); return 1; } while (nk < 4096 && fscanf(f, "%d %d %d", &keys[nk].tic, &keys[nk].key, &keys[nk].down) == 3) nk++; fclose(f); }
    }
    doomgeneric_Create(argc, argv);
    for (; tic < limit; tic++) { ms = (uint32_t)((tic + 1) * 1000.0 / 35 + 1); doomgeneric_Tick(); }
    exit(0);
}
