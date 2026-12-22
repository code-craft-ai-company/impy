// Impy scripting bridge for doomgeneric.
// Copyright (C) 2026. Licensed under the GNU GPL version 2 or later, like Doom itself.
//
// The script runs in its own process, inside Loup's Wasm sandbox. Engine and script talk over two
// FIFOs in strict lockstep: whoever is not speaking is waiting. A message from the engine is text packed
// seven bytes to a decimal word (Loup hands integers to a guest much faster than bytes); a message
// from the script is plain text, one command per line, whose last line is either ". value" (end of turn)
// or "? query" (the engine answers and the turn goes on). Carrying out a command may raise a new event
// that needs an answer at once, so conversations nest, on both sides, like function calls.
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#ifdef __linux__
#include <sys/prctl.h>
#endif

#include "doomdef.h"
#include "doomstat.h"
#include "g_game.h"
#include "i_system.h"
#include "impy_doom.h"
#include "m_argv.h"
#include "m_random.h"
#include "p_local.h"
#include "p_spec.h"
#include "r_state.h"
#include "s_sound.h"
#include "sounds.h"
#include "z_zone.h"

extern void A_Look(mobj_t *), P_NoiseAlert(mobj_t *, mobj_t *), P_TouchSpecialThing(mobj_t *, mobj_t *);
extern void T_MoveFloor(floormove_t *), T_MoveCeiling(ceiling_t *);
extern mobj_t *linetarget;

enum { WANT_TICK = 1, WANT_DAMAGE = 2, WANT_TOUCH = 4, WANT_EVENTS = 8 };
static int replaces[IMPY_MAXTYPES], missile[IMPY_MAXTYPES], wants[IMPY_MAXTYPES];
static int sub_damage, sub_line[3];
static unsigned char sub_key[256];

// ---------------------------------------------------------------- text buffers
typedef struct { char *p; size_t n, cap; } buf_t;
static void add(buf_t *b, const char *s, size_t n) {
    if (b->n + n + 1 > b->cap) {
        b->cap = (b->n + n + 1) * 2;
        b->p = realloc(b->p, b->cap);
        if (!b->p) I_Error("impy: out of memory");
    }
    memcpy(b->p + b->n, s, n); b->n += n; b->p[b->n] = 0;
}
static void put(buf_t *b, const char *f, ...) {
    char t[512]; va_list a; va_start(a, f); int n = vsnprintf(t, sizeof t, f, a); va_end(a);
    if (n >= (int)sizeof t) n = sizeof t - 1;
    add(b, t, n);
}
static buf_t events, deferred;

// ---------------------------------------------------------------- the script process
static pid_t child;
static int alive, depth, own_turn; // own_turn: the engine is between tics, not walking its lists
static char dir[64], to_script[96], to_engine[96];

static void stop(const char *why) {
    if (why) { fprintf(stderr, "impy: %s; the game goes on without the script\n", why); players[consoleplayer].message = "script stopped, see the terminal"; }
    alive = 0;
    if (child > 0) { kill(-child, SIGKILL); waitpid(child, NULL, 0); child = 0; }
    if (dir[0]) { unlink(to_script); unlink(to_engine); rmdir(dir); dir[0] = 0; }
}
static int gone(void) { int st; if (child > 0 && waitpid(child, &st, WNOHANG) == child) { kill(-child, SIGKILL); child = 0; return 1; } return child <= 0; }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }

// Say `m`, then wait for the answer (malloc'ed). NULL when the script died or hung.
static char *say(const char *m, size_t n, double patience) {
    buf_t w = {0}; put(&w, "%zu", n);
    for (size_t i = 0; i < n; i += 7) {
        unsigned long long v = 0;
        for (size_t k = 0; k < 7 && i + k < n; k++) v |= (unsigned long long)(unsigned char)m[i + k] << 8 * k;
        put(&w, " %llu", v);
    }
    int in = open(to_engine, O_RDONLY | O_NONBLOCK | O_CLOEXEC), out;
    double end = now() + patience;
    for (int spin = 0; (out = open(to_script, O_WRONLY | O_NONBLOCK | O_CLOEXEC)) < 0; spin++) {
        if (spin > 200) { if (gone() || now() > end) goto fail; usleep(100); }
    }
    fcntl(out, F_SETFL, 0);
    for (size_t i = 0; i < w.n; ) { ssize_t k = write(out, w.p + i, w.n - i); if (k < 0) { if (errno == EINTR) continue; close(out); goto fail; } i += k; }
    close(out); free(w.p); w = (buf_t){0};
    for (;;) {
        struct pollfd p = { in, POLLIN, 0 };
        if (poll(&p, 1, 100) > 0) {
            char t[4096]; ssize_t k = read(in, t, sizeof t);
            if (k > 0) { add(&w, t, k); continue; }
            if (k == 0 && w.n) { close(in); return w.p; }
            if (k < 0 && errno != EAGAIN && errno != EINTR) goto fail;
        } else if (gone() || now() > end) goto fail;
    }
fail:
    free(w.p); if (in >= 0) close(in);
    stop(child > 0 ? "the script does not answer" : "the script ended");
    return NULL;
}

