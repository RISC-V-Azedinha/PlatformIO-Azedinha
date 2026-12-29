# Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| `could not open port /dev/ttyUSB0: Permission denied` | O usuário não está no grupo `dialout` | `sudo usermod -aG dialout $USER` e entre de novo na sessão |
| `could not open port ...: No such file or directory` | Porta errada ou placa desligada | `pio device list`; defina `upload_port` no `platformio.ini` |
| `a placa não respondeu em 10 s` | A FPGA não está gravada com o SoC, ou a porta é a do JTAG | Grave o *bitstream* ([Instalação](instalacao.md#fpga-gravada-com-o-soc)); tente a outra porta `ttyUSB` |
| O envio funciona, mas o monitor mostra caracteres estranhos | Velocidade errada | `monitor_speed = 921600` |
| O monitor não mostra as primeiras linhas | O programa as imprimiu antes de o monitor abrir a porta | Normal: faça o programa esperar uma tecla, ou imprima de novo periodicamente |
| A placa liga com um programa antigo | O programa foi gravado no cartão microSD (`board_upload.save_sd`) | Apague o cartão com `upload.py --erase-sd` ([Configuração](configuracao.md#opcoes-do-platformioini)) |
| `*** EXCECAO: instrucao ilegal ...` na UART (com FreeRTOS: `*** FreeRTOS: excecao (mcause 0x00000002)`) | O programa executou algo que o processador não tem | Confira o `board_build.march`; procure o endereço (`mepc`) no `.elf` (abaixo) |
| `*** EXCECAO: erro de acesso no load` (ou `store`; `mcause` 5 ou 7 com FreeRTOS) | Ponteiro para um endereço sem memória nem periférico | O `mtval` traz o endereço; veja o [mapa de memória](../placa.md#mapa-de-memoria) |
| `*** FreeRTOS: heap do FreeRTOS esgotado` | Pilhas e filas maiores que o *heap* de 96 KB | Pilhas menores em `xTaskCreate`, ou um `FreeRTOSConfig.h` próprio com mais *heap* |
| `*** FreeRTOS: estouro de pilha na tarefa (<nome> ...)` | A pilha da tarefa é pequena para o que ela faz | Aumente a pilha dela em `xTaskCreate` |
| `region 'ram' overflowed` na ligação | O programa não cabe nos 254 KB | Reduza o *heap* do FreeRTOS ou vetores globais; `-Os` |
| `undefined reference to '_write'` (ou `_sbrk`) | `printf`, `malloc` ou `stdio` da libc | Use as funções da HAL ([Configuração](configuracao.md#bibliotecas)) |

## Achar o código de um endereço

As mensagens de exceção trazem o endereço da instrução (`mepc`). Para saber de que função ele é:

```bash
pio pkg exec -p toolchain-riscv -- riscv-none-elf-addr2line -f -e .pio/build/nexys_a7/program.elf 0x80001234
pio pkg exec -p toolchain-riscv -- riscv-none-elf-objdump -d .pio/build/nexys_a7/program.elf | less
```
