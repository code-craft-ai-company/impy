// The part of the Impy bridge that has to be C: it reads and writes Doom's own structures and calls its functions.
// Everything else (the conversation with the script, ids, events, commands, type registration) is impy_doom.lpfree.
// Copyright (C) 2026. Licensed under the GNU GPL version 2 or later, like Doom itself.
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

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
extern void Impy_Stop(void);

// Loup passes every number as 64 bits and every address as an integer.
typedef long long num;
#define MO(a) ((mobj_t *)(size_t)(a))
#define ADDR(p) ((num)(size_t)(p))

// Constants and layouts that impy_doom.lpfree repeats.
_Static_assert(NUMMOBJTYPES == 137 && IMPY_MAXTYPES == 649 && MAXPLAYERS == 4, "types");
_Static_assert(NUMAMMO == 4 && NUMPOWERS == 6 && NUMWEAPONS == 9 && NUMCARDS == 6, "player");
_Static_assert(MF_SPECIAL == 1 && MF_NOSECTOR == 8 && MF_NOBLOCKMAP == 16 && MF_COUNTKILL == 0x400000, "flags");
#define AT(f, i) _Static_assert(offsetof(mobjinfo_t, f) == 4 * (i), #f)
AT(doomednum, 0); AT(spawnstate, 1); AT(spawnhealth, 2); AT(seestate, 3); AT(seesound, 4); AT(reactiontime, 5); AT(attacksound, 6); AT(painstate, 7);
AT(painchance, 8); AT(painsound, 9); AT(meleestate, 10); AT(missilestate, 11); AT(deathstate, 12); AT(xdeathstate, 13); AT(deathsound, 14); AT(speed, 15);
AT(radius, 16); AT(height, 17); AT(mass, 18); AT(damage, 19); AT(activesound, 20); AT(flags, 21); AT(raisestate, 22);
_Static_assert(sizeof(mobjinfo_t) == 4 * 23, "mobjinfo_t");

static int removed(mobj_t *m) { return m->thinker.function.acv == (actionf_v)(-1); }

// ---------------------------------------------------------------- the program
num eng_info(void) { return ADDR(mobjinfo); }
num eng_base(void) { return ADDR(impy_base); }
num eng_gamemode(void) { return gamemode; }
num eng_script(void) { int p = M_CheckParmWithArgs("-impy", 1); return p ? ADDR(myargv[p + 1]) : 0; }
void eng_fatal(num text) { I_Error("%s", (char *)(size_t)text); }
void eng_print(num text) { puts((char *)(size_t)text); }
void eng_flush(void) { fflush(NULL); }
void eng_at_exit(void) { atexit(Impy_Stop); }
void eng_message(num text) { players[consoleplayer].message = (char *)(size_t)text; }
num eng_find_sound(num name) { for (int i = 1; i < NUMSFX; i++) if (!strcasecmp(S_sfx[i].name, (char *)(size_t)name)) return i; return 0; }
num eng_find_sprite(num name) { for (int i = 0; sprnames[i]; i++) if (!strcasecmp(sprnames[i], (char *)(size_t)name)) return i; return -1; }
num eng_has_frame(num sprite, num frame) { return (frame & FF_FRAMEMASK) < sprites[sprite].numframes; }
num eng_state_drawn(num s) { return eng_has_frame(states[s].sprite, states[s].frame); }