// ---------------------------------------------------------------- things have ids
#define SLOTS 16384
static struct { mobj_t *mo; int gen; } slots[SLOTS];
static int freeslot[SLOTS], nfree;
static void reset_ids(void) { nfree = 0; for (int i = SLOTS - 1; i > 0; i--) { if (slots[i].mo) slots[i].gen++; slots[i].mo = NULL; freeslot[nfree++] = i; } }
static int id_of(mobj_t *mo) {
    if (!mo || mo->thinker.function.acv == (actionf_v)(-1)) return 0;
    if (!mo->impy_id && nfree) { int s = freeslot[--nfree]; slots[s].mo = mo; mo->impy_id = s | (slots[s].gen & 0xffff) << 14; }
    return mo->impy_id;
}
static mobj_t *thing(int id) { int s = id & (SLOTS - 1); return id > 0 && slots[s].mo && slots[s].mo->impy_id == id ? slots[s].mo : NULL; }

static void snapshot(buf_t *b, mobj_t *m) {
    put(b, "A %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n", id_of(m), m->type, m->x, m->y, m->z, (int)m->angle, m->momx, m->momy, m->momz,
        m->health, m->flags, id_of(m->target), m->tics, m->radius, m->height);
}
static void player_snapshot(buf_t *b, int n) {
    player_t *p = &players[n]; int own = 0, keys = 0;
    for (int i = 0; i < NUMWEAPONS; i++) own |= !!p->weaponowned[i] << i;
    for (int i = 0; i < NUMCARDS; i++) keys |= !!p->cards[i] << i;
    put(b, "P %d %d %d %d %d %d %d %d", n, id_of(p->mo), p->health, p->armorpoints, p->armortype, p->readyweapon, own, keys);
    for (int i = 0; i < NUMAMMO; i++) put(b, " %d %d", p->ammo[i], p->maxammo[i]);
    for (int i = 0; i < NUMPOWERS; i++) put(b, " %d", p->powers[i]);
    put(b, " %d %d %d %d %d\n", p->killcount, p->itemcount, p->secretcount, p->cmd.buttons, p->cheats);
    if (p->mo) snapshot(b, p->mo);
}

// ---------------------------------------------------------------- commands and queries
static int find_sound(const char *n) { for (int i = 1; i < NUMSFX; i++) if (!strcasecmp(S_sfx[i].name, n)) return i; return 0; }
static int find_sprite(const char *n) { for (int i = 0; sprnames[i]; i++) if (!strcasecmp(sprnames[i], n)) return i; return -1; }
static int good_state(int s) { return s >= 0 && s < NUMSTATES; }
static int good_type(int t) { return t >= 0 && t < IMPY_MAXTYPES && (t < NUMMOBJTYPES || wants[t]); }
// Doom I has no art for Doom II's things, and the renderer aborts on a missing sprite.
static int has_art(int t) {
    mobjinfo_t *i = &mobjinfo[t]; int s[] = { i->spawnstate, i->seestate, i->meleestate, i->missilestate, i->painstate, i->deathstate };
    for (int k = 0; k < 6; k++) if (s[k] && (states[s[k]].frame & FF_FRAMEMASK) >= sprites[states[s[k]].sprite].numframes) return 0;
    return 1;
}

