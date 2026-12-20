/* Battle Bridge TRE ES 3.1 — ver bridge.h.
 * Port de tools/tre_pokemon.py y tools/tre_battle.py (verificado byte a byte por tests). */
#include "bridge.h"
#include "charmap.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---- direcciones verificadas (ver out/offsets_es31.json) ---------------- */
#define ROM_BASE 0x08000000u
#define A_SPECIES_INFO 0x089758C0u
#define SPECIES_STRIDE 0xA8u
#define SPECIES_COUNT 1699u
#define A_MOVES_INFO 0x08939A4Cu
#define MOVE_STRIDE 0x3Cu
#define MOVE_COUNT 935u
#define A_ITEMS_INFO 0x088D17ECu
#define ITEM_STRIDE 0x2Cu
#define ITEM_COUNT 1049u
#define A_ABILITIES_INFO 0x08E65B68u
#define ABILITY_STRIDE 0x1Cu
#define ABILITY_COUNT 320u
#define A_EXP_TABLES 0x08A2A84Cu
#define EXP_STRIDE (151u * 4u)
#define A_SUBSTRUCT_OFFSETS 0x08975588u

#define G_MAIN 0x03005CCCu
#define G_BATTLER_CTRL_FUNCS 0x03002EA8u
#define G_BATTLE_TYPE_FLAGS 0x020000A8u
#define G_BATTLE_OUTCOME 0x02000122u
#define G_BATTLE_ENVIRONMENT 0x02000320u
#define G_ACTION_CURSOR 0x020003D4u
#define G_DEBUG_AI_FLAGS 0x02000BA0u
#define G_IS_DEBUG_BATTLE 0x02000BA8u
#define G_PLAYER_PARTY_COUNT 0x02039369u
#define G_ENEMY_PARTY_COUNT 0x0203936Au
#define G_ENEMY_PARTY 0x02039370u
#define G_PLAYER_PARTY 0x020395C8u
#define CB2_INIT_BATTLE 0x08079658u
#define HANDLE_INPUT_CHOOSE_ACTION 0x0805500Cu

#define MAX_LEVEL 150
#define SHINY_THRESHOLD 8192u
#define LANGUAGE_SPANISH 7
#define VERSION_EMERALD 3
#define BALL_POKE 1
#define BATTLE_TYPE_DOUBLE 1u
#define BATTLE_TYPE_TRAINER 8u
#define JOYPAD_A 8

static const char *const ROM_SHA1 = "32d9e438ab791a0477fffe9f1cca750cab5a4a80";