// ---------------------------------------------------------------- things
num eng_id(num m) { return MO(m)->impy_id; }
void eng_set_id(num m, num id) { MO(m)->impy_id = id; }
num eng_removed(num m) { return removed(MO(m)); }
num eng_target(num m) { return ADDR(MO(m)->target); }
void eng_thing(num a, int *o) {
    mobj_t *m = MO(a); int v[] = { m->type, m->x, m->y, m->z, (int)m->angle, m->momx, m->momy, m->momz, m->health, m->flags, m->tics, m->radius, m->height, m->player != NULL, m->base, m->impy_quiet };
    memcpy(o, v, sizeof v);
}
num eng_next(num a) { // the first thing, or the one after `a`
    thinker_t *t = a ? &MO(a)->thinker : &thinkercap;
    while ((t = t->next) != &thinkercap) if (t->function.acp1 == (actionf_p1)P_MobjThinker) return ADDR(t);
    return 0;
}
void eng_set(num a, num what, num v) {
    mobj_t *m = MO(a);
    switch (what) {
        case 0: m->angle = (angle_t)v; break;
        case 1: m->momx = v; break;
        case 2: m->momy = v; break;
        case 3: m->momz = v; break;
        case 4: m->health = v; if (m->player) m->player->health = v < 0 ? 0 : v; break;
        case 5: { int linked = MF_NOSECTOR | MF_NOBLOCKMAP; m->flags = (v & ~linked) | (m->flags & linked); break; }
        case 6: m->target = MO(v); break;
        case 7: m->tics = v; break;
        case 8: m->z = v; break;
        case 9: m->radius = v; break;
        case 10: m->height = v; break;
        case 11: m->reactiontime = v; break;
    }
}
void eng_no_pickup(num m) { MO(m)->flags &= ~MF_SPECIAL; }
void eng_sprite(num m, num sprite, num frame, num tics) { MO(m)->sprite = sprite; MO(m)->frame = frame; MO(m)->tics = tics; }
void eng_state(num m, num s) { P_SetMobjState(MO(m), s); }
void eng_move(num a, num x, num y, num z) {
    mobj_t *m = MO(a); P_UnsetThingPosition(m); m->x = x; m->y = y; P_SetThingPosition(m);
    m->floorz = m->subsector->sector->floorheight; m->ceilingz = m->subsector->sector->ceilingheight; m->z = z;
    if (m->player) m->player->viewz = z + m->player->viewheight;
}
// Doom frees a thing without asking who still aims at it, since it hardly ever removes a live one. A script may, so nobody keeps the
// address, and monsters that lose their target look for another one.
static void forget(mobj_t *m) {
    for (int i = 0; i < numsectors; i++) if (sectors[i].soundtarget == m) sectors[i].soundtarget = NULL;
    for (int i = 0; i < MAXPLAYERS; i++) if (players[i].attacker == m) players[i].attacker = NULL;
    for (thinker_t *t = thinkercap.next; t != &thinkercap; t = t->next) if (t->function.acp1 == (actionf_p1)P_MobjThinker) {
        mobj_t *o = (mobj_t *)t; if (o->tracer == m) o->tracer = NULL;
        if (o == m || o->target != m) continue;
        o->target = NULL;
        if (!o->player && o->health > 0 && o->info->seestate && o->info->spawnstate) P_SetMobjState(o, o->info->spawnstate);
    }
}
void eng_remove(num m) { forget(MO(m)); P_RemoveMobj(MO(m)); }
void eng_damage(num m, num inflictor, num source, num n) { P_DamageMobj(MO(m), MO(inflictor), MO(source), n); }
void eng_blast(num m, num source, num n) { P_RadiusAttack(MO(m), MO(source), n); }
void eng_noise(num m) { P_NoiseAlert(MO(m), MO(m)); }
void eng_sound(num m, num s) { S_StartSound(MO(m), s); }
static mobj_t *spawn(int type, fixed_t x, fixed_t y, fixed_t z) {
    mobj_t *m = P_SpawnMobj(x, y, z, type | IMPY_EXACT);
    m->spawnpoint.x = x >> FRACBITS; m->spawnpoint.y = y >> FRACBITS; if (type < NUMMOBJTYPES) m->spawnpoint.type = mobjinfo[type].doomednum; m->spawnpoint.options = 7;
    return m;
}
num eng_spawn(num type, num x, num y, num z, num angle) {
    if (gamestate != GS_LEVEL) return 0;
    mobj_t *m = spawn(type, x, y, z); m->angle = (angle_t)angle;
    if (m->flags & MF_COUNTKILL) totalkills++;
    if (m->flags & MF_COUNTITEM) totalitems++;
    return ADDR(m);
}
num eng_missile(num m, num t, num type) {
    if (!mobjinfo[Impy_Missile(MO(m), type)].speed) return 0; // P_SpawnMissile divides by it
    P_SpawnMissile(MO(m), MO(t), type); thinker_t *k = thinkercap.prev;
    return k->function.acp1 == (actionf_p1)P_MobjThinker ? ADDR(k) : 0;
}
num eng_aim(num m, num angle, num range) { P_AimLineAttack(MO(m), (angle_t)angle, range); return ADDR(linetarget); }
num eng_shoot(num m, num angle, num range, num damage) {
    fixed_t s = P_AimLineAttack(MO(m), (angle_t)angle, range); mobj_t *t = linetarget;
    P_LineAttack(MO(m), (angle_t)angle, range, s, damage); return ADDR(t);
}
num eng_sight(num m, num t) { return P_CheckSight(MO(m), MO(t)); }
num eng_step(num m, num x, num y) { return P_TryMove(MO(m), x, y); }
num eng_fits(num m, num x, num y) { return P_CheckPosition(MO(m), x, y) && tmceilingz - tmfloorz >= MO(m)->height; }
num eng_distance(num a, num b) { return P_AproxDistance(MO(a)->x - MO(b)->x, MO(a)->y - MO(b)->y); }

// ---------------------------------------------------------------- a move, shot or blast in progress
// Doom keeps these in globals. A script that is asked in the middle of one may start another, so they are put back afterwards.
extern fixed_t tmbbox[4], tmx, tmy, tmdropoffz, bestslidefrac, secondslidefrac, tmxmove, tmymove, shootz, attackrange, aimslope, topslope, bottomslope;
extern mobj_t *tmthing, *slidemo, *shootthing, *usething, *bombsource, *bombspot;
extern line_t *bestslideline, *secondslideline;
extern int tmflags, la_damage, bombdamage, ptflags;
extern boolean crushchange, nofit, earlyout;
#define G(x) { &x, sizeof x }
static const struct { void *at; size_t size; } move_globals[] = {
    G(tmbbox), G(tmthing), G(tmflags), G(tmx), G(tmy), G(floatok), G(tmfloorz), G(tmceilingz), G(tmdropoffz), G(ceilingline), G(spechit), G(numspechit),
    G(bestslidefrac), G(secondslidefrac), G(bestslideline), G(secondslideline), G(slidemo), G(tmxmove), G(tmymove),
    G(linetarget), G(shootthing), G(shootz), G(la_damage), G(attackrange), G(aimslope), G(topslope), G(bottomslope), G(usething),
    G(bombsource), G(bombspot), G(bombdamage), G(crushchange), G(nofit),
    G(opentop), G(openbottom), G(openrange), G(lowfloor), G(intercepts), G(intercept_p), G(trace), G(earlyout), G(ptflags) };
