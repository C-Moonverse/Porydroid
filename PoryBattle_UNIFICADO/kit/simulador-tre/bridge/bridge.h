/* Battle Bridge para Pokémon TRE ES 3.1 (SHA-1 32d9e438ab791a0477fffe9f1cca750cab5a4a80).
 * Capa compartida PC/móvil: no depende del emulador, solo de punteros a la memoria
 * del GBA (EWRAM 256 KB, IWRAM 32 KB y ROM).
 */
#ifndef TRE_BRIDGE_H
#define TRE_BRIDGE_H
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t *ewram;          /* 0x02000000, 0x40000 bytes */
    uint8_t *iwram;          /* 0x03000000, 0x8000 bytes  */
    const uint8_t *rom;      /* 0x08000000 */
    uint32_t rom_size;
} tb_mem;

/* Especificación de un Pokémon (80 bytes, offsets fijos para el frontend) */
typedef struct {
    uint16_t species;        /*  0 */
    uint16_t level;          /*  2 */
    uint16_t item;           /*  4 */
    uint16_t moves[4];       /*  6 */
    uint8_t ability_slot;    /* 14  0..2 */
    uint8_t nature;          /* 15  0..24 */
    uint8_t shiny;           /* 16 */
    uint8_t gender;          /* 17  0 = indiferente, 1 = macho, 2 = hembra */
    uint8_t ivs[6];          /* 18  PS, Atq, Def, Vel, AtEsp, DefEsp */
    uint8_t evs[6];          /* 24 */
    uint16_t friendship;     /* 30  0xFFFF = valor base de la especie */
    uint8_t pp_bonuses;      /* 32 */
    uint8_t _pad[3];
    uint32_t seed;           /* 36 */
    char nickname[40];       /* 40  UTF-8, vacío = nombre de la especie */
} tb_spec;
_Static_assert(sizeof(tb_spec) == 80, "tb_spec debe ocupar 80 bytes");

enum { TB_FACIL, TB_NORMAL, TB_DIFICIL, TB_COMPETITIVO, TB_IMPOSIBLE, TB_NUM_DIFFICULTIES };

enum { TB_OK = 0, TB_ERR_ROM = -1, TB_ERR_SPEC = -2, TB_ERR_CLAUSE = -3, TB_ERR_FORMAT = -4 };

int tb_check_rom(const uint8_t *rom, uint32_t size);              /* 1 si el SHA-1 coincide */
void tb_sha1(const uint8_t *data, size_t len, uint8_t out[20]);

/* Catálogo JSON (especies, movimientos, objetos, habilidades). Devuelve buffer malloc. */
char *tb_catalog_json(const uint8_t *rom, uint32_t size);
void tb_free(void *p);

int tb_encode_mon(const uint8_t *rom, uint32_t size, const tb_spec *s, uint8_t out[100], char *err, size_t errlen);

/* Valida un equipo para la dificultad elegida (cláusulas Smogon en Competitivo/Imposible). */
int tb_validate_team(const uint8_t *rom, uint32_t size, const tb_spec *team, int n,
                     int difficulty, char *err, size_t errlen);

/* Inyecta ambos equipos y arranca el combate (gMain.callback2 = CB2_InitBattle). */
int tb_start_battle(tb_mem *m, const tb_spec *player, int np, const tb_spec *enemy, int ne,
                    int difficulty, int is_double, char *err, size_t errlen);

uint64_t tb_ai_flags(int difficulty);
int tb_bag_blocked(int difficulty);

/* Filtra la entrada del jugador (bitmask RETRO_DEVICE_ID_JOYPAD_*): bloquea MOCHILA si toca. */
uint32_t tb_filter_keys(const tb_mem *m, uint32_t keys, int difficulty);

int tb_outcome(const tb_mem *m);                   /* 0 = en curso, 1 victoria, 2 derrota, 3 empate... */
char *tb_summary_json(const tb_mem *m);            /* resumen del combate, buffer malloc */

#endif
