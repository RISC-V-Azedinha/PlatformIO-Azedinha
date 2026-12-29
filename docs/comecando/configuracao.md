# Configuração

## Opções do `platformio.ini`

| Opção | Padrão | Efeito |
|---|---|---|
| `board` | — | `azedinha_nexys_a7` ou `azedinha_nexys4`; o software é o mesmo, muda só o nome |
| `framework` | — | `azedinha-baremetal` (só a HAL) ou `azedinha-freertos` (HAL e FreeRTOS) |
| `upload_port` | detectada | Porta serial da placa, como `/dev/ttyUSB0` ou `COM5` |
| `monitor_speed` | 9600 | Use **921600**, a velocidade da UART do SoC |
| `board_build.march` | `rv32im_zicsr` | `rv32i_zicsr` gera código sem multiplicação e divisão em *hardware* (a libgcc faz por software) |
| `board_build.ldscript` | do pacote | Outro *linker script*; o padrão põe o programa em `0x80000800` |
| `board_upload.save_sd` | `no` | `yes` também grava o programa no cartão microSD: a placa passa a iniciar com ele, sem o computador |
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

## Arquivos do pacote que o projeto pode substituir

Um arquivo com o mesmo nome em `include/` do projeto tem prioridade sobre o do pacote:

| Arquivo | Quando substituir |
|---|---|
| `FreeRTOSConfig.h` | Para mudar o tamanho do *heap*, o número de prioridades, o *tick* ou ligar recursos do *kernel*. Copie o [original](https://github.com/RISC-V-Azedinha/RISC-V/blob/main/sw/platform/freertos/FreeRTOSConfig.h) e mude só o necessário: o relógio e os endereços do CLINT precisam continuar iguais |
| `soc_config.h` | Para um *bitstream* com outro mapa de memória ou outros periféricos, gerado pelo `make soc-config` do repositório do SoC a partir do `soc_config.yml` dele |

## Bibliotecas

A ligação usa `-nostdlib` com a newlib-nano e a libgcc:

- **Funcionam:** `string.h` (`memcpy`, `strlen`, `strcmp`…), `stdint.h`, `stdbool.h`, `stddef.h` e a aritmética de 64 bits.
- **Não funcionam:** `printf`, `malloc` e os arquivos da libc, porque o SoC não tem as chamadas de sistema que eles pedem. Para texto, use `hal_uart_puts`; para memória dinâmica com o FreeRTOS, `pvPortMalloc` e `vPortFree`.

O *linker* descarta as funções que o programa não usa (`--gc-sections`), então incluir um cabeçalho da HAL não aumenta o binário por si só.

## Onde fica o quê no programa

| Região | Endereço | Tamanho |
|---|---|---|
| Reservado para o *bootloader* | `0x80000000` | 2 KB |
| Programa: código, constantes, dados e `.bss` | `0x80000800` | até 254 KB, junto com a pilha |
| Pilha do `main()` | desce do fim da RAM, `0x80040000` | o que sobrar |

O `pio run` mostra o uso no fim da compilação (`RAM:` e `Flash:`). Como tudo fica na mesma RAM, os dois números contam a mesma memória de 254 KB: o de `Flash` é o código e os dados iniciais, e o de `RAM`, os dados e a `.bss`. Com o FreeRTOS, o *heap* de 96 KB entra na `.bss`.
