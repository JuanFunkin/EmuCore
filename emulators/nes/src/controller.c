#include "controller.h"
#include <stdio.h>
#include <string.h>
#include "gamepad.h"
#ifdef __ANDROID__
#include "touchpad.h"
#endif


void init_joypad(struct JoyPad* joyPad, uint8_t player){
    joyPad->status = 0;
    joyPad->reg = 0;
    joyPad->player = player;
}

uint8_t read_joypad(struct JoyPad* joyPad){
    uint8_t val = joyPad->reg & 1;
    joyPad->reg >>= 1;
    // refill BIT 7 with 1
    joyPad->reg |= 0x80;
    return val;
}


/* Keyboard bindings. Defaults can be overridden with "nes-controls.ini" next to the
 * executable, one "Name=Key" per line, e.g.  A=J  /  Start=Return  /  Select=Right Shift.
 * Key names are SDL key names (SDL_GetKeyFromName). Names: A B Start Select Up Down Left
 * Right TurboA TurboB. */
static const struct { const char* name; uint16_t pad; SDL_Keycode def; } key_table[] = {
    {"Right", RIGHT, SDLK_RIGHT}, {"Left", LEFT, SDLK_LEFT}, {"Down", DOWN, SDLK_DOWN},
    {"Up", UP, SDLK_UP}, {"Start", START, SDLK_RETURN}, {"Select", SELECT, SDLK_RSHIFT},
    {"A", BUTTON_A, SDLK_J}, {"B", BUTTON_B, SDLK_K}, {"TurboB", TURBO_B, SDLK_L},
    {"TurboA", TURBO_A, SDLK_H},
};
#define KEY_COUNT (sizeof(key_table) / sizeof(key_table[0]))
static SDL_Keycode key_map[KEY_COUNT];
static int key_map_ready = 0;

static void load_key_map(void) {
    for (size_t i = 0; i < KEY_COUNT; i++) key_map[i] = key_table[i].def;
    key_map_ready = 1;
#ifndef __ANDROID__
    const char* base = SDL_GetBasePath();
    if (!base) return;
    char path[1024];
    SDL_snprintf(path, sizeof(path), "%snes-controls.ini", base);
    FILE* f = fopen(path, "r");
    if (!f) return;
    char line[256];
    while (fgets(line, sizeof(line), f)) {
        char* eq = strchr(line, '=');
        if (!eq || line[0] == '#' || line[0] == ';') continue;
        *eq = 0;
        char* val = eq + 1;
        size_t n = strlen(val);
        while (n && (val[n - 1] == '\n' || val[n - 1] == '\r' || val[n - 1] == ' ')) val[--n] = 0;
        while (*val == ' ') val++;
        char* name = line;
        while (*name == ' ') name++;
        size_t m = strlen(name);
        while (m && name[m - 1] == ' ') name[--m] = 0;
        SDL_Keycode k = SDL_GetKeyFromName(val);
        if (k == SDLK_UNKNOWN) continue;
        for (size_t i = 0; i < KEY_COUNT; i++)
            if (SDL_strcasecmp(name, key_table[i].name) == 0) key_map[i] = k;
    }
    fclose(f);
#endif
}

void keyboard_mapper(struct JoyPad* joyPad, SDL_Event* event){
    uint16_t key = 0;
    if (!key_map_ready) load_key_map();
    for (size_t i = 0; i < KEY_COUNT; i++) {
        if (event->key.key == key_map[i]) { key = key_table[i].pad; break; }
    }
    if(event->type == SDL_EVENT_KEY_UP) {
        joyPad->status &= ~key;
        if(key == TURBO_A) {
            // clear button A
            joyPad->status &= ~BUTTON_A;
        }
        if(key == TURBO_B) {
            // clear button B
            joyPad->status &= ~BUTTON_B;
        }
    } else if(event->type == SDL_EVENT_KEY_DOWN) {
        joyPad->status |= key;
        if(key == TURBO_A) {
            // set button A
            joyPad->status |= BUTTON_A;
        }
        if(key == TURBO_B) {
            // set button B
            joyPad->status |= BUTTON_B;
        }
    }
}

void update_joypad(struct JoyPad* joyPad, SDL_Event* event){
#ifdef __ANDROID__
    ANDROID_TOUCHPAD_MAPPER(joyPad, event);
#endif
    keyboard_mapper(joyPad, event);
    gamepad_mapper(joyPad, event);
}

void turbo_trigger(struct JoyPad* joyPad){
    // toggle BUTTON_A AND BUTTON_B if TURBO_A and TURBO_B are set respectively
    joyPad->status ^= joyPad->status >> 8;
}