# Depuração com o GDB

O SoC tem um depurador em *hardware*, ligado à mesma porta USB do envio. Com ele, o GDB para o programa, anda linha a linha, mostra e muda variáveis e registradores, sem nada a mais no programa e sem outro cabo.

!!! note "Precisa do *bitstream* v2.1 ou mais novo"
    O acesso à memória, a escrita de registradores e a parada no `ebreak`, que o GDB usa, entraram no SoC na v2.1. Com um *bitstream* mais antigo, o servidor avisa que o SoC não respondeu.

## No VS Code

1. Abra o projeto e clique em **Run and Debug** (ou aperte ++f5++), escolhendo **PIO Debug**.
2. O PlatformIO compila com informação de depuração, envia o programa pelo depurador e para no começo do `main()`.
3. Use os botões de sempre: continuar, passar por cima (*step over*), entrar (*step into*), sair, e clique ao lado do número da linha para pôr um *breakpoint*.

As variáveis locais e globais, a pilha de chamadas e os registradores (inclusive os CSRs, em *Registers*) aparecem no painel lateral. A saída da UART do programa aparece no **Debug Console**.

## No terminal

```bash
pio debug --interface=gdb -- -x .pioinit
```

ou, para controlar cada passo, com o servidor e o GDB separados:

```bash
python3 ~/.platformio/packages/framework-azedinha/tools/gdbserver.py -p /dev/ttyUSB0
```

```text
$ pio pkg exec -p toolchain-riscv -- riscv-none-elf-gdb .pio/build/nexys_a7/program.elf
(gdb) target extended-remote :3333
(gdb) monitor reset halt
(gdb) load
(gdb) break main
(gdb) continue
(gdb) next
(gdb) print contador
(gdb) info registers a0 sp pc
(gdb) p/x $mcause
```

## O que dá para fazer

| | |
|---|---|
| *Breakpoints* | Quantos quiser no programa (o GDB troca a instrução por um `ebreak`); quatro de *hardware* (`hbreak`) |
| Passo a passo | Por linha (`next`, `step`) ou por instrução (`stepi`) |
| Variáveis e memória | Ler e escrever qualquer endereço do [mapa de memória](placa.md#mapa-de-memoria), inclusive os periféricos |
| Registradores | Ler e escrever x0 a x31 e o PC; ler os CSRs (`mstatus`, `mepc`, `mcause`, `mtval`…) |
| Pausa | Ctrl-C no GDB (ou o botão de pausa do VS Code) para o programa onde estiver |
| *Watchpoints* | Dois de *hardware* (`watch`, `rwatch`, `awatch`), de até 4 bytes cada: o programa para logo depois do acesso. Os acessos do DMA e da NPU não são vigiados |

Para reiniciar o programa do começo, use `monitor reset halt` (ou o botão de reiniciar do VS Code): o SoC inteiro volta ao estado de *reset*, com o programa ainda na memória, parado na primeira instrução.

## Configuração

O `pio debug` já vem configurado: não precisa de `debug_tool`. A porta serial é a mesma do envio; para fixá-la:

```ini
upload_port = /dev/ttyUSB0
```

Outras opções úteis:

| Opção | Efeito |
|---|---|
| `debug_init_break = tbreak setup` | Para em outra função no começo (o padrão é `tbreak main`) |
| `debug_init_break =` | Não para no começo |
| `debug_build_flags = -O0 -g3` | Sem otimização: as variáveis locais sempre aparecem (o padrão é `-Og`) |

## Cuidados

- **O tempo para junto.** Com o programa parado, o `mtime`, o DMA e a NPU também param; o *tick* do FreeRTOS retoma de onde estava. A UART e a VGA continuam: um byte que chegar com o programa parado pode se perder.
- **Ler um periférico tem efeito.** Mostrar o registrador de dados da UART no GDB tira um byte da fila, como no programa.
- **Interrupções no passo a passo.** Se uma interrupção estiver pendente, um `stepi` pode entrar no tratador.
- **Ao desconectar,** o servidor apaga os *breakpoints* e deixa o programa rodando. O `pio run -t upload` seguinte também limpa o que a sessão de depuração deixou.