/* ---- utilidades ROM -------------------------------------------------------- */
static int rom_ok(uint32_t size, uint32_t addr, uint32_t n) {
    return addr >= ROM_BASE && addr - ROM_BASE + n <= size;
}
static uint8_t R8(const uint8_t *rom, uint32_t a) { return rom[a - ROM_BASE]; }
static uint16_t R16(const uint8_t *rom, uint32_t a) { const uint8_t *p = rom + (a - ROM_BASE); return (uint16_t)(p[0] | p[1] << 8); }
static uint32_t R32(const uint8_t *rom, uint32_t a) {
    const uint8_t *p = rom + (a - ROM_BASE);
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static void put16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void put32(uint8_t *p, uint32_t v) { put16(p, (uint16_t)v); put16(p + 2, (uint16_t)(v >> 16)); }
static uint32_t get32(const uint8_t *p) { return (uint32_t)p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

/* ---- texto GBA <-> UTF-8 -------------------------------------------------- */
typedef struct { char *p; size_t len, cap; } sbuf;
static void sb_put(sbuf *b, const char *s, size_t n) {
    if (b->len + n + 1 > b->cap) {
        b->cap = (b->cap + n + 1) * 2;
        b->p = (char *)realloc(b->p, b->cap);
    }
    memcpy(b->p + b->len, s, n);
    b->len += n;
    b->p[b->len] = 0;
}
static void sb_str(sbuf *b, const char *s) { sb_put(b, s, strlen(s)); }
static void sb_fmt(sbuf *b, const char *fmt, long long v) { char t[32]; snprintf(t, sizeof t, fmt, v); sb_str(b, t); }

/* Decodifica igual que tre_rom.decode (códigos de control mínimos). */
static void gba_decode(sbuf *b, const uint8_t *raw, size_t n) {
    static const uint8_t ext[0x15] = {0,1,1,1,3,1,1,0,1,0,0,2,1,1,1,1,2,1,1,1,1};
    for (size_t i = 0; i < n; i++) {
        uint8_t c = raw[i];
        if (c == 0xFF) break;
        if (c == 0xFE || c == 0xFA || c == 0xFB) sb_str(b, "\n");
        else if (c == 0xFD) { i++; if (i < n) sb_fmt(b, "{%lld}", raw[i]); }
        else if (c == 0xFC) { i++; uint8_t code = i < n ? raw[i] : 0; i += code < sizeof ext ? ext[code] : 0; }
        else if (c == 0xF7) i++;
        else sb_str(b, TB_CHARMAP[c][0] ? TB_CHARMAP[c] : "?");
    }
}
static void rom_text(sbuf *b, const uint8_t *rom, uint32_t size, uint32_t addr, size_t maxlen) {
    if (!rom_ok(size, addr, 1)) return;
    size_t n = size - (addr - ROM_BASE);
    gba_decode(b, rom + (addr - ROM_BASE), n < maxlen ? n : maxlen);
}

/* UTF-8 -> GBA. Para cada carácter usa el código más bajo que lo representa
 * (mismo criterio que tre_rom.encode). Devuelve nº de caracteres o -1. */
static int gba_encode(const char *s, uint8_t *out, int maxchars) {
    int n = 0;
    while (*s) {
        int clen = 1;
        unsigned char c = (unsigned char)*s;
        if (c >= 0xF0) clen = 4; else if (c >= 0xE0) clen = 3; else if (c >= 0xC0) clen = 2;
        int code = -1;
        for (int k = 0; k < 256; k++) {
            const char *m = TB_CHARMAP[k];
            if ((int)strlen(m) == clen && memcmp(m, s, (size_t)clen) == 0) { code = k; break; }
        }
        if (code < 0 || n >= maxchars) return -1;
        out[n++] = (uint8_t)code;
        s += clen;
    }
    return n;
}
static int encode_fixed(const char *s, uint8_t *out, int length) {
    uint8_t tmp[64];
    int n = gba_encode(s, tmp, length);
    if (n < 0) return -1;
    memset(out, 0xFF, (size_t)length);
    memcpy(out, tmp, (size_t)n);
    return n;
}

/* ---- SHA-1 ---------------------------------------------------------------- */
#define ROL(v, b) (((v) << (b)) | ((v) >> (32 - (b))))
static void sha1_block(uint32_t h[5], const uint8_t *p) {
    uint32_t w[80], a = h[0], b = h[1], c = h[2], d = h[3], e = h[4];
    for (int i = 0; i < 16; i++) w[i] = (uint32_t)p[4*i] << 24 | p[4*i+1] << 16 | p[4*i+2] << 8 | p[4*i+3];
    for (int i = 16; i < 80; i++) w[i] = ROL(w[i-3] ^ w[i-8] ^ w[i-14] ^ w[i-16], 1);
    for (int i = 0; i < 80; i++) {
        uint32_t f, k;
        if (i < 20) { f = (b & c) | (~b & d); k = 0x5A827999; }
        else if (i < 40) { f = b ^ c ^ d; k = 0x6ED9EBA1; }
        else if (i < 60) { f = (b & c) | (b & d) | (c & d); k = 0x8F1BBCDC; }
        else { f = b ^ c ^ d; k = 0xCA62C1D6; }
        uint32_t t = ROL(a, 5) + f + e + k + w[i];
        e = d; d = c; c = ROL(b, 30); b = a; a = t;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e;
}
void tb_sha1(const uint8_t *data, size_t len, uint8_t out[20]) {
    uint32_t h[5] = {0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0};
    size_t i = 0;
    for (; i + 64 <= len; i += 64) sha1_block(h, data + i);
    uint8_t blk[128] = {0};
    size_t rem = len - i;
    memcpy(blk, data + i, rem);
    blk[rem] = 0x80;
    size_t tot = rem + 1 + 8 <= 64 ? 64 : 128;
    uint64_t bits = (uint64_t)len * 8;
    for (int k = 0; k < 8; k++) blk[tot - 1 - k] = (uint8_t)(bits >> (8 * k));
    sha1_block(h, blk);
    if (tot == 128) sha1_block(h, blk + 64);
    for (int k = 0; k < 20; k++) out[k] = (uint8_t)(h[k / 4] >> (24 - 8 * (k % 4)));
}
int tb_check_rom(const uint8_t *rom, uint32_t size) {
    uint8_t d[20];
    char hex[41];
    tb_sha1(rom, size, d);
    for (int i = 0; i < 20; i++) snprintf(hex + 2 * i, 3, "%02x", d[i]);
    return strcmp(hex, ROM_SHA1) == 0;
}
void tb_free(void *p) { free(p); }

/* ---- catálogo --------------------------------------------------------------- */
static uint32_t sp_addr(uint32_t s) { return A_SPECIES_INFO + s * SPECIES_STRIDE; }
static uint32_t mv_addr(uint32_t m) { return A_MOVES_INFO + m * MOVE_STRIDE; }
static uint32_t it_addr(uint32_t i) { return A_ITEMS_INFO + i * ITEM_STRIDE; }

static void json_str(sbuf *b, const char *s) {
    sb_str(b, "\"");
    for (; *s; s++) {
        if (*s == '"' || *s == '\\') { char t[3] = {'\\', *s, 0}; sb_str(b, t); }
        else if (*s == '\n') sb_str(b, " ");
        else sb_put(b, s, 1);
    }
    sb_str(b, "\"");
}
static void json_rom_text(sbuf *b, const uint8_t *rom, uint32_t size, uint32_t addr, size_t maxlen) {
    sbuf t = {0};
    sb_str(&t, "");
    rom_text(&t, rom, size, addr, maxlen);
    json_str(b, t.p);
    free(t.p);
}
static int species_named(const uint8_t *rom, uint32_t s) {
    const uint8_t *n = rom + (sp_addr(s) + 0x2C - ROM_BASE);
    if (n[0] == 0xFF) return 0;
    for (int i = 0; i < 13 && n[i] != 0xFF; i++) if (n[i] != 0xAC) return 1;  /* '?' */
    return 0;
}
static void json_u16_list(sbuf *b, const uint8_t *rom, uint32_t size, uint32_t ptr, int stride, int limit) {
    int first = 1;
    for (int k = 0; rom_ok(size, ptr, 2) && k < limit; k++, ptr += (uint32_t)stride) {
        uint16_t v = R16(rom, ptr);
        if (v == 0xFFFF) break;
        if (!first) sb_str(b, ",");
        sb_fmt(b, "%lld", v);
        first = 0;
    }
}

char *tb_catalog_json(const uint8_t *rom, uint32_t size) {
    if (size < 0x01000000) return NULL;
    sbuf b = {0};
    sb_str(&b, "{\"species\":[");
    int first = 1;
    for (uint32_t s = 1; s < SPECIES_COUNT; s++) {
        if (!species_named(rom, s)) continue;
        uint32_t a = sp_addr(s);
        if (!first) sb_str(&b, ",");
        first = 0;
        sb_fmt(&b, "{\"id\":%lld,\"name\":", s);
        json_rom_text(&b, rom, size, a + 0x2C, 13);
        sb_str(&b, ",\"bs\":[");
        for (int k = 0; k < 6; k++) { if (k) sb_str(&b, ","); sb_fmt(&b, "%lld", R8(rom, a + (uint32_t)k)); }
        sb_fmt(&b, "],\"types\":[%lld", R8(rom, a + 6));
        if (R8(rom, a + 7) != R8(rom, a + 6)) sb_fmt(&b, ",%lld", R8(rom, a + 7));
        sb_str(&b, "],\"abilities\":[");
        for (int k = 0; k < 3; k++) { if (k) sb_str(&b, ","); sb_fmt(&b, "%lld", R16(rom, a + 0x18 + 2u * (uint32_t)k)); }
        sb_fmt(&b, "],\"gender\":%lld", R8(rom, a + 0x12));
        sb_fmt(&b, ",\"mega\":%lld", (R32(rom, a + 0x88) >> 5) & 1);
        /* movimientos aprendibles: nivel + MT/tutor + huevo */
        sb_str(&b, ",\"lvl\":[");
        uint32_t p = R32(rom, a + 0x90);
        for (int k = 0, f2 = 1; rom_ok(size, p, 4) && k < 400; k++, p += 4) {
            if (R16(rom, p) == 0xFFFF) break;
            if (!f2) sb_str(&b, ",");
            sb_fmt(&b, "%lld", R16(rom, p));
            f2 = 0;
        }
        sb_str(&b, "],\"tm\":[");
        json_u16_list(&b, rom, size, R32(rom, a + 0x94), 2, 1000);
        sb_str(&b, "],\"egg\":[");
        json_u16_list(&b, rom, size, R32(rom, a + 0x98), 2, 200);
        sb_str(&b, "]}");
    }
    sb_str(&b, "],\"moves\":[");
    for (uint32_t m = 1; m < MOVE_COUNT; m++) {
        uint32_t a = mv_addr(m);
        uint16_t w1 = R16(rom, a + 0x0A), w2 = R16(rom, a + 0x0C);
        int pr = (int)(R32(rom, a + 0x14) & 0xF);
        if (pr & 8) pr -= 16;
        if (m > 1) sb_str(&b, ",");
        sb_fmt(&b, "{\"id\":%lld,\"name\":", m);
        json_rom_text(&b, rom, size, R32(rom, a), 64);
        sb_fmt(&b, ",\"type\":%lld", w1 & 0x1F);
        sb_fmt(&b, ",\"cat\":%lld", (w1 >> 5) & 3);
        sb_fmt(&b, ",\"pow\":%lld", w1 >> 7);
        sb_fmt(&b, ",\"acc\":%lld", w2 & 0x7F);
        sb_fmt(&b, ",\"pp\":%lld", R8(rom, a + 0x0E));
        sb_fmt(&b, ",\"prio\":%lld}", pr);
    }
    sb_str(&b, "],\"items\":[");
    first = 1;
    for (uint32_t i = 1; i < ITEM_COUNT && i < 2048; i++) {
        uint32_t np = R32(rom, it_addr(i) + 0x14);
        if (!rom_ok(size, np, 1)) continue;
        if (!first) sb_str(&b, ",");
        first = 0;
        sb_fmt(&b, "{\"id\":%lld,\"name\":", i);
        json_rom_text(&b, rom, size, np, 64);
        sb_str(&b, "}");
    }
    sb_str(&b, "],\"abilities\":[");
    for (uint32_t i = 1; i < ABILITY_COUNT; i++) {
        if (i > 1) sb_str(&b, ",");
        sb_fmt(&b, "{\"id\":%lld,\"name\":", i);
        json_rom_text(&b, rom, size, A_ABILITIES_INFO + i * ABILITY_STRIDE, 17);
        sb_str(&b, "}");
    }
    sb_str(&b, "]}");
    return b.p;
}

/* ---- serializador ------------------------------------------------------------- */
static const uint8_t SUBSTRUCT_OFFSETS[4][24] = {
    {0,0,0,0,0,0,1,1,2,3,2,3,1,1,2,3,2,3,1,1,2,3,2,3},
    {1,1,2,3,2,3,0,0,0,0,0,0,2,3,1,1,3,2,2,3,1,1,3,2},
    {2,3,1,1,3,2,2,3,1,1,3,2,0,0,0,0,0,0,3,2,3,2,1,1},
    {3,2,3,2,1,1,3,2,3,2,1,1,3,2,3,2,1,1,0,0,0,0,0,0},
};
static void set_err(char *err, size_t n, const char *msg) { if (err && n) snprintf(err, n, "%s", msg); }

static uint32_t choose_personality(const uint8_t *rom, const tb_spec *s) {
    uint8_t ratio = R8(rom, sp_addr(s->species) + 0x12);
    uint32_t ot = 0x0001E240u;
    uint32_t x = (((uint32_t)s->species << 16) ^ s->seed ^ 0x5EEDu);
    if (!x) x = 0x5EED;
    for (int i = 0; i < 2000000; i++) {
        x ^= x << 13; x ^= x >> 17; x ^= x << 5;
        uint32_t pid = x;
        if (pid % 25 != s->nature) continue;
        uint32_t sv = (ot >> 16) ^ (ot & 0xFFFF) ^ (pid >> 16) ^ (pid & 0xFFFF);
        if (sv < SHINY_THRESHOLD) continue;
        if (s->gender && ratio != 0 && ratio != 254 && ratio != 255) {
            int female = (pid & 0xFF) < ratio;
            if (female != (s->gender == 2)) continue;
        }
        return pid;
    }
    return 0;
}

static void calc_stats(const uint8_t *rom, const tb_spec *s, uint16_t st[6]) {
    uint32_t a = sp_addr(s->species);
    int lv = s->level, up = s->nature / 5, down = s->nature % 5;
    sbuf nm = {0};
    sb_str(&nm, "");
    gba_decode(&nm, rom + (a + 0x2C - ROM_BASE), 13);
    if (strcmp(nm.p, "Shedinja") == 0) st[0] = 1;
    else st[0] = (uint16_t)(((2 * R8(rom, a) + s->ivs[0] + s->evs[0] / 4) * lv) / 100 + lv + 10);
    free(nm.p);
    for (int i = 0; i < 5; i++) {
        int n = ((2 * R8(rom, a + 1 + (uint32_t)i) + s->ivs[i + 1] + s->evs[i + 1] / 4) * lv) / 100 + 5;
        if (up != down) {
            if (i == up) n = n * 110 / 100;
            else if (i == down) n = n * 90 / 100;
        }
        st[i + 1] = (uint16_t)n;
    }
}

int tb_encode_mon(const uint8_t *rom, uint32_t size, const tb_spec *s, uint8_t out[100], char *err, size_t errlen) {
    if (size < 0x01000000) { set_err(err, errlen, "ROM no válida"); return TB_ERR_ROM; }
    if (!s->species || s->species >= SPECIES_COUNT || !species_named(rom, s->species)) { set_err(err, errlen, "especie fuera de rango"); return TB_ERR_SPEC; }
    if (s->level < 1 || s->level > MAX_LEVEL) { set_err(err, errlen, "nivel fuera de rango (1-150)"); return TB_ERR_SPEC; }
    if (s->item >= 2048 || s->ability_slot > 2 || s->nature > 24) { set_err(err, errlen, "objeto, habilidad o naturaleza no válidos"); return TB_ERR_SPEC; }
    int evsum = 0;
    for (int i = 0; i < 6; i++) {
        if (s->ivs[i] > 31) { set_err(err, errlen, "IV fuera de rango"); return TB_ERR_SPEC; }
        evsum += s->evs[i];
    }
    if (evsum > 510) { set_err(err, errlen, "los EV suman más de 510"); return TB_ERR_SPEC; }
    for (int k = 0; k < 4; k++) if (s->moves[k] >= MOVE_COUNT) { set_err(err, errlen, "movimiento fuera de rango"); return TB_ERR_SPEC; }

    uint32_t pid = choose_personality(rom, s), ot = 0x0001E240u;
    if (!pid) { set_err(err, errlen, "no se encontró personality"); return TB_ERR_SPEC; }

    /* mote */
    char defname[64];
    {
        sbuf nm = {0};
        sb_str(&nm, "");
        gba_decode(&nm, rom + (sp_addr(s->species) + 0x2C - ROM_BASE), 13);
        snprintf(defname, sizeof defname, "%s", nm.p);
        free(nm.p);
    }
    const char *nick = s->nickname[0] ? s->nickname : defname;
    uint8_t nb[12];
    int nlen = encode_fixed(nick, nb, 12);
    if (nlen < 0) { set_err(err, errlen, "mote no representable (máx. 12 caracteres)"); return TB_ERR_SPEC; }
    uint8_t n11 = nlen > 10 ? nb[10] : 0, n12 = nlen > 10 ? nb[11] : 0;

    uint8_t pps[4] = {0};
    for (int k = 0; k < 4; k++) {
        if (!s->moves[k]) continue;
        int bonus = (s->pp_bonuses >> (2 * k)) & 3, base = R8(rom, mv_addr(s->moves[k]) + 0x0E);
        int pp = base + base * bonus / 5;
        pps[k] = (uint8_t)(pp > 127 ? 127 : pp);
    }
    uint32_t growth = R8(rom, sp_addr(s->species) + 0x15);
    uint32_t exp = R32(rom, A_EXP_TABLES + growth * EXP_STRIDE + 4u * s->level);
    uint8_t friendship = s->friendship == 0xFFFF ? R8(rom, sp_addr(s->species) + 0x14) : (uint8_t)s->friendship;

    uint8_t sub[4][12];
    memset(sub, 0, sizeof sub);
    put16(sub[0], s->species & 0x7FF);
    put16(sub[0] + 2, s->item & 0x7FF);
    put32(sub[0] + 4, (exp & 0xFFFFFF) | (uint32_t)n11 << 24);
    sub[0][8] = s->pp_bonuses;
    sub[0][9] = friendship;
    put16(sub[0] + 10, (uint16_t)((BALL_POKE & 0x3F) | n12 << 6));
    for (int k = 0; k < 4; k++) { put16(sub[1] + 2 * k, s->moves[k] & 0x7FF); sub[1][8 + k] = pps[k] & 0x7F; }
    memcpy(sub[2], s->evs, 6);
    int met = s->level > 100 ? 100 : s->level;
    put16(sub[3] + 2, (uint16_t)((met & 0x7F) | VERSION_EMERALD << 7));
    put32(sub[3] + 4, (uint32_t)s->ivs[0] | s->ivs[1] << 5 | s->ivs[2] << 10 | (uint32_t)s->ivs[3] << 15
                      | (uint32_t)s->ivs[4] << 20 | (uint32_t)s->ivs[5] << 25);
    put32(sub[3] + 8, (uint32_t)(s->ability_slot & 3) << 29);

    uint8_t secure[48];
    uint32_t m = pid % 24;
    for (int t = 0; t < 4; t++) memcpy(secure + 12 * SUBSTRUCT_OFFSETS[t][m], sub[t], 12);
    uint32_t sum = 0, key = pid ^ ot;
    for (int i = 0; i < 12; i++) {
        uint32_t w = get32(secure + 4 * i);
        sum += (w & 0xFFFF) + (w >> 16);
        put32(secure + 4 * i, w ^ key);
    }
    uint16_t st[6];
    calc_stats(rom, s, st);

    memset(out, 0, 100);
    put32(out, pid);
    put32(out + 4, ot);
    memcpy(out + 8, nb, 10);
    out[0x12] = (uint8_t)(LANGUAGE_SPANISH | (((pid % 25) ^ s->nature) << 3));
    out[0x13] = 0x02;                                   /* hasSpecies */
    encode_fixed("ROCKET", out + 0x14, 7);
    put16(out + 0x1C, (uint16_t)sum);
    put16(out + 0x1E, (uint16_t)(s->shiny ? 1u << 14 : 0));
    memcpy(out + 0x20, secure, 48);
    out[0x54] = (uint8_t)s->level;
    put16(out + 0x56, st[0]);
    put16(out + 0x58, st[0]);
    put16(out + 0x5A, st[1]);
    put16(out + 0x5C, st[2]);
    put16(out + 0x5E, st[3]);
    put16(out + 0x60, st[4]);
    put16(out + 0x62, st[5]);
    return TB_OK;
}

/* ---- cláusulas Smogon ([Gen 9] OU) -------------------------------------------
 * Standard: Species, Nickname, OHKO, Evasion Moves, Evasion Items; más Sleep Moves
 * Clause y Evasion Abilities Clause; banlist: Moody, Arena Trap, Shadow Tag,
 * King's Rock, Razor Fang, Baton Pass, Last Respects, Shed Tail, Tera Blast.
 * IDs y efectos verificados contra los nombres de la ROM de TRE. */
static const uint16_t BANNED_ABILITIES[] = {141, 71, 23, 8, 81};  /* Veleta, Trampa Arena, Sombratrampa, Velo Arena, Manto Níveo */
static const uint16_t BANNED_ITEMS[] = {485, 513, 478, 479, 424}; /* Roca del Rey, Colm.Agudo, Polvo Brillo x2, Inc.Suave */
static const uint16_t BANNED_EFFECTS[] = {31, 32, 14, 86, 261, 105, 333, 330, 336, 153};
/* OHKO, Sheer Cold, Doble Equipo, Reducción, Acupresión, Relevo, Homenaje Póstumo, Autonomía, Teraexplosión, Bostezo */

static int is_banned_move(const uint8_t *rom, uint16_t mv) {
    uint32_t a = mv_addr(mv);
    uint16_t eff = R16(rom, a + 8);
    for (size_t i = 0; i < sizeof BANNED_EFFECTS / sizeof *BANNED_EFFECTS; i++) if (eff == BANNED_EFFECTS[i]) return 1;
    if ((eff == 2 || eff == 308) && (R32(rom, a + 0x1C) & 0xFF) == 1) return 1;   /* inducen sueño */
    return 0;
}

int tb_validate_team(const uint8_t *rom, uint32_t size, const tb_spec *team, int n, int difficulty, char *err, size_t errlen) {
    char msg[160];
    if (n < 1 || n > 6) { set_err(err, errlen, "el equipo debe tener entre 1 y 6 Pokémon"); return TB_ERR_FORMAT; }
    for (int i = 0; i < n; i++) {
        uint8_t tmp[100];
        int r = tb_encode_mon(rom, size, &team[i], tmp, msg, sizeof msg);
        if (r) { snprintf(err, errlen, "Pokémon %d: %s", i + 1, msg); return r; }
    }
    if (difficulty != TB_COMPETITIVO && difficulty != TB_IMPOSIBLE) return TB_OK;
    for (int i = 0; i < n; i++) {
        const tb_spec *s = &team[i];
        uint16_t ab = R16(rom, sp_addr(s->species) + 0x18 + 2u * s->ability_slot);
        for (int j = 0; j < i; j++) {
            if (team[j].species == s->species) { snprintf(err, errlen, "Species Clause: especie repetida (Pokémon %d y %d)", j + 1, i + 1); return TB_ERR_CLAUSE; }
            if (s->nickname[0] && strcmp(team[j].nickname, s->nickname) == 0) { snprintf(err, errlen, "Nickname Clause: mote repetido (Pokémon %d y %d)", j + 1, i + 1); return TB_ERR_CLAUSE; }
        }
        for (size_t k = 0; k < sizeof BANNED_ABILITIES / sizeof *BANNED_ABILITIES; k++)
            if (ab == BANNED_ABILITIES[k]) { snprintf(err, errlen, "Pokémon %d: habilidad prohibida por Smogon", i + 1); return TB_ERR_CLAUSE; }
        for (size_t k = 0; k < sizeof BANNED_ITEMS / sizeof *BANNED_ITEMS; k++)
            if (s->item == BANNED_ITEMS[k]) { snprintf(err, errlen, "Pokémon %d: objeto prohibido por Smogon", i + 1); return TB_ERR_CLAUSE; }
        for (int k = 0; k < 4; k++)
            if (s->moves[k] && is_banned_move(rom, s->moves[k])) { snprintf(err, errlen, "Pokémon %d: movimiento %d prohibido por Smogon", i + 1, k + 1); return TB_ERR_CLAUSE; }
    }
    return TB_OK;
}

/* ---- dificultad -------------------------------------------------------------------- */
#define F(b) (1ull << (b))
enum { CHECK_BAD_MOVE = 0, TRY_TO_FAINT = 1, CHECK_VIABILITY = 2, TRY_TO_2HKO = 5, HP_AWARE = 8,
       SMART_SWITCHING = 14, OMNISCIENT = 16, SMART_MON_CHOICES = 17, WEIGH_ABILITY_PREDICTION = 21,
       PREDICT_SWITCH = 23, PREDICT_INCOMING_MON = 24, PP_STALL_PREVENTION = 25, PREDICT_MOVE = 26, SMART_TERA = 27 };
#define BASIC (F(CHECK_BAD_MOVE) | F(TRY_TO_FAINT) | F(CHECK_VIABILITY))
#define SMART (BASIC | F(OMNISCIENT) | F(SMART_SWITCHING) | F(SMART_MON_CHOICES) | F(PP_STALL_PREVENTION) | F(SMART_TERA))

uint64_t tb_ai_flags(int d) {
    switch (d) {
    case TB_FACIL: return F(CHECK_BAD_MOVE);
    case TB_NORMAL: return BASIC;
    case TB_DIFICIL: return BASIC | F(HP_AWARE) | F(TRY_TO_2HKO) | F(SMART_SWITCHING) | F(SMART_MON_CHOICES);
    case TB_COMPETITIVO: return SMART | F(HP_AWARE) | F(WEIGH_ABILITY_PREDICTION);
    case TB_IMPOSIBLE: return SMART | F(HP_AWARE) | F(TRY_TO_2HKO) | F(PREDICT_SWITCH) | F(PREDICT_INCOMING_MON) | F(PREDICT_MOVE);
    }
    return BASIC;
}
int tb_bag_blocked(int d) { return d != TB_FACIL; }

/* ---- memoria del GBA ------------------------------------------------------------------ */
static uint8_t *ptr(const tb_mem *m, uint32_t a, uint32_t n) {
    if (a >= 0x02000000u && a + n <= 0x02040000u) return m->ewram + (a - 0x02000000u);
    if (a >= 0x03000000u && a + n <= 0x03008000u) return m->iwram + (a - 0x03000000u);
    return NULL;
}
static void W(tb_mem *m, uint32_t a, const void *src, uint32_t n) { uint8_t *p = ptr(m, a, n); if (p) memcpy(p, src, n); }
static void W8(tb_mem *m, uint32_t a, uint8_t v) { W(m, a, &v, 1); }
static void W32(tb_mem *m, uint32_t a, uint32_t v) { uint8_t t[4]; put32(t, v); W(m, a, t, 4); }
static uint32_t M32(const tb_mem *m, uint32_t a) { uint8_t *p = ptr(m, a, 4); return p ? get32(p) : 0; }
static uint8_t M8(const tb_mem *m, uint32_t a) { uint8_t *p = ptr(m, a, 1); return p ? *p : 0; }

int tb_start_battle(tb_mem *m, const tb_spec *player, int np, const tb_spec *enemy, int ne,
                    int difficulty, int is_double, char *err, size_t errlen) {
    char msg[160];
    if (difficulty < 0 || difficulty >= TB_NUM_DIFFICULTIES) { set_err(err, errlen, "dificultad no válida"); return TB_ERR_FORMAT; }
    if (is_double && (np < 2 || ne < 2)) { set_err(err, errlen, "el combate doble necesita al menos 2 Pokémon por bando"); return TB_ERR_FORMAT; }
    if (tb_validate_team(m->rom, m->rom_size, player, np, difficulty, msg, sizeof msg)) { snprintf(err, errlen, "Jugador: %s", msg); return TB_ERR_CLAUSE; }
    if (tb_validate_team(m->rom, m->rom_size, enemy, ne, difficulty, msg, sizeof msg)) { snprintf(err, errlen, "Rival: %s", msg); return TB_ERR_CLAUSE; }
    uint8_t party[600];
    for (int side = 0; side < 2; side++) {
        const tb_spec *t = side ? enemy : player;
        int n = side ? ne : np;
        memset(party, 0, sizeof party);
        for (int i = 0; i < n; i++) tb_encode_mon(m->rom, m->rom_size, &t[i], party + 100 * i, NULL, 0);
        W(m, side ? G_ENEMY_PARTY : G_PLAYER_PARTY, party, 600);
    }
    W8(m, G_PLAYER_PARTY_COUNT, (uint8_t)np);
    W8(m, G_ENEMY_PARTY_COUNT, (uint8_t)ne);
    W32(m, G_BATTLE_TYPE_FLAGS, BATTLE_TYPE_TRAINER | (is_double ? BATTLE_TYPE_DOUBLE : 0));
    uint64_t f = tb_ai_flags(difficulty);
    W32(m, G_DEBUG_AI_FLAGS, (uint32_t)f);
    W32(m, G_DEBUG_AI_FLAGS + 4, (uint32_t)(f >> 32));
    W8(m, G_IS_DEBUG_BATTLE, 1);
    W8(m, G_BATTLE_ENVIRONMENT, 0);
    W8(m, G_BATTLE_OUTCOME, 0);
    W32(m, G_MAIN + 4, CB2_INIT_BATTLE | 1u);
    W8(m, G_MAIN + 0x438, 0);
    return TB_OK;
}

uint32_t tb_filter_keys(const tb_mem *m, uint32_t keys, int difficulty) {
    if (!tb_bag_blocked(difficulty) || !(keys & (1u << JOYPAD_A))) return keys;
    for (int b = 0; b < 4; b += 2) {   /* combatientes del jugador: 0 y 2 */
        if (M32(m, G_BATTLER_CTRL_FUNCS + 4u * (uint32_t)b) == (HANDLE_INPUT_CHOOSE_ACTION | 1u)
            && M8(m, G_ACTION_CURSOR + (uint32_t)b) == 1)
            return keys & ~(1u << JOYPAD_A);
    }
    return keys;
}

int tb_outcome(const tb_mem *m) { return M8(m, G_BATTLE_OUTCOME); }

char *tb_summary_json(const tb_mem *m) {
    static const char *const names[] = {"en_curso", "victoria", "derrota", "empate", "huida", "huida_rival", "sin_resultado", "huida_rival"};
    sbuf b = {0};
    int o = tb_outcome(m);
    sb_str(&b, "{\"outcome\":");
    json_str(&b, o < 8 ? names[o] : "desconocido");
    for (int side = 0; side < 2; side++) {
        sb_str(&b, side ? ",\"rival\":[" : ",\"jugador\":[");
        uint32_t base = side ? G_ENEMY_PARTY : G_PLAYER_PARTY;
        int first = 1;
        for (int i = 0; i < 6; i++) {
            uint8_t *p = ptr(m, base + 100u * (uint32_t)i, 100);
            uint32_t pid = get32(p), ot = get32(p + 4);
            if (!pid && !ot) continue;
            uint8_t sec[48];
            for (int k = 0; k < 12; k++) put32(sec + 4 * k, get32(p + 0x20 + 4 * k) ^ pid ^ ot);
            uint16_t sp = (uint16_t)((sec[12 * SUBSTRUCT_OFFSETS[0][pid % 24]] | sec[12 * SUBSTRUCT_OFFSETS[0][pid % 24] + 1] << 8) & 0x7FF);
            if (!first) sb_str(&b, ",");
            first = 0;
            sb_fmt(&b, "{\"species\":%lld", sp);
            sb_fmt(&b, ",\"hp\":%lld", p[0x56] | p[0x57] << 8);
            sb_fmt(&b, ",\"maxHP\":%lld", p[0x58] | p[0x59] << 8);
            sb_fmt(&b, ",\"status\":%lld}", get32(p + 0x50));
        }
        sb_str(&b, "]");
    }
    sb_str(&b, "}");
    return b.p;
}