static void move_plane(int s, int ceiling, fixed_t dest, fixed_t speed) {
    sector_t *sec = &sectors[s];
    if (sec->specialdata) return; // something else is moving it
    if (!ceiling) {
        if (dest == sec->floorheight) return;
        floormove_t *f = Z_Malloc(sizeof *f, PU_LEVSPEC, 0); memset(f, 0, sizeof *f); P_AddThinker(&f->thinker);
        f->thinker.function.acp1 = (actionf_p1)T_MoveFloor; f->type = raiseFloor; f->sector = sec; sec->specialdata = f;
        f->direction = dest > sec->floorheight ? 1 : -1; f->speed = speed; f->floordestheight = dest;
    } else {
        if (dest == sec->ceilingheight) return;
        ceiling_t *c = Z_Malloc(sizeof *c, PU_LEVSPEC, 0); memset(c, 0, sizeof *c); P_AddThinker(&c->thinker);
        c->thinker.function.acp1 = (actionf_p1)T_MoveCeiling; c->sector = sec; sec->specialdata = c; c->speed = speed; c->tag = -1;
        c->direction = dest > sec->ceilingheight ? 1 : -1; c->type = c->direction > 0 ? raiseToHighest : lowerToFloor; c->topheight = c->bottomheight = dest;
        P_AddActiveCeiling(c);
    }
}

static void command(char *l) {
    char w[16] = "", t[64] = ""; int a = 0, b = 0, c = 0, d = 0, e = 0, off = 0;
    if (sscanf(l, "%15s%n", w, &off) < 1) return;
    char *rest = l + off; if (*rest == ' ') rest++;
    if (!(own_turn && depth <= 1) && (!strcmp(w, "rm") || !strcmp(w, "pos"))) {
        mobj_t *m = thing(atoi(rest)); if (m && w[0] == 'r') m->flags &= ~MF_SPECIAL; // as good as gone: no second pickup
        add(&deferred, l, strlen(l)); add(&deferred, "\n", 1); return;
    }
    if (!strcmp(w, "msg")) { static char m[4][160]; static int k; k = (k + 1) & 3; snprintf(m[k], sizeof m[k], "%s", rest); players[consoleplayer].message = m[k]; return; }
    if (!strcmp(w, "snd")) { if (sscanf(rest, "%d %63s", &a, t) == 2) { int s = find_sound(t); if (s) S_StartSound(a ? thing(a) : NULL, s); else fprintf(stderr, "impy: no sound '%s'\n", t); } return; }
    if (!strcmp(w, "spr")) { mobj_t *m; if (sscanf(rest, "%d %63s %d %d", &a, t, &b, &c) == 4 && (m = thing(a))) { int s = find_sprite(t); if (s < 0) fprintf(stderr, "impy: no sprite '%s'\n", t); else if ((b & FF_FRAMEMASK) < sprites[s].numframes) { m->sprite = s; m->frame = b; m->tics = c; } } return; }
    if (sscanf(rest, "%d %d %d %d %d", &a, &b, &c, &d, &e) < 1) return;
    mobj_t *m = thing(a);
    if (!strcmp(w, "set") && m) switch (b) {
        case 0: m->angle = (angle_t)c; break;
        case 1: m->momx = c; break;
        case 2: m->momy = c; break;
        case 3: m->momz = c; break;
        case 4: m->health = c; if (m->player) m->player->health = c < 0 ? 0 : c; break;
        case 5: { int linked = MF_NOSECTOR | MF_NOBLOCKMAP; m->flags = (c & ~linked) | (m->flags & linked); break; }
        case 6: m->target = thing(c); break;
        case 7: m->tics = c; break;
        case 8: m->z = c; break;
        case 9: m->radius = c; break;
        case 10: m->height = c; break;
        case 11: m->reactiontime = c; break;
    }
    else if (!strcmp(w, "pos") && m) { P_UnsetThingPosition(m); m->x = b; m->y = c; P_SetThingPosition(m); m->floorz = m->subsector->sector->floorheight; m->ceilingz = m->subsector->sector->ceilingheight; m->z = d; if (m->player) m->player->viewz = d + m->player->viewheight; }
    else if (!strcmp(w, "rm") && m && !m->player) P_RemoveMobj(m);
    else if (!strcmp(w, "dmg") && m) P_DamageMobj(m, thing(b), thing(c), d);
    else if (!strcmp(w, "state") && m) {
        mobjinfo_t *i = m->info; int s[] = { i->spawnstate, i->seestate, i->meleestate, i->missilestate, i->painstate, i->deathstate, i->xdeathstate, i->raisestate };
        if (b >= 0 && b < 8 && s[b] && good_state(s[b]) && !(m->player && b >= 5)) P_SetMobjState(m, s[b]);
    }
    else if (!strcmp(w, "blast") && m) P_RadiusAttack(m, thing(b) ? thing(b) : m, c);
    else if (!strcmp(w, "noise") && m) P_NoiseAlert(m, m);
    else if (!strcmp(w, "pset") && a >= 0 && a < MAXPLAYERS) {
        player_t *p = &players[a];
        if (b == 0) { p->health = c; if (p->mo) p->mo->health = c; }
        else if (b == 1) { p->armorpoints = c; if (c && !p->armortype) p->armortype = 1; }
        else if (b == 2) p->armortype = c;
        else if (b == 3 && c >= 0 && c < NUMWEAPONS && p->weaponowned[c]) p->pendingweapon = c;
        else if (b == 4) p->killcount = c;
        else if (b == 5) p->cheats = c;
        else if (b >= 10 && b < 10 + NUMAMMO) p->ammo[b - 10] = c;
        else if (b >= 20 && b < 20 + NUMAMMO) p->maxammo[b - 20] = c;
        else if (b >= 30 && b < 30 + NUMPOWERS) p->powers[b - 30] = c;
        else if (b >= 40 && b < 40 + NUMWEAPONS) p->weaponowned[b - 40] = c;
        else if (b >= 60 && b < 60 + NUMCARDS) p->cards[b - 60] = c;
    }
    else if (!strcmp(w, "sec") && a >= 0 && a < numsectors) {
        if (b == 0) { sectors[a].floorheight = c; P_ChangeSector(&sectors[a], false); }
        else if (b == 1) { sectors[a].ceilingheight = c; P_ChangeSector(&sectors[a], false); }
        else if (b == 2) sectors[a].lightlevel = c;
        else if (b == 3) sectors[a].special = c;
    }
    else if (!strcmp(w, "plane") && a >= 0 && a < numsectors) move_plane(a, b, c, d);
    else if (!strcmp(w, "door")) { line_t ln; memset(&ln, 0, sizeof ln); ln.tag = a; EV_DoDoor(&ln, b); }
    else if (!strcmp(w, "exit")) { if (a) G_SecretExitLevel(); else G_ExitLevel(); }
}

