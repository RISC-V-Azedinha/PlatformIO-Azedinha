# RISC-V Azedinha para firmware

Esta é a documentação para quem **escreve programas** para o SoC RISC-V Azedinha: um processador RISC-V de 32 bits com uma unidade de redes neurais (NPU), que roda numa FPGA Nexys A7 ou Nexys 4. O programa é escrito em C, com a HAL do SoC e, se quiser, o FreeRTOS, e é compilado e enviado pelo [PlatformIO](https://platformio.org/), no VS Code ou no terminal.

Para entender como o processador e os periféricos são feitos por dentro, veja a [documentação do SoC](https://risc-v-azedinha.github.io/RISC-V/).

## Em três passos

1. **[Instale](comecando/instalacao.md)** o PlatformIO e grave o SoC na FPGA.
2. **[Crie um projeto](comecando/primeiro-projeto.md)** a partir do projeto inicial e envie para a placa:

    ```bash
    cd inicial
    pio run -t upload -t monitor
    ```

3. **Veja a tela de boas-vindas**: no monitor VGA, o logo girando e o tempo no ar; nos LEDs, uma luz correndo; no terminal, um console com comandos. Agora edite `src/main.c` e envie de novo.

## O que tem aqui

<div class="grid cards" markdown>

- **[Começando](comecando/instalacao.md)**

    Instalação, primeiro projeto, opções do `platformio.ini` e soluções para os problemas mais comuns.

- **[A placa](placa.md)**

    O que o programa tem à disposição: processador, memória, mapa de endereços, periféricos e interrupções.

- **[HAL](hal/index.md)**

    As funções em C para LEDs, chaves, botões, *displays*, UART, temporizador, interrupções, DMA, VGA e NPU, com um programa de exemplo em cada página.

- **[FreeRTOS](freertos.md)**

    Tarefas, filas, semáforos e a HAL segura para tarefas: o DMA, a NPU e a UART esperam por interrupção sem travar o resto do programa.

</div>

## Exemplos

| Exemplo | *Framework* | O que faz |
|---|---|---|
| `inicial` | `azedinha-freertos` | Tela de boas-vindas: logo animado na VGA, LEDs, *display* e console na UART. É o ponto de partida de um projeto novo |
| `blink` | `azedinha-baremetal` | Uma luz percorre os LEDs; o programa mais curto possível |
| `freertos-tarefas` | `azedinha-freertos` | Cinco tarefas: console, LEDs, relatório periódico e duas de carga |
| `freertos-hal` | `azedinha-freertos` | Três tarefas dividem o DMA e a UART; termina com `RTOS PASS` |

Os exemplos ficam em [`examples/`](https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha/tree/main/examples) no repositório da plataforma. Veja [Exemplos](exemplos.md).
