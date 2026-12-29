# Primeiro projeto

O jeito mais rápido de começar é copiar o projeto `inicial`, que já mostra a placa funcionando, e editá-lo.

## Criar o projeto

=== "VS Code"

    1. Abra a **PIO Home** (ícone da casa na barra de status do PlatformIO).
    2. *Platforms* → *Advanced Installation*, cole `https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git` e instale.
    3. *Projects & Configuration* → *Create New Project*… ou, para partir do projeto inicial, *Project Examples*, escolha `azedinha: inicial` e *Import*.

=== "Terminal"

    ```bash
    git clone --depth 1 https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
    cp -r PlatformIO-Azedinha/examples/inicial meu-projeto
    cd meu-projeto
    ```

    No `platformio.ini` copiado, troque `platform = azedinha` pelo endereço da plataforma, para o projeto funcionar em qualquer computador:

    ```ini
    platform = https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
    ```

O projeto fica assim:

```text
meu-projeto/
├── platformio.ini     # placa, framework e porta
├── include/           # cabeçalhos do projeto (e, se quiser, FreeRTOSConfig.h e soc_config.h próprios)
└── src/
    ├── main.c         # as três tarefas: tela, LEDs e console
    ├── tela.c, tela.h # texto, linhas e o logo na VGA
    └── fonte5x7.c     # fonte bitmap 5x7 (ASCII e acentos)
```

```ini
[env:nexys_a7]
platform  = https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
board     = azedinha_nexys_a7          ; ou azedinha_nexys4
framework = azedinha-freertos          ; ou azedinha-baremetal, sem FreeRTOS
monitor_speed = 921600
```

## Compilar, enviar e ver a saída

```bash
pio run                        # compila: .pio/build/nexys_a7/program.elf e program.bin
pio run -t upload              # envia para a placa
pio device monitor             # abre o terminal da UART (Ctrl+C sai)
pio run -t upload -t monitor   # tudo de uma vez
```

No VS Code, são os botões ✓ (compilar), → (enviar) e 🔌 (monitor) da barra de status.

O envio reinicia o processador sozinho: não é preciso apertar nada na placa. O `upload.py` usa uma linha de controle da porta serial para pedir o *reset* ao controlador de depuração do SoC, espera o *bootloader* responder e manda o programa, que começa a rodar logo em seguida.

## O que o projeto inicial faz

| Onde | O quê | Tarefa |
|---|---|---|
| Monitor VGA | Logo girando, tempo no ar e o que fazer em seguida | `tarefa_tela`, a cada 40 ms |
| LEDs LD0 a LD15 | Uma luz indo e voltando | `tarefa_leds`, a cada 60 ms |
| LEDs RGB LD16 e LD17 | Vermelho e azul trocando de lugar | `tarefa_leds` |
| *Display* de 7 segmentos | Segundos desde o *reset* | `tarefa_leds` |
| Botão BTNU | Troca a cor do logo | `tarefa_leds` |
| UART (monitor serial) | Console: `a` ajuda, `i` informações, `c` troca a cor | `tarefa_console`, acordada pela interrupção da UART |

```text
RISC-V Azedinha: projeto inicial (FreeRTOS V11.3.3)
  a  esta ajuda
  i  informações: tempo no ar, memória livre e tarefas
  c  troca a cor do logo (o botão BTNU também troca)
Edite src/main.c e envie de novo com: pio run -t upload -t monitor
no ar há 5 s; heap livre: 92784 bytes; tarefas: 5
```

A ajuda é impressa assim que o programa começa, antes de o monitor abrir a porta, e por isso pode não aparecer. Digite `a` para vê-la.

As três tarefas rodam ao mesmo tempo, revezando a CPU pelo escalonador do FreeRTOS: a do console tem a maior prioridade e responde na hora, mesmo com a tela sendo redesenhada.

## Próximos passos

- Mude o texto da tela em `tarefa_tela` e envie de novo.
- Leia as chaves com `hal_switches_read()` e mostre o valor no *display* ([GPIO](../hal/gpio.md)).
- Crie uma tarefa nova com `xTaskCreate` ([FreeRTOS](../freertos.md)).
- Copie dados com o DMA ou rode uma camada na NPU ([DMA](../hal/dma.md), [NPU](../hal/npu.md)).
- Ajuste a compilação e o envio no `platformio.ini` ([Configuração](configuracao.md)).