#define EACH(x, i) for (size_t i = 0; i < sizeof x / sizeof *x; i++)
num eng_hold(void) {
    size_t n = 0; EACH(move_globals, i) n += move_globals[i].size;
    char *kept = malloc(n), *p = kept; if (!kept) I_Error("impy: out of memory");
    EACH(move_globals, i) { memcpy(p, move_globals[i].at, move_globals[i].size); p += move_globals[i].size; }
    return ADDR(kept);
}
void eng_release(num kept) {
    char *p = (char *)(size_t)kept;
    EACH(move_globals, i) { memcpy(move_globals[i].at, p, move_globals[i].size); p += move_globals[i].size; }
    free((char *)(size_t)kept);
}

// ---------------------------------------------------------------- players
num eng_console_player(void) { return consoleplayer; }
num eng_player(num n, int *o) { // the player's numbers in protocol order; the thing it moves
    player_t *p = &players[n]; int own = 0, keys = 0, k = 0;
    if (!playeringame[n]) return -1;
    for (int i = 0; i < NUMWEAPONS; i++) own |= !!p->weaponowned[i] << i;
    for (int i = 0; i < NUMCARDS; i++) keys |= !!p->cards[i] << i;
    o[k++] = p->health; o[k++] = p->armorpoints; o[k++] = p->armortype; o[k++] = p->readyweapon; o[k++] = own; o[k++] = keys;
    for (int i = 0; i < NUMAMMO; i++) { o[k++] = p->ammo[i]; o[k++] = p->maxammo[i]; }
    for (int i = 0; i < NUMPOWERS; i++) o[k++] = p->powers[i];
    o[k++] = p->killcount; o[k++] = p->itemcount; o[k++] = p->secretcount; o[k++] = p->cmd.buttons; o[k++] = p->cheats;
    return ADDR(p->mo);
}
void eng_player_set(num a, num b, num c) {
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
    else if (b >= 40 && b < 40 + NUMWEAPONS) p->weaponowned[b - 40] = c != 0; // the status bar picks a picture by this number
    else if (b >= 60 && b < 60 + NUMCARDS) p->cards[b - 60] = c != 0;
}
num eng_give(num a, num type) {
    player_t *p = &players[a]; if (!p->mo || p->health <= 0) return 0;
    mobj_t *m = spawn(type, p->mo->x, p->mo->y, p->mo->z); m->flags |= MF_DROPPED; m->impy_quiet = 1;
    P_TouchSpecialThing(m, p->mo); int left = !removed(m); if (left) P_RemoveMobj(m);
    return !left;
}

// ---------------------------------------------------------------- the level
num eng_random(void) { return P_Random(); }
num eng_sectors(void) { return numsectors; }
num eng_sector_at(num x, num y) { return R_PointInSubsector(x, y)->sector - sectors; }
void eng_level(int *o) { int v[] = { gameepisode, gamemap, gameskill, gamemode, leveltime, totalkills, totalitems, totalsecret, numsectors }; memcpy(o, v, sizeof v); }
void eng_sector(num s, int *o) { sector_t *c = &sectors[s]; int v[] = { c->floorheight, c->ceilingheight, c->lightlevel, c->special, c->tag, c->specialdata != NULL }; memcpy(o, v, sizeof v); }
void eng_sector_set(num a, num b, num c) {
    if (b == 0) { sectors[a].floorheight = c; P_ChangeSector(&sectors[a], false); }
    else if (b == 1) { sectors[a].ceilingheight = c; P_ChangeSector(&sectors[a], false); }
    else if (b == 2) sectors[a].lightlevel = c;
    else if (b == 3) sectors[a].special = c;
}
void eng_plane(num s, num ceiling, num to, num speed) {
    sector_t *sec = &sectors[s]; fixed_t dest = to;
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
void eng_door(num tag, num kind) { line_t ln; memset(&ln, 0, sizeof ln); ln.tag = tag; EV_DoDoor(&ln, kind); }
void eng_exit(num secret) { if (secret) G_SecretExitLevel(); else G_ExitLevel(); }
void eng_line(line_t *l, int *o) { o[0] = l - lines; o[1] = l->special; o[2] = l->tag; }
num eng_key(event_t *ev) { return ev->type == ev_keydown && gamestate == GS_LEVEL && !menuactive ? ev->data1 & 255 : -1; }
