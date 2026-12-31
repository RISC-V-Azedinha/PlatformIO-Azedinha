# RISC-V Azedinha: plataforma do PlatformIO

[![Exemplos](https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha/actions/workflows/exemplos.yml/badge.svg)](https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha/actions/workflows/exemplos.yml)

Plataforma do [PlatformIO](https://platformio.org/) para o [SoC RISC-V Azedinha](https://github.com/RISC-V-Azedinha/RISC-V): núcleo RV32IM com NPU, numa FPGA Nexys A7 ou Nexys 4. Compila, envia e monitora firmware com a HAL do SoC e o FreeRTOS, no VS Code ou no terminal.

## Começando

A placa precisa estar gravada com o *bitstream* de uma [release do SoC](https://github.com/RISC-V-Azedinha/RISC-V/releases). Depois, um projeto só precisa de um `platformio.ini`:

```ini
[env:nexys_a7]
platform  = https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
board     = azedinha_nexys_a7
framework = azedinha-freertos        ; ou azedinha-baremetal
monitor_speed = 921600
```

```bash
pio run -t upload -t monitor
```

| | |
|---|---|
| Placas | `azedinha_nexys_a7`, `azedinha_nexys4` |
| *Frameworks* | `azedinha-baremetal` (HAL), `azedinha-freertos` (HAL e FreeRTOS) |
| Compilador | `platformio/toolchain-riscv` (GCC 13.2, xPack) |
| Envio | Pela UART, com o *bootloader* da placa (`upload_protocol = azedinha-uart`) |
| Memória | Na Nexys A7, um programa que não cabe nos 254 KB da RAM é dividido com a DDR2 de 128 MB sozinho |
| Armazenamento | FAT e LittleFS no cartão microSD, com chave-valor e relógio |

**Documentação: <https://risc-v-azedinha.github.io/PlatformIO-Azedinha/>**: instalação, primeiro projeto, a placa, a HAL de cada periférico e o FreeRTOS.

## Exemplos

| Exemplo | *Framework* | O que faz |
|---|---|---|
| [`inicial`](examples/inicial) | `azedinha-freertos` | Tela de boas-vindas: logo animado na VGA, LEDs, *display* e console na UART. Ponto de partida de um projeto novo |
| [`blink`](examples/blink) | `azedinha-baremetal` | Percorre os LEDs e conta as voltas na UART |
| [`freertos-tarefas`](examples/freertos-tarefas) | `azedinha-freertos` | Cinco tarefas: console pela UART, LEDs, relatório e carga |
| [`freertos-hal`](examples/freertos-hal) | `azedinha-freertos` | Três tarefas dividem o DMA e a UART; termina com `RTOS PASS` (digite `ok` quando pedir) |

```bash
cd examples/inicial
pio run -t upload -t monitor
```

## Como funciona

- **HAL, código de partida, *linker script*, FreeRTOS e `upload.py`** vêm do pacote `framework-azedinha`, gerado do repositório do SoC e anexado a cada release dele. O `platform.json` aponta para o pacote da release com que a plataforma foi testada.
- **`builder/main.py`** compila (`-O2`, sem a biblioteca de partida do compilador), gera o `.bin` (para a UART) e o `.img` (para o `/boot/app.img` do cartão) com o `mkimage.py` do pacote e chama o `upload.py`. A ligação passa pelo **`builder/liga.py`**, que divide entre a RAM e a DDR2 um programa que não cabe na RAM (`board_build.mem`).
- **`builder/frameworks/azedinha.py`** escolhe o que cada *framework* compila, mais o armazenamento no cartão (FatFs, LittleFS, chave-valor e relógio), como biblioteca.

Para testar uma HAL ainda não lançada, gere o pacote no repositório do SoC (`make pio-pacote`) e use no `platformio.ini`:

```ini
platform_packages = framework-azedinha @ file:///caminho/para/RISC-V/build/pio/framework-azedinha-<versão>.tar.gz
```

## Licença

[MIT](LICENSE). O pacote `framework-azedinha` traz o *kernel* do FreeRTOS, também sob a licença MIT.