static mobj_t *next_mobj(thinker_t **t) { while ((*t = (*t)->next) != &thinkercap) if ((*t)->function.acp1 == (actionf_p1)P_MobjThinker) return (mobj_t *)*t; return NULL; }
static mobj_t *spawn(int type, fixed_t x, fixed_t y, fixed_t z) {
    mobj_t *m = P_SpawnMobj(x, y, z, type | IMPY_EXACT);
    m->spawnpoint.x = x >> FRACBITS; m->spawnpoint.y = y >> FRACBITS; if (type < NUMMOBJTYPES) m->spawnpoint.type = mobjinfo[type].doomednum; m->spawnpoint.options = 7;
    return m;
}
static void query(char *l, buf_t *r) {
    char w[16] = ""; int a = 0, b = 0, c = 0, d = 0, e = 0, off = 0; add(r, "R ", 2);
    if (sscanf(l, "%15s%n", w, &off) < 1) return;
    sscanf(l + off, "%d %d %d %d %d", &a, &b, &c, &d, &e);
    mobj_t *m = thing(a);
    if (!strcmp(w, "get")) { if (m) snapshot(r, m); }
    else if (!strcmp(w, "player")) { if (a >= 0 && a < MAXPLAYERS && playeringame[a]) player_snapshot(r, a); }
    else if (!strcmp(w, "spawn")) { if (good_type(a) && !has_art(a)) put(r, "-"); else if (good_type(a) && gamestate == GS_LEVEL) { m = spawn(a, b, c, d); m->angle = (angle_t)e; if (m->flags & MF_COUNTKILL) totalkills++; if (m->flags & MF_COUNTITEM) totalitems++; snapshot(r, m); } }
    else if (!strcmp(w, "missile")) { mobj_t *t = thing(b); if (m && t && good_type(c) && !has_art(c)) put(r, "-"); else if (m && t && good_type(c)) { P_SpawnMissile(m, t, c); thinker_t *k = thinkercap.prev; if (k->function.acp1 == (actionf_p1)P_MobjThinker) snapshot(r, (mobj_t *)k); } }
    else if (!strcmp(w, "aim")) { if (m) { P_AimLineAttack(m, (angle_t)b, c); if (linetarget) snapshot(r, linetarget); } }
    else if (!strcmp(w, "shoot")) { if (m) { fixed_t s = P_AimLineAttack(m, (angle_t)b, c); mobj_t *t = linetarget; P_LineAttack(m, (angle_t)b, c, s, d); if (t && id_of(t)) snapshot(r, t); } }
    else if (!strcmp(w, "sight")) { mobj_t *t = thing(b); put(r, "%d", m && t && P_CheckSight(m, t)); }
    else if (!strcmp(w, "step")) put(r, "%d", m && P_TryMove(m, b, c));
    else if (!strcmp(w, "fits")) put(r, "%d", m && P_CheckPosition(m, b, c) && tmceilingz - tmfloorz >= m->height);
    else if (!strcmp(w, "give")) {
        player_t *p = &players[a & (MAXPLAYERS - 1)];
        if (p->mo && p->health > 0 && good_type(b) && has_art(b) && mobjinfo[b].flags & MF_SPECIAL) { m = spawn(b, p->mo->x, p->mo->y, p->mo->z); m->flags |= MF_DROPPED; m->impy_quiet = 1; P_TouchSpecialThing(m, p->mo); int left = m->thinker.function.acv != (actionf_v)(-1); if (left) P_RemoveMobj(m); put(r, "%d", !left); }
        else put(r, "0");
    }
    else if (!strcmp(w, "find")) { thinker_t *t = &thinkercap; while ((m = next_mobj(&t))) if ((a < 0 || m->type == a || m->base == a) && (!b || (m->flags & b)) && (!c || m->health > 0)) snapshot(r, m); }
    else if (!strcmp(w, "near")) { thinker_t *t = &thinkercap; mobj_t *o; if (m) while ((o = next_mobj(&t))) if (o != m && (!c || (o->flags & c)) && P_AproxDistance(o->x - m->x, o->y - m->y) <= b) snapshot(r, o); }
    else if (!strcmp(w, "tag")) { for (int i = 0; i < numsectors; i++) if (sectors[i].tag == a) put(r, "%d ", i); }
    else if (!strcmp(w, "secat")) put(r, "%d", (int)(R_PointInSubsector(a, b)->sector - sectors));
    else if (!strcmp(w, "sec")) { if (a >= 0 && a < numsectors) put(r, "%d %d %d %d %d %d", sectors[a].floorheight, sectors[a].ceilingheight, sectors[a].lightlevel, sectors[a].special, sectors[a].tag, sectors[a].specialdata != NULL); }
    else if (!strcmp(w, "level")) put(r, "%d %d %d %d %d %d %d %d %d", gameepisode, gamemap, gameskill, gamemode, leveltime, totalkills, totalitems, totalsecret, numsectors);
    else if (!strcmp(w, "random")) put(r, "%d", P_Random());
}

