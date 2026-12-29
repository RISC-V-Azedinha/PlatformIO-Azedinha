/*
 * tela.h - Desenho na saída VGA (320x240, 1 byte por pixel, cores RGB 3-3-2): texto, linhas e o logo animado.
 */

#ifndef TELA_H
#define TELA_H

#include <stdint.h>

/* Cores RGB 3-3-2: rrrgggbb */
#define COR(r, g, b)   ((uint8_t)(((r) & 7) << 5 | ((g) & 7) << 2 | ((b) & 3)))
#define COR_FUNDO      COR(1, 1, 1)
#define COR_TEXTO      COR(7, 7, 3)
#define COR_DISCRETA   COR(4, 4, 2)
#define COR_DESTAQUE   COR(2, 6, 3)

/* Texto em UTF-8 (ASCII e acentos do Latin-1); escala 1 = célula de 6x8 pixels. Retorna a largura em pixels. */
int  tela_texto(int x, int y, const char *s, uint8_t cor, int escala);
int  tela_largura_texto(const char *s, int escala);
void tela_texto_centrado(int y, const char *s, uint8_t cor, int escala);

void tela_linha(int x0, int y0, int x1, int y1, uint8_t cor);
void tela_retangulo(int x, int y, int w, int h, uint8_t cor);

/* Logo: três órbitas elípticas girando em volta de um núcleo, centrado em (cx, cy). angulo vai de 0 a 255. */
void tela_logo(int cx, int cy, int raio, uint8_t angulo, uint8_t cor);

#endif
