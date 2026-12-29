/*
 * tela.c - Desenho na saída VGA: texto (fonte 5x7), linhas (Bresenham) e o logo animado.
 */

#include "tela.h"

#include "hal/hal_vga.h"

extern const uint8_t fonte5x7[191][7];

static inline void ponto(int x, int y, uint8_t cor) {
    if (x >= 0 && y >= 0 && x < VGA_WIDTH && y < VGA_HEIGHT) hal_vga_plot(x, y, cor);
}

/* Próximo caractere de uma string UTF-8, como código Latin-1 (0 a 255); '?' para o que a fonte não tem */
static uint32_t proximo(const char **s) {
    const uint8_t *p = (const uint8_t *)*s;
    uint32_t c = *p++;
    if (c >= 0xC0 && c < 0xE0 && (*p & 0xC0) == 0x80) c = ((c & 0x1F) << 6) | (*p++ & 0x3F);
    else if (c >= 0x80) { while ((*p & 0xC0) == 0x80) p++; c = '?'; }
    *s = (const char *)p;
    return c;
}

static const uint8_t *glifo(uint32_t c) {
    if (c >= 32 && c < 127) return fonte5x7[c - 32];
    if (c >= 160 && c < 256) return fonte5x7[c - 160 + 95];
    return fonte5x7['?' - 32];
}

int tela_texto(int x, int y, const char *s, uint8_t cor, int escala) {
    int x0 = x;
    while (*s) {
        const uint8_t *g = glifo(proximo(&s));
        for (int lin = 0; lin < 7; lin++)
            for (int col = 0; col < 5; col++)
                if (g[lin] & (0x10 >> col))
                    tela_retangulo(x + col * escala, y + lin * escala, escala, escala, cor);
        x += 6 * escala;
    }
    return x - x0;
}

int tela_largura_texto(const char *s, int escala) {
    int n = 0;
    while (*s) { proximo(&s); n++; }
    return n * 6 * escala - escala;   /* sem o espaço depois do último caractere */
}

void tela_texto_centrado(int y, const char *s, uint8_t cor, int escala) {
    tela_texto((VGA_WIDTH - tela_largura_texto(s, escala)) / 2, y, s, cor, escala);
}

void tela_retangulo(int x, int y, int w, int h, uint8_t cor) {
    for (int j = y; j < y + h; j++)
        for (int i = x; i < x + w; i++)
            ponto(i, j, cor);
}

void tela_linha(int x0, int y0, int x1, int y1, uint8_t cor) {
    int dx = x1 > x0 ? x1 - x0 : x0 - x1, sx = x0 < x1 ? 1 : -1;
    int dy = y1 > y0 ? y0 - y1 : y1 - y0, sy = y0 < y1 ? 1 : -1;
    int erro = dx + dy;
    for (;;) {
        ponto(x0, y0, cor);
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * erro;
        if (e2 >= dy) { erro += dy; x0 += sx; }
        if (e2 <= dx) { erro += dx; y0 += sy; }
    }
}

/* Seno de um ângulo de 0 a 255 (uma volta), em ponto fixo Q7 (-127 a 127): primeiro quarto tabelado */
static const int8_t SENO_QUARTO[65] = {
      0,   3,   6,   9,  12,  16,  19,  22,  25,  28,  31,  34,  37,  40,  43,  46,
     49,  51,  54,  57,  60,  63,  65,  68,  71,  73,  76,  78,  81,  83,  85,  88,
     90,  92,  94,  96,  98, 100, 102, 104, 106, 107, 109, 111, 112, 113, 115, 116,
    117, 118, 120, 121, 122, 122, 123, 124, 125, 125, 126, 126, 126, 127, 127, 127,
    127,
};

static int seno(uint8_t a) {
    int q = a >> 6, i = a & 63;
    switch (q) {
        case 0:  return  SENO_QUARTO[i];
        case 1:  return  SENO_QUARTO[64 - i];
        case 2:  return -SENO_QUARTO[i];
        default: return -SENO_QUARTO[64 - i];
    }
}
static int cosseno(uint8_t a) { return seno((uint8_t)(a + 64)); }

#define PONTOS 28

void tela_logo(int cx, int cy, int raio, uint8_t angulo, uint8_t cor) {
    int b = raio * 3 / 8;   /* semieixo menor das órbitas */
    for (int k = 0; k < 3; k++) {
        uint8_t giro = (uint8_t)(angulo + k * 85);   /* três órbitas a 120 graus */
        int cg = cosseno(giro), sg = seno(giro);
        int px = 0, py = 0;
        for (int i = 0; i <= PONTOS; i++) {
            uint8_t t = (uint8_t)(i * 256 / PONTOS);
            int ex = raio * cosseno(t) / 127, ey = b * seno(t) / 127;
            int x = cx + (ex * cg - ey * sg) / 127;
            int y = cy + (ex * sg + ey * cg) / 127;
            if (i) tela_linha(px, py, x, y, cor);
            px = x; py = y;
        }
    }
    tela_retangulo(cx - 3, cy - 3, 7, 7, cor);
    tela_retangulo(cx - 4, cy - 2, 9, 5, cor);
    tela_retangulo(cx - 2, cy - 4, 5, 9, cor);
}
