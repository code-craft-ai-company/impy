// Impy scripting bridge for doomgeneric.
// Copyright (C) 2026. Licensed under the GNU GPL version 2 or later, like Doom itself.
#ifndef IMPY_DOOM_H
#define IMPY_DOOM_H
#include "d_event.h"
#include "p_mobj.h"
#include "r_defs.h"

// Written in Loup, in impy_doom.lpfree.
void Impy_Init(void);                       // start the script named by -impy and register its types
void Impy_LevelStart(int episode, int map, int skill, int loaded); // loaded: from a saved game
void Impy_LevelEnd(int secret);
void Impy_Tic(void);                        // one conversation per game tic
int  Impy_Replace(int type);                // the type that really spawns
int  Impy_Missile(mobj_t *source, int type);
void Impy_Spawned(mobj_t *mo);
void Impy_Removed(mobj_t *mo);
void Impy_Killed(mobj_t *source, mobj_t *target);
int  Impy_Damage(mobj_t *target, mobj_t *inflictor, mobj_t *source, int damage); // new damage, < 0: ignore the hit
int  Impy_Touch(mobj_t *special, mobj_t *toucher);  // nonzero: the script handled the pickup
int  Impy_Line(int how, line_t *line, mobj_t *thing, int side); // 0 use, 1 cross, 2 shoot; nonzero: handled
int  Impy_Key(event_t *ev);
#endif
