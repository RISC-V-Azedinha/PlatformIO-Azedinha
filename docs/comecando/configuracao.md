# Configuração

## Opções do `platformio.ini`

| Opção | Padrão | Efeito |
|---|---|---|
| `board` | — | `azedinha_nexys_a7` ou `azedinha_nexys4`; o software é o mesmo, muda só o nome |
| `framework` | — | `azedinha-baremetal` (só a HAL) ou `azedinha-freertos` (HAL e FreeRTOS) |
| `upload_port` | detectada | Porta serial da placa, como `/dev/ttyUSB0` ou `COM5` |
| `monitor_speed` | 9600 | Use **921600**, a velocidade da UART do SoC |
| `board_build.march` | `rv32im_zicsr` | `rv32i_zicsr` gera código sem multiplicação e divisão em *hardware* (a libgcc faz por software) |
| `board_build.mem` | `auto` (Nexys A7), `ram` (Nexys 4) | Onde fica o programa: `auto` liga na RAM e, se não couber, divide entre a RAM e a DDR2; `ram` só na RAM (um programa grande demais dá erro); `ddr2` sempre dividido. Veja [Onde fica o quê no programa](#onde-fica-o-que-no-programa) |
| `board_build.ldscript` | do pacote | Outro *linker script*; o padrão põe o programa em `0x80000800` |
| `board_upload.save_sd` | `no` | `yes` também grava o programa no cartão microSD: a placa passa a iniciar com ele, sem o computador. Com o estágio 2 do boot no cartão, o programa vai para `/boot/app.img` na FAT; sem ele, para os blocos fixos |
| `build_flags` | — | Flags a mais, como `-DDEBUG` ou `-Os` |
| `build_unflags` | — | Remove flags do padrão (`-O2 -g -ffunction-sections -fdata-sections`) |

Exemplo, com otimização para tamanho e o programa gravado no cartão:

```ini
[env:nexys_a7]
platform  = https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
board     = azedinha_nexys_a7
framework = azedinha-freertos
monitor_speed = 921600
upload_port   = /dev/ttyUSB0
build_unflags = -O2
build_flags   = -Os
board_upload.save_sd = yes
```

Para a placa voltar a esperar um programa pela UART depois de gravar no cartão, apague-o com o `upload.py` do pacote:

```bash
python3 ~/.platformio/packages/framework-azedinha/tools/upload.py -p /dev/ttyUSB0 --erase-sd
```

## Arquivos gerados

| Arquivo | Para quê |
|---|---|
| `.pio/build/<env>/program.elf` | O GDB (`pio debug`) e o `nm`/`objdump` |
| `.pio/build/<env>/program.bin` | O envio pela UART (`pio run -t upload`). Programa só na RAM: o binário contíguo. Programa dividido: a imagem segmentada |
| `.pio/build/<env>/program.img` | Sempre a imagem segmentada: copiada no computador como `/boot/app.img` na FAT do cartão, a placa passa a iniciar com ela ([boot em dois estágios](https://risc-v-azedinha.github.io/RISC-V/dev/software/boot/#boot-em-dois-estagios-programa-na-fat-do-cartao)) |

Os dois arquivos saem do `tools/mkimage.py` do pacote.

## Arquivos do pacote que o projeto pode substituir

Um arquivo com o mesmo nome em `include/` do projeto tem prioridade sobre o do pacote:

| Arquivo | Quando substituir |
|---|---|
| `FreeRTOSConfig.h` | Para mudar o tamanho do *heap*, o número de prioridades, o *tick* ou ligar recursos do *kernel*. Copie o [original](https://github.com/RISC-V-Azedinha/RISC-V/blob/main/sw/platform/freertos/FreeRTOSConfig.h) e mude só o necessário: o relógio e os endereços do CLINT precisam continuar iguais |
| `soc_config.h` | Para um *bitstream* com outro mapa de memória ou outros periféricos, gerado pelo `make soc-config` do repositório do SoC a partir do `soc_config.yml` dele |

## Bibliotecas

A ligação usa `-nostdlib` com a newlib-nano e a libgcc:

- **Funcionam:** `string.h` (`memcpy`, `strlen`, `strcmp`…), `stdint.h`, `stdbool.h`, `stddef.h` e a aritmética de 64 bits.
- **Não funcionam:** `printf`, `malloc` e os arquivos da libc, porque o SoC não tem as chamadas de sistema que eles pedem. Para texto, use `hal_uart_puts`; para memória dinâmica com o FreeRTOS, `pvPortMalloc` e `vPortFree`; para arquivos, o [armazenamento no cartão](../armazenamento.md) (FatFs e LittleFS), que vem no pacote.

O *linker* descarta as funções que o programa não usa (`--gc-sections`), então incluir um cabeçalho da HAL não aumenta o binário por si só.

## Onde fica o quê no programa

Com `board_build.mem = ram`, ou com `auto` e um programa que cabe na RAM, tudo fica na RAM:

| Região | Endereço | Tamanho |
|---|---|---|
| Reservado para o *bootloader* | `0x80000000` | 2 KB |
| Programa: código, constantes, dados e `.bss` | `0x80000800` | até 254 KB, junto com a pilha |
| Pilha do `main()` | desce do fim da RAM, `0x80040000` | o que sobrar |

O `pio run` mostra o uso no fim da compilação (`RAM:` e `Flash:`). Como tudo fica na mesma RAM, os dois números contam a mesma memória de 254 KB: o de `Flash` é o código e os dados iniciais, e o de `RAM`, os dados e a `.bss`. Com o FreeRTOS, o *heap* de 96 KB entra na `.bss`.

### Programa dividido entre a RAM e a DDR2 (Nexys A7)

Na Nexys A7, um programa que não cabe na RAM é ligado de novo com o `link_ddr2.ld` do pacote, e a compilação avisa:

```text
O programa não cabe na RAM: dividido entre a RAM e a DDR2 (link_ddr2.ld). Só roda na Nexys A7; board_build.mem = ram força a RAM.
Programa dividido entre a RAM e a DDR2: o tamanho abaixo é contra as duas juntas
```

A divisão é automática. Na RAM, de latência fixa, ficam a entrada do programa, as interrupções, o núcleo do FreeRTOS com o *heap* (e com ele as pilhas das tarefas), os objetos de até 64 bytes e a pilha do `main()`. Na DDR2, de 128 MB e com uma *cache* de 8 KB, ficam o resto do código, as constantes e as variáveis grandes. Um programa dividido não roda na Nexys 4, que não tem DDR2: o *bootloader* recusa a imagem com `segmento invalido`.

Para mudar a escolha caso a caso, use as macros de `mem_attrs.h`:

```c
#include "mem_attrs.h"

DMA_BUFFER static uint32_t pesos[2048];          /* o DMA ou a NPU leem: na RAM, alinhado a 16 bytes */
FAST_DATA  static int32_t  historico[256];       /* laço quente: na RAM */
BIG_DATA   static uint8_t  quadro[320 * 240];    /* grande: na DDR2 */
FAST_CODE  void trata_sensor(void) { /* ... */ } /* com prazo: na RAM */
```

Num programa só na RAM, as macros não mudam nada. O que mais pesa é o `DMA_BUFFER`: na CNN do MNIST, com os *buffers* da NPU na DDR2, a inferência fica 55% mais lenta; com eles na RAM, o programa dividido fica a 0,3% do programa inteiro na RAM. Os detalhes estão em [Hierarquia de memória](https://risc-v-azedinha.github.io/RISC-V/dev/soc/hierarquia/) e [Linker scripts](https://risc-v-azedinha.github.io/RISC-V/dev/software/linker/), na documentação do SoC.