// Hold one conversation; returns the value of the closing ". value" line.
static void define(char *l);
static int converse(buf_t *m, int fallback, double patience, int handshake) {
    if (!alive) return fallback;
    int value = fallback; buf_t msg = {0}; add(&msg, m->p ? m->p : "", m->n);
    depth++;
    while (alive) {
        char *ans = say(msg.p, msg.n, patience); if (!ans) break;
        msg.n = 0; int done = 0;
        for (char *l = ans, *e; l && *l && alive; l = e) {
            e = strchr(l, '\n'); if (e) *e++ = 0;
            if (l[0] == '.') { if (l[1] == ' ') value = atoi(l + 2); done = 1; }
            else if (l[0] == '?') query(l + 2, &msg);
            else if (handshake) define(l);
            else command(l);
        }
        free(ans);
        if (done) break;
    }
    depth--; free(msg.p);
    return alive ? value : fallback;
}

// ---------------------------------------------------------------- registration
static void define(char *l) {
    int a, b, c, d, e, off = 0; char w[32] = "", t[64] = "";
    if (sscanf(l, "def %d %d %d %d %d", &a, &b, &c, &d, &e) == 5) {
        if (a < NUMMOBJTYPES || a >= IMPY_MAXTYPES || !good_type(b)) I_Error("impy: bad type definition: %s", l);
        mobjinfo[a] = mobjinfo[b]; impy_base[a] = impy_base[b]; mobjinfo[a].doomednum = d > 0 ? d : -1; wants[a] = e | WANT_EVENTS; missile[a] = missile[b];
        if (c >= 0) { if (has_art(a)) replaces[c] = a; else fprintf(stderr, "impy: this game has no pictures for the thing that should replace type %d; left alone\n", c); }
    } else if (sscanf(l, "prop %d %31s %63s", &a, w, t) == 3 && good_type(a)) {
        mobjinfo_t *i = &mobjinfo[a]; int v = atoi(t);
        static const struct { const char *n; size_t o; int kind; } F[] = {
            {"health", offsetof(mobjinfo_t, spawnhealth), 0}, {"speed", offsetof(mobjinfo_t, speed), 0}, {"radius", offsetof(mobjinfo_t, radius), 0}, {"height", offsetof(mobjinfo_t, height), 0},
            {"mass", offsetof(mobjinfo_t, mass), 0}, {"damage", offsetof(mobjinfo_t, damage), 0}, {"pain_chance", offsetof(mobjinfo_t, painchance), 0}, {"reaction_time", offsetof(mobjinfo_t, reactiontime), 0}, {"flags", offsetof(mobjinfo_t, flags), 0},
            {"see_sound", offsetof(mobjinfo_t, seesound), 1}, {"attack_sound", offsetof(mobjinfo_t, attacksound), 1}, {"pain_sound", offsetof(mobjinfo_t, painsound), 1}, {"death_sound", offsetof(mobjinfo_t, deathsound), 1}, {"active_sound", offsetof(mobjinfo_t, activesound), 1} };
        if (!strcmp(w, "missile")) { if (good_type(v) && has_art(v)) missile[a] = v; return; }
        if (!strcmp(w, "set_flags")) { i->flags |= v; return; }
        if (!strcmp(w, "clear_flags")) { i->flags &= ~v; return; }
        for (size_t k = 0; k < sizeof F / sizeof *F; k++) if (!strcmp(w, F[k].n)) {
            if (F[k].kind && !(v = find_sound(t))) { fprintf(stderr, "impy: no sound '%s'\n", t); return; }
            *(int *)((char *)i + F[k].o) = v; return;
        }
        fprintf(stderr, "impy: unknown property '%s'\n", w);
    } else if (sscanf(l, "sub %31s %n", w, &off) == 1) {
        if (!strcmp(w, "damage")) sub_damage = 1; else if (!strcmp(w, "use")) sub_line[0] = 1; else if (!strcmp(w, "cross")) sub_line[1] = 1; else if (!strcmp(w, "shoot")) sub_line[2] = 1;
        else if (!strcmp(w, "key")) sub_key[atoi(l + off) & 255] = 1;
    } else command(l);
}
static void at_exit(void) { stop(NULL); }
void Impy_Init(void) {
    for (int i = 0; i < IMPY_MAXTYPES; i++) { replaces[i] = missile[i] = -1; if (i < NUMMOBJTYPES) impy_base[i] = i; else mobjinfo[i].doomednum = -1; }
    reset_ids();
    int p = M_CheckParmWithArgs("-impy", 1); if (!p) return;
    const char *exe = getenv("IMPY"), *tmp = getenv("TMPDIR"); if (!exe) exe = "impy";
    snprintf(dir, sizeof dir, "%s/impy-doom-XXXXXX", tmp && strlen(tmp) < 40 ? tmp : "/tmp");
    if (!mkdtemp(dir)) I_Error("impy: cannot make a directory in %s: %s", dir, strerror(errno));
    snprintf(to_script, sizeof to_script, "%s/s", dir); snprintf(to_engine, sizeof to_engine, "%s/e", dir);
    if (mkfifo(to_script, 0600) || mkfifo(to_engine, 0600)) I_Error("impy: mkfifo: %s", strerror(errno));
    signal(SIGPIPE, SIG_IGN); fflush(NULL);
    child = fork();
    if (child == 0) {
        setpgid(0, 0); signal(SIGPIPE, SIG_DFL);
#ifdef __linux__
        prctl(PR_SET_PDEATHSIG, SIGKILL);
#endif
        setenv("IMPY_DOOM", dir, 1);
        execlp(exe, exe, "run", myargv[p + 1], (char *)NULL); fprintf(stderr, "impy: cannot run %s: %s\n", exe, strerror(errno)); _exit(127);
    }
    if (child < 0) I_Error("impy: fork: %s", strerror(errno));
    setpgid(child, child); atexit(at_exit); alive = 1;
    buf_t m = {0}; put(&m, "H %d %d %d", NUMMOBJTYPES, IMPY_MAXTYPES, gamemode);
    converse(&m, 0, 60, 1); free(m.p);
    if (alive) printf("impy: running %s\n", myargv[p + 1]); else I_Error("impy: %s did not start (does it end with run()?)", myargv[p + 1]);
}

