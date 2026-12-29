# Exemplos

Os exemplos ficam em [`examples/`](https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha/tree/main/examples). Para rodar um:

```bash
git clone --depth 1 https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
cd PlatformIO-Azedinha/examples/inicial
pio run -t upload -t monitor
```

Os `platformio.ini` dos exemplos usam `platform = azedinha`, a plataforma já instalada. Se o PlatformIO não a encontrar, instale-a com `pio pkg install -g -p https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git`, ou troque a linha pelo endereço.

## `inicial`

O ponto de partida de um projeto novo, com `azedinha-freertos`. Três tarefas:

- **tela:** na VGA, o logo girando, o tempo no ar e a instrução para editar e enviar de novo. Mostra texto com acentos (fonte 5x7 em `fonte5x7.c`), linhas e animação sem piscar (apaga o quadro anterior desenhando-o com a cor do fundo).
- **leds:** uma luz indo e voltando nos 16 LEDs, os LEDs RGB trocando de cor, os segundos no *display* e o botão BTNU trocando a cor do logo.
- **console:** comandos pela UART, com a recepção por interrupção: `a` ajuda, `i` informações (tempo no ar, *heap* livre, tarefas), `c` troca a cor.

Detalhes em [Primeiro projeto](comecando/primeiro-projeto.md#o-que-o-projeto-inicial-faz).

## `blink`

O programa mais curto, com `azedinha-baremetal`: uma luz percorre os LEDs, e a UART conta as voltas. Usa `hal_leds_write`, `hal_timer_delay_ms` e `hal_uart_puts`.

## `freertos-tarefas`

Cinco tarefas com prioridades diferentes:

- **console** (prioridade 3): a única que escreve na UART. Recebe de uma fila os relatórios e as teclas digitadas, que a interrupção da UART põe na mesma fila; digitar uma tecla imprime `tecla: x`;
- **pisca** (2): alterna o LD0 a cada 250 ms com `xTaskDelayUntil` e mede, pelo `mtime`, o erro de cada período;
- **relatorio** (2): a cada segundo, manda à fila os contadores das tarefas de carga, o erro máximo do período, o *heap* livre e a menor folga de pilha;
- **carga_a** e **carga_b** (1): laços que nunca bloqueiam; só avançam juntas porque o *tick* divide o tempo entre elas. LD8 a LD15 mostram o progresso.

```text
[t=1s] A=1452020 B=1452763 pisca=4 erro_max=996us heap=90832 pilha_min=193
```

## `freertos-hal`

O teste da HAL segura para tarefas: três tarefas copiam *buffers* com o DMA e escrevem linhas longas na UART ao mesmo tempo, e uma quarta ecoa o que chega pela UART. Quando o programa imprimir `PRONTO`, digite `ok`. Ele termina com `RTOS PASS` se todas as cópias estiverem certas e nenhum byte recebido se perdeu. Veja [FreeRTOS](freertos.md#tarefas-que-dividem-a-uart-e-o-dma).

## Exemplos da HAL

Cada página da [HAL](hal/index.md) termina com um programa completo (`azedinha-baremetal`) para o periférico dela: GPIO, UART, temporizador, interrupções, DMA, VGA e NPU.
