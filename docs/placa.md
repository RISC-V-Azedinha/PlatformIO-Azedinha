# A placa

O que um programa tem à disposição no SoC RISC-V Azedinha. Os detalhes de *hardware* de cada bloco estão na [documentação do SoC](https://risc-v-azedinha.github.io/RISC-V/).

## Processador

| Item | Valor |
|---|---|
| Conjunto de instruções | `RV32IM_Zicsr`: inteiros de 32 bits, multiplicação e divisão em *hardware* e registradores de controle |
| Relógio | 100 MHz (`SOC_CLK_HZ`, `F_CPU`) |
| Desempenho | Núcleo multiciclo: cerca de 5 ciclos por instrução, em média (uns 20 milhões de instruções por segundo); multiplicação em 4 ciclos e divisão em 34 |
| Modo | Só o modo de máquina (sem proteção de memória nem modo usuário) |
| Ponto flutuante | Não há: `float` e `double` funcionam por software, devagar. Prefira inteiros e ponto fixo |
| Exceções | Instrução ilegal, `ecall`, `ebreak` e acessos a endereços sem memória (*access fault*) |
| Contadores | `mcycle` (ciclos) e `minstret` (instruções), de 64 bits; `hal_timer_get_cycles()` lê o tempo |

## Memória

| Região | Endereço | Tamanho |
|---|---|---|
| Boot ROM (*bootloader*) | `0x00000000` | 8 KB |
| RAM | `0x80000000` | 256 KB em 4 bancos, latência fixa; os 2 primeiros KB são do *bootloader* |
| Seu programa | `0x80000800` | até 254 KB: código, dados, `.bss`, *heap* do FreeRTOS e pilha |
| DDR2 (só na Nexys A7) | `0xC0000000` | 128 MB, com *cache* de 8 KB; os programas que não cabem na RAM usam os primeiros 127 MB, e o último é do estágio 2 do boot |

Não há memória *flash* para o programa: o *bootloader* o recebe pela UART (ou do cartão microSD) e o grava na memória a cada *reset*. Um programa grande é dividido entre a RAM e a DDR2 sozinho ([Configuração](comecando/configuracao.md#programa-dividido-entre-a-ram-e-a-ddr2-nexys-a7)). O conteúdo da DDR2 sobrevive ao *reset* do processador e só se perde quando a placa é desligada ou a FPGA é gravada de novo.

## Mapa de memória

| Endereço base | Periférico | Interrupção (PLIC) | HAL |
|---|---|---|---|
| `0x10000000` | UART do console (USB, 921.600 baud) | 1 | [UART](hal/uart.md) |
| `0x10001000` | UART2, no Pmod JA (115.200 baud) | 5 | [UART](hal/uart.md) |
| `0x10002000` | GPIO: LEDs, chaves, botões, *displays*, LEDs RGB e Pmods | 4 | [GPIO](hal/gpio.md) |
| `0x10003000` | Cartão microSD (SPI): boot, FAT e LittleFS | — | [Armazenamento](armazenamento.md) |
| `0x10004000` | DMA | 2 | [DMA](hal/dma.md) |
| `0x10005000` | CLINT: temporizador (`mtime`) e interrupção de software | (direto no núcleo) | [Temporizador](hal/temporizador.md) |
| `0x10006000` | Identificação do SoC (`sysid`) | — | [Identificação do SoC](hal/soc.md) |
| `0x10007000` | SPI: acelerômetro da placa e Pmod JB | 6 | [SPI](hal/spi.md) |
| `0x10008000` | I²C: sensor de temperatura da placa e Pmod JC | 7 | [I²C](hal/i2c.md) |
| `0x10009000` | Temporizador com 4 saídas PWM (Pmod JD e áudio) | 8 | [PWM](hal/pwm.md) |
| `0x10400000` | PLIC: interrupções externas | — | [Interrupções](hal/interrupcoes.md) |
| `0x20000000` | VGA, 320 × 240 com 256 cores | — | [VGA](hal/vga.md) |
| `0x20020000` | NPU, unidade de redes neurais INT8 | 3 | [NPU](hal/npu.md) |
| `0xC0000000` | DDR2 de 128 MB, só na Nexys A7 | — | memória comum: o *linker* a usa sozinho |

Os endereços e as interrupções vêm do `soc_config.h` do pacote; use as constantes (`SOC_UART_BASE`, `PLIC_SOURCE_DMA`…) em vez dos números. Um acesso a um endereço fora da tabela gera uma exceção de acesso, com o endereço no `mtval`.

## O que há na placa

| Na placa | Como usar |
|---|---|
| 16 LEDs (LD0 a LD15) | `hal_leds_write(valor)` |
| 16 chaves (SW0 a SW15) | `hal_switches_read()` |
| 4 botões (BTNU, BTND, BTNL, BTNR) | `hal_gpio_read(GPIO_BTN, GPIO_BTN_UP)`, ou por interrupção |
| *Display* de 7 segmentos, 8 dígitos | `hal_seg7_write_dec(n)`, `hal_seg7_write_hex(n)` |
| 2 LEDs RGB (LD16 e LD17) | `hal_rgb_set(RGB_LD16, r, g, b)` |
| 4 conectores Pmod (JA a JD) | `hal_gpio_set_dir`, `hal_gpio_write`, `hal_gpio_read` |
| Saída VGA | `hal_vga_plot`, `hal_vga_rect`, `hal_vga_clear` |
| Acelerômetro ADXL362 (SPI) | `hal_spi_transfer(&hal_spi0, …)` com o *chip select* 0 |
| Sensor de temperatura ADT7420 (I²C, `0x4B`) | `hal_i2c_write_read(&hal_i2c0, 0x4B, …)` |
| Saída de áudio (conector de fone) | `hal_pwm_start(HAL_PWM_AUDIO)`, com o canal 0 do PWM |
| USB-UART | `hal_uart_puts`, `hal_uart_getc`; com interrupção, `hal_uart_dev_read` |
| Botão central (BTNC) | *Reset* do SoC: o *bootloader* volta a esperar um programa (ou carrega o do cartão) |

## Inicialização

1. O núcleo começa na Boot ROM, em `0x00000000`. O *bootloader* espera um programa pela UART ou, se houver um gravado no cartão microSD, o carrega.
2. O programa é copiado para `0x80000800`, e o *bootloader* salta para lá.
3. O código de partida do pacote (`start.s`) aponta a pilha para o fim da RAM, zera a `.bss` e chama o `main()`.

Variáveis globais com valor inicial já vêm prontas no binário; as sem valor começam em zero. Não há construtores nem `atexit`: se o `main()` retornar, o núcleo fica parado num laço.
