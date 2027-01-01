# SPI

O SPI de uso geral fala com o acelerômetro da placa (ADXL362) e, pelo Pmod JB, com até três dispositivos externos. A HAL transfere de três formas: bloqueante, por interrupção e pelo DMA. O hardware está descrito em [SPI](https://risc-v-azedinha.github.io/RISC-V/latest/perifericos/spi/).

## Referência

| Função | Uso |
|---|---|
| `hal_spi_init(&hal_spi0, hz, modo, lsb_first)` | Liga o controlador no modo 0 a 3 (CPOL no bit 1, CPHA no bit 0) e na maior frequência que não passa de `hz` (no máximo 25 MHz); retorna a obtida |
| `hal_spi_pmod(&hal_spi0, ligado)` | Leva o barramento também ao Pmod JB (CS, MOSI, MISO e SCK nos pinos 1 a 4) |
| `hal_spi_select(&hal_spi0, cs)`, `hal_spi_deselect(&hal_spi0)` | Ativa o *chip select* `cs` e o desativa depois de o último byte sair |
| `hal_spi_transfer(&hal_spi0, tx, rx, n)` | Envia `n` bytes e guarda os `n` recebidos; bloqueante. `tx = NULL` envia `0xFF`, `rx = NULL` descarta |
| `hal_spi_transfer_irq(&hal_spi0, tx, rx, n)` | O mesmo, mas a CPU espera dormindo pela interrupção (ou a tarefa fica bloqueada, no FreeRTOS) |
| `hal_spi_write_dma(&hal_spi0, palavras, n)` | Envia `n` bytes pelo DMA, sem guardar o que chega |
| `hal_spi_read_dma(&hal_spi0, palavras, n)` | Recebe `n` bytes pelo DMA, enviando `0xFF` |

| *Chip select* | Dispositivo |
|---|---|
| 0 | Acelerômetro ADXL362 da placa |
| 1, 2 e 3 | Pinos 1, 7 e 8 do Pmod JB (depois de `hal_spi_pmod(&hal_spi0, 1)`) |

O *chip select* é do programa: uma transação é `select`, uma ou mais transferências e `deselect`. A transferência por interrupção exige `hal_irq_init()` (ou o FreeRTOS) antes. O DMA move palavras de 32 bits, e o SPI usa o byte de baixo de cada uma: o bloco fica num vetor `uint32_t`, um byte por palavra.

## Exemplo: acelerômetro da placa

```c
#include "hal/hal_uart.h"
#include "hal/hal_spi.h"
#include "hal/hal_timer.h"

static void escreve(uint8_t reg, uint8_t v) {
    uint8_t tx[3] = { 0x0A, reg, v };                  // 0x0A: escrita no ADXL362
    hal_spi_select(&hal_spi0, 0);
    hal_spi_transfer(&hal_spi0, tx, 0, 3);
    hal_spi_deselect(&hal_spi0);
}

static void print_int(int v) {
    char b[12]; int n = 0;
    if (v < 0) { hal_uart_putc('-'); v = -v; }
    do { b[n++] = '0' + v % 10; v /= 10; } while (v);
    while (n) hal_uart_putc(b[--n]);
}

// Lê a aceleração nos três eixos, em mg, duas vezes por segundo.
int main(void) {
    hal_uart_init();
    hal_spi_init(&hal_spi0, 5000000, 0, 0);            // 5 MHz, modo 0
    escreve(0x2D, 0x02);                               // POWER_CTL: medindo
    hal_timer_delay_ms(50);
    while (1) {
        uint8_t tx[8] = { 0x0B, 0x0E }, rx[8];         // 0x0B: leitura, a partir de XDATA_L
        hal_spi_select(&hal_spi0, 0);
        hal_spi_transfer(&hal_spi0, tx, rx, 8);
        hal_spi_deselect(&hal_spi0);
        for (int e = 0; e < 3; e++) {
            int16_t v = (int16_t)(rx[2 + 2 * e] | (rx[3 + 2 * e] << 8));
            hal_uart_putc("XYZ"[e]); hal_uart_putc(' ');
            print_int(v);                              // faixa de ±2 g: 1 mg por unidade
            hal_uart_puts(" mg  ");
        }
        hal_uart_puts("\r\n");
        hal_timer_delay_ms(500);
    }
}
```

Com a placa parada na mesa, o eixo Z mostra a gravidade e os outros dois ficam perto de zero. O valor de Z varia de um sensor para outro: na placa usada nos testes, ele fica em torno de −800 mg.

Para executar, crie um projeto com `framework = azedinha-baremetal` (ver [Primeiro projeto](../comecando/primeiro-projeto.md)), salve o programa como `src/main.c` e envie-o com `pio run -t upload -t monitor`.
