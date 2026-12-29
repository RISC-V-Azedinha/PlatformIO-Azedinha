# NPU

A HAL da NPU tem dois níveis:

- **Uso básico:** um produto de matrizes $4\times K$ por $K\times4$ por vez. A CPU configura, envia os operandos (ela mesma ou o DMA), dispara e lê o resultado.
- **Programas de descritores:** a rede inteira vira um programa, a sequência de escritas de registradores, disparos e esperas que a CPU faria camada a camada. A CPU envia o programa de uma vez, por DMA, e o processador de comandos da NPU o executa sozinho; a CPU só intervém para ler o resultado final. Os pesos e os vieses ficam **residentes** na NPU, carregados uma vez e reusados a cada inferência. É assim que o [servidor da CNN](https://risc-v-azedinha.github.io/RISC-V/latest/aplicacoes/servidores-npu/) roda a rede inteira.

Os registradores que um programa escreve (*im2col*, modo GEMV, *streaming*, *tiles*, fusão de camadas) estão descritos na [documentação da NPU](https://risc-v-azedinha.github.io/NPU/).

!!! note "Versão"
    Os programas de descritores e as funções de memória residente chegaram à HAL no *framework* 2.2. Com o pacote 2.1, só o uso básico está disponível.

## Referência

### Uso básico

| Função | Uso |
|---|---|
| `hal_npu_init()` | Reinicia os ponteiros e o estado da NPU |
| `hal_npu_set_dma_enabled(sim)` | Envia os operandos por DMA (`true`) ou por escritas da CPU (`false`) |
| `hal_npu_configure(K, &quant)` | Número de passos $K$ e a quantização da PPU (`mult`, `shift`, `zero_point`, `relu`) |
| `hal_npu_load_bias(vieses)` | Os 4 vieses de 32 bits, um por coluna |
| `hal_npu_load_weights(palavras, n)`, `hal_npu_load_inputs(palavras, n)` | Pesos e entradas empacotados, 4 valores INT8 por palavra |
| `hal_npu_start()` | Dispara o cálculo, zerando os acumuladores |
| `hal_npu_is_busy()`, `hal_npu_wait_done()` | Consulta ou espera o fim |
| `hal_npu_read_output(palavras, n)` | Lê os resultados: uma palavra por linha do arranjo, um byte por coluna |
| `hal_npu_irq_enable()` | `hal_npu_wait_done()` passa a esperar a interrupção de fim (bloqueada no FreeRTOS, com `wfi` em *bare-metal*) |
| `hal_npu_lock()`, `hal_npu_unlock()` | Reserva a NPU para um *job* inteiro, da configuração à leitura (com o FreeRTOS; recursivo) |

### Memória residente e programas de descritores

| Função ou macro | Uso |
|---|---|
| `hal_npu_load_weights_at(base, palavras, n)` | Grava pesos na RAM da NPU a partir da palavra `base`. Cada camada fica numa região; o programa escolhe a região escrevendo `NPU_OFF_W_BASE` |
| `hal_npu_load_bias_bank(banco, vieses)` | Grava os 4 vieses no banco `banco` (0 a 7); o programa escolhe o banco com `NPU_TILES_BIAS_BASE(b)` em `NPU_OFF_TILES` |
| `hal_npu_send_image(palavras, n)` | Envia a imagem crua ao *im2col* em hardware (porta `IMG`). Com `NPU_MODE_STREAM_I`, pode ser chamada com o programa já rodando |
| `NPU_PROG_WR(reg, valor)`, `NPU_PROG_WAIT`, `NPU_PROG_END` | Comandos de um programa fixo, para um `static const uint32_t[]` |
| `hal_npu_prog_init(&p, buf, n)`, `hal_npu_prog_write(&p, reg, valor)`, `hal_npu_prog_wait(&p)`, `hal_npu_prog_end(&p)` | Montam um programa em tempo de execução num buffer de `n` palavras; `p.overflow` indica que algo não coube |
| `hal_npu_prog_run(prog, n)` | Envia o programa à NPU (por DMA, se habilitado) e retorna; a NPU o executa sozinha |
| `hal_npu_prog_is_done()`, `hal_npu_prog_wait_done()` | Consulta ou espera o fim do programa |
| `NPU_OFF_CMD`, `NPU_OFF_CONFIG`, `NPU_OFF_W_BASE`, `NPU_OFF_I_BASE`, `NPU_OFF_TILES`, `NPU_OFF_OUT_CFG`, `NPU_OFF_MODE`, `NPU_OFF_QUANT_CFG`, `NPU_OFF_QUANT_MULT`, `NPU_OFF_FLAGS`, `NPU_OFF_IM2COL_*` | Os registradores que um programa escreve |
| `NPU_QUANT_CFG(shift, zp)`, `NPU_IM2COL_GEOM(in_w, out_w, passo, lado)` | Montam os valores de `QUANT_CFG` e `IM2COL_GEOM` |

Um programa tem três comandos: **escrever** um registrador (`NPU_PROG_WR`), **esperar** a execução corrente terminar (`NPU_PROG_WAIT`) e **fim** (`NPU_PROG_END`). Uma camada é uma série de escritas de configuração, uma escrita de `NPU_OFF_CMD` com `NPU_CMD_START` e uma espera. Para encadear camadas sem passar pela CPU, a camada escreve a saída de volta na RAM de entradas (`NPU_OUT_LOOP` em `NPU_OFF_OUT_CFG`, a partir de `I_BASE`), e a próxima a consome de lá. Só o que sai pela porta de leitura chega à CPU: a saída da última camada.

A leitura (`hal_npu_read_output`) espera os resultados ficarem prontos, então a CPU pode chamá-la logo depois de `hal_npu_prog_run`; `hal_npu_prog_wait_done()` confirma que o programa chegou ao fim.

A fila de comandos da NPU guarda `NPU_PROG_MAX_WORDS` (128) palavras. Um programa desse tamanho ou menor é aceito inteiro e `hal_npu_prog_run` retorna na hora. Um maior faz a função esperar a NPU consumir o começo. Se esse programa usar `NPU_MODE_STREAM_I`, a NPU fica esperando a imagem, que a CPU só enviaria depois de `hal_npu_prog_run`, e as duas travam. Nesse caso, divida o programa ou envie a imagem antes.

Sob o FreeRTOS, um *job* da NPU é uma sequência de chamadas que não pode ser intercalada com a de outra tarefa. Por isso ele fica entre `hal_npu_lock()` e `hal_npu_unlock()` (ver [Sincronização e RTOS](sincronizacao.md)).

## Formato dos dados

A palavra $k$ das entradas traz o elemento $k$ dos 4 vetores de entrada (byte $i$ = linha $i$), e a palavra $k$ dos pesos, o elemento $k$ dos 4 vetores de pesos (byte $j$ = coluna $j$). O resultado sai em 4 palavras, uma por linha, começando pela linha 3; cada byte é o resultado de uma coluna, depois da PPU:

$$
q_{ij}=\mathrm{clamp}_{[-128,127]}\left(\left\lfloor\frac{\left(\sum_k a_i[k]\,w_j[k]+b_j\right)\cdot M}{2^S}\right\rceil+Z\right),
$$

com ReLU opcional. O exemplo usa $M=1$, $S=0$ e $Z=0$: o resultado é a própria soma, saturada em 8 bits.

## Exemplo: produto de matrizes conferido pela CPU

```c
#include <stdint.h>
#include <stdbool.h>
#include "hal/hal_uart.h"
#include "hal/hal_npu.h"

// Produto de matrizes 4 x K por K x 4 na NPU, conferido contra a CPU.
#define K 8

static int8_t a[4][K], w[4][K];                     // 4 vetores de entrada e 4 de pesos

static uint32_t pack(int8_t b0, int8_t b1, int8_t b2, int8_t b3) {
    return (uint8_t)b0 | (uint32_t)(uint8_t)b1 << 8 | (uint32_t)(uint8_t)b2 << 16 | (uint32_t)(uint8_t)b3 << 24;
}

int main(void) {
    hal_uart_init();
    for (int i = 0; i < 4; i++)
        for (int k = 0; k < K; k++) { a[i][k] = (int8_t)(i + k); w[i][k] = (int8_t)(k - i); }

    // Palavra k de entradas: o elemento k das 4 linhas; palavra k de pesos: o elemento k das 4 colunas
    uint32_t in_words[K], w_words[K];
    for (int k = 0; k < K; k++) {
        in_words[k] = pack(a[0][k], a[1][k], a[2][k], a[3][k]);
        w_words[k]  = pack(w[0][k], w[1][k], w[2][k], w[3][k]);
    }

    npu_quant_params_t q = { .mult = 1, .shift = 0, .zero_point = 0, .relu = false };
    uint32_t bias[4] = { 0, 0, 0, 0 };
    hal_npu_init();
    hal_npu_set_dma_enabled(true);                  // os buffers vão à NPU por DMA
    hal_npu_configure(K, &q);
    hal_npu_load_bias(bias);
    hal_npu_load_weights(w_words, K);
    hal_npu_load_inputs(in_words, K);
    hal_npu_start();
    hal_npu_wait_done();

    uint32_t out[4];                                // uma palavra por linha, um byte por coluna
    hal_npu_read_output(out, 4);

    int erros = 0;
    for (int i = 0; i < 4; i++) {
        int8_t *row = (int8_t *)&out[3 - i];        // a drenagem entrega a linha 3 primeiro
        for (int j = 0; j < 4; j++) {
            int32_t ref = 0;
            for (int k = 0; k < K; k++) ref += a[i][k] * w[j][k];
            if (ref > 127) ref = 127;
            if (ref < -128) ref = -128;
            erros += (row[j] != (int8_t)ref);
        }
    }
    hal_uart_puts(erros ? "\r\nNPU: divergencia\r\n" : "\r\nNPU: resultados conferem com a CPU\r\n");
    while (1);
}
```

## Exemplo: duas camadas num programa de descritores

A camada A multiplica as entradas pelos pesos da região 0 e devolve o resultado à RAM de entradas. A camada B o multiplica pelos pesos da região 8, com outro banco de vieses e ReLU. A CPU carrega os pesos e os vieses, envia o programa e lê só a saída de B.

```c
#include <stdint.h>
#include "hal/hal_uart.h"
#include "hal/hal_npu.h"

#define K 8
#define RODA (NPU_CMD_START | NPU_CMD_ACC_CLEAR | NPU_CMD_RST_W_RD | NPU_CMD_RST_I_RD)

static uint32_t pesos_a[K], pesos_b[4], entradas[K];
static const int32_t bias_a[4] = { 0, 0, 0, 0 };
static const int32_t bias_b[4] = { 10, -20, 30, -40 };

// Programa fixo: as duas camadas e o fim
static const uint32_t rede[] = {
    NPU_PROG_WR(NPU_OFF_QUANT_MULT, 1),
    NPU_PROG_WR(NPU_OFF_QUANT_CFG, NPU_QUANT_CFG(2, 0)),          // divide por 4
    NPU_PROG_WR(NPU_OFF_I_BASE, 0),
    // Camada A: pesos na palavra 0, banco de vieses 0, saída de volta à RAM de entradas
    NPU_PROG_WR(NPU_OFF_FLAGS, 0),
    NPU_PROG_WR(NPU_OFF_W_BASE, 0),
    NPU_PROG_WR(NPU_OFF_CONFIG, K),
    NPU_PROG_WR(NPU_OFF_TILES, 1 | NPU_TILES_BIAS_BASE(0)),
    NPU_PROG_WR(NPU_OFF_OUT_CFG, NPU_OUT_LOOP),
    NPU_PROG_WR(NPU_OFF_CMD, RODA), NPU_PROG_WAIT,
    // Camada B: consome as 4 palavras de A; pesos na palavra K, banco 1, ReLU
    NPU_PROG_WR(NPU_OFF_FLAGS, NPU_FLAG_RELU),
    NPU_PROG_WR(NPU_OFF_W_BASE, K),
    NPU_PROG_WR(NPU_OFF_CONFIG, 4),
    NPU_PROG_WR(NPU_OFF_TILES, 1 | NPU_TILES_BIAS_BASE(1)),
    NPU_PROG_WR(NPU_OFF_OUT_CFG, 0),
    NPU_PROG_WR(NPU_OFF_CMD, RODA), NPU_PROG_WAIT,
    NPU_PROG_WR(NPU_OFF_TILES, 0),
    NPU_PROG_END,
};

int main(void) {
    hal_uart_init();
    for (int k = 0; k < K; k++) {
        entradas[k] = 0x01020304u * (k + 1);
        pesos_a[k]  = 0x01FF0201u;                  // colunas: 1, 2, -1, 1
    }
    for (int k = 0; k < 4; k++) pesos_b[k] = 0x02010102u;

    // Uma vez: pesos e vieses residentes
    hal_npu_init();
    hal_npu_set_dma_enabled(true);
    hal_npu_load_weights_at(0, pesos_a, K);
    hal_npu_load_weights_at(K, pesos_b, 4);
    hal_npu_load_bias_bank(0, bias_a);
    hal_npu_load_bias_bank(1, bias_b);

    // A cada inferência: entradas, programa, resultado
    hal_npu_load_inputs(entradas, K);
    hal_npu_prog_run(rede, sizeof(rede) / 4);
    uint32_t out[4];
    hal_npu_read_output(out, 4);                    // espera o resultado da camada B
    hal_npu_prog_wait_done();

    for (int i = 0; i < 4; i++) {
        for (int j = 0; j < 4; j++) {
            int v = (int8_t)(out[i] >> (8 * j));
            hal_uart_putc(' ');
            if (v < 0) { hal_uart_putc('-'); v = -v; }
            if (v >= 100) hal_uart_putc('0' + v / 100);
            if (v >= 10) hal_uart_putc('0' + v / 10 % 10);
            hal_uart_putc('0' + v % 10);
        }
        hal_uart_puts("\r\n");
    }
    while (1);
}
```

Na placa, a saída é (uma linha por palavra, a linha 3 do arranjo primeiro):

```text
 48 18 30 35
 0 0 0 0
 93 40 53 80
 48 18 30 35
```

A conta confere à mão. A linha $r$ das entradas vale $r'\cdot(k+1)$, com $r'=4,3,2,1$, então a camada A dá $r'\cdot36\cdot w_j/4$: $(36, 72, -36, 36)$ para a linha 0, e o mesmo padrão escalado para as outras. A camada B recebe as 4 palavras de A e soma, por coluna, $90, 180, -90, 90$. Multiplicando pelos pesos $(2,1,1,2)$, somando os vieses e dividindo por 4 (com arredondamento), a linha 0 fica $(190, 70, 120, 140)/4 = (48, 18, 30, 35)$ e a linha 1, $(93, 40, 53, 80)$. A linha 2 é negativa e a ReLU a zera.

O teste da HAL no repositório do SoC (`sw/tests/npu_desc_test.c`) faz as mesmas contas pelos dois caminhos, o básico e o de descritores, e confere que dão o mesmo resultado.

Para executar, crie um projeto com `framework = azedinha-baremetal` (ver [Primeiro projeto](../comecando/primeiro-projeto.md)), salve o programa como `src/main.c` e envie-o com `pio run -t upload -t monitor`.