// ---------------------------------------------------------------- hooks
#define PATIENCE 5
int Impy_Replace(int t) { return t < NUMMOBJTYPES && replaces[t] >= 0 ? replaces[t] : t; }
int Impy_Missile(mobj_t *s, int t) { return s && missile[s->type] >= 0 ? missile[s->type] : t; }
void Impy_Spawned(mobj_t *m) { if (alive && wants[m->type]) put(&events, "S %d %d\n", id_of(m), m->type); }
void Impy_Removed(mobj_t *m) {
    if (!m->impy_id) return;
    int s = m->impy_id & (SLOTS - 1); if (slots[s].mo != m) return;
    if (alive) put(&events, "R %d\n", m->impy_id);
    slots[s].mo = NULL; slots[s].gen++; freeslot[nfree++] = s; m->impy_id = 0;
}
void Impy_Killed(mobj_t *src, mobj_t *t) { if (alive && (wants[t->type] || t->player || t->flags & MF_COUNTKILL)) put(&events, "K %d %d\n", id_of(t), id_of(src)); }
static int ask_now(int fallback, buf_t *m) { int v = converse(m, fallback, PATIENCE, 0); free(m->p); return v; }
int Impy_Damage(mobj_t *t, mobj_t *i, mobj_t *s, int dmg) {
    if (!alive || depth > 8 || !(sub_damage || wants[t->type] & WANT_DAMAGE)) return dmg;
    buf_t m = {0}; put(&m, "D %d %d %d %d\n", id_of(t), id_of(i), id_of(s), dmg); snapshot(&m, t);
    int v = ask_now(dmg, &m);
    return t->thinker.function.acv == (actionf_v)(-1) || t->health <= 0 ? -1 : v;
}
int Impy_Touch(mobj_t *s, mobj_t *t) {
    if (!alive || s->impy_quiet || !(wants[s->type] & WANT_TOUCH)) return 0;
    buf_t m = {0}; put(&m, "O %d %d\n", id_of(s), id_of(t)); snapshot(&m, s);
    return ask_now(0, &m);
}
int Impy_Line(int how, line_t *l, mobj_t *t, int side) {
    if (!alive || !sub_line[how] || !t) return 0;
    buf_t m = {0}; put(&m, "N %d %d %d %d %d %d\n", how, (int)(l - lines), l->special, l->tag, id_of(t), side); snapshot(&m, t);
    return ask_now(0, &m);
}
int Impy_Key(event_t *ev) {
    if (!alive || ev->type != ev_keydown || gamestate != GS_LEVEL || !sub_key[ev->data1 & 255] || menuactive) return 0;
    put(&events, "Y %d\n", ev->data1 & 255); return 1;
}
void Impy_LevelStart(int ep, int map, int skill, int loaded) { reset_ids(); events.n = deferred.n = 0; if (alive) put(&events, "L %d %d %d %d\n", ep, map, skill, loaded); }
void Impy_LevelEnd(int secret) { buf_t m = {0}; if (!alive) return; put(&m, "E %d\n", secret); ask_now(0, &m); }
void Impy_Tic(void) {
    if (!alive) return;
    own_turn = 1;
    if (deferred.n) { buf_t d = deferred; deferred = (buf_t){0}; for (char *l = d.p, *e; *l; l = e) { e = strchr(l, '\n'); *e++ = 0; command(l); } free(d.p); }
    buf_t m = {0}; put(&m, "T %d\n", leveltime); player_snapshot(&m, consoleplayer);
    mobj_t *o; for (thinker_t *t = &thinkercap; (o = next_mobj(&t)); ) if (wants[o->type] & WANT_TICK && !o->player) snapshot(&m, o);
    if (events.n) { buf_t e = events; events = (buf_t){0}; add(&m, e.p, e.n); free(e.p); }
    ask_now(0, &m); own_turn = 0;
}
