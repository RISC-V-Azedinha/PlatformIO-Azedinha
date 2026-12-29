# FreeRTOS

Com `framework = azedinha-freertos`, o programa roda sobre o [FreeRTOS](https://www.freertos.org/), um sistema operacional de tempo real pequeno, o mesmo do ESP-IDF da Espressif. Um programa se divide em **tarefas** independentes que o *kernel* alterna sozinho: uma pisca um LED, outra atende a UART, outra calcula, e cada uma é escrita como se tivesse a CPU só para ela.

| Item | Valor |
|---|---|
| Versão do *kernel* | V11.3.3, *port* oficial `portable/GCC/RISC-V`, sem modificações |
| *Tick* | 1 ms, gerado pelo temporizador do CLINT |
| Escalonamento | Preemptivo, 5 prioridades (0 é a ociosa), com divisão de tempo entre tarefas de mesma prioridade |
| Memória dinâmica | `heap_4`, com 96 KB |
| Pilha das interrupções | 2 KB, separada das pilhas das tarefas |
| Interrupções externas | Pela PLIC, registradas com `hal_irq_register`, como no *bare-metal* |
| Ociosidade | A tarefa ociosa executa `wfi`: o núcleo dorme até a próxima interrupção |

A documentação do *kernel* (tarefas, filas, semáforos, *timers*) está em [freertos.org](https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/00-Developer-docs). Esta página mostra o que é específico do SoC.

## Um programa com FreeRTOS

```c
#include "FreeRTOS.h"
#include "task.h"
#include "freertos_port.h"
#include "hal/hal_gpio.h"
#include "hal/hal_uart.h"

static void tarefa_pisca(void *arg) {
    (void)arg;
    TickType_t ultimo = xTaskGetTickCount();
    for (;;) {
        hal_leds_write(hal_leds_read() ^ 1);
        xTaskDelayUntil(&ultimo, pdMS_TO_TICKS(250));   // período exato de 250 ms
    }
}

int main(void) {
    hal_uart_init();
    freertos_plataforma_init();          // PLIC e tratador de interrupções do FreeRTOS

    xTaskCreate(tarefa_pisca, "pisca", configMINIMAL_STACK_SIZE, NULL, 1, NULL);

    vTaskStartScheduler();               // liga o tick e as interrupções; não retorna
    return 0;
}
```

`freertos_plataforma_init()` inicializa a PLIC, habilita a interrupção externa e aponta o tratador de interrupções para o do FreeRTOS. As interrupções só são ligadas quando o escalonador começa, então as ISRs se registram entre as duas chamadas:

```c
freertos_plataforma_init();
hal_uart_dev_irq_enable(&hal_uart0);     // recepção da UART por interrupção
hal_dma_irq_enable();                    // fim do DMA por interrupção
hal_npu_irq_enable();                    // fim da NPU por interrupção
/* xTaskCreate(...) */
vTaskStartScheduler();
```

## A HAL dentro de tarefas

Com o FreeRTOS, a HAL é compilada com `-DHAL_OS_FREERTOS` e passa a ser segura para tarefas:

- **Espera sem ocupar a CPU:** com a interrupção habilitada, `hal_dma_memcpy`, `hal_npu_wait_done` e `hal_uart_dev_read` bloqueiam só a tarefa que chamou, até a interrupção chegar. As outras continuam rodando.
- **Um periférico, uma tarefa por vez:** cada driver tem um mutex. Duas tarefas que chamam `hal_uart_puts` ao mesmo tempo produzem duas linhas inteiras, nunca misturadas; para várias operações seguidas no mesmo periférico, segure-o com `hal_dma_lock()`/`hal_dma_unlock()` ou `hal_npu_lock()`/`hal_npu_unlock()`.
- **ISRs:** um *callback* registrado com `hal_irq_register` roda dentro da interrupção. Para acordar uma tarefa, use as funções `...FromISR` do FreeRTOS (`xSemaphoreGiveFromISR`, `xQueueSendFromISR`, `vTaskNotifyGiveFromISR`).

Os detalhes estão em [Sincronização](hal/sincronizacao.md).

### Tarefas que dividem a UART e o DMA

O exemplo `freertos-hal` põe três tarefas de mesma prioridade copiando *buffers* com o DMA e escrevendo linhas longas na UART, enquanto uma quarta ecoa o que chega pela recepção por interrupção. Ele confere todas as cópias e a recepção e termina com `RTOS PASS`:

```text
copias_a=0000002000
copias_b=0000002000
copias_c=0000002000
erros_dma=0000000000
rx_perdidos=0000000000
RTOS PASS
```

## Erros

Os ganchos de erro do *kernel* imprimem uma mensagem na UART e param a CPU:

| Situação | Mensagem |
|---|---|
| Estouro de pilha de uma tarefa | `*** FreeRTOS: estouro de pilha na tarefa (<nome> ...)` |
| `pvPortMalloc` sem memória (criação de tarefa, fila...) | `*** FreeRTOS: heap do FreeRTOS esgotado` |
| `configASSERT` falhou | `*** FreeRTOS: configASSERT (<arquivo> <linha>)` |
| Exceção (instrução ilegal, acesso inválido...) | `*** FreeRTOS: excecao (mcause ...)` |

A mensagem traz também o `mcause`, o `mepc` (endereço da instrução) e o `mtval`. Para achar a função de um endereço, veja [Problemas comuns](comecando/problemas.md#achar-o-codigo-de-um-endereco).

## Configuração

O `FreeRTOSConfig.h` do pacote serve para a maioria dos programas. Para mudar algo, copie o [original](https://github.com/RISC-V-Azedinha/RISC-V/blob/main/sw/platform/freertos/FreeRTOSConfig.h) para o `include/` do projeto e edite; ele passa a valer no lugar do do pacote.

| Opção | Valor | Observação |
|---|---|---|
| `configTICK_RATE_HZ` | 1000 | *Tick* de 1 ms |
| `configTOTAL_HEAP_SIZE` | 96 KB | Pilhas das tarefas, filas e semáforos saem daqui; `xPortGetFreeHeapSize()` informa o que sobra |
| `configMINIMAL_STACK_SIZE` | 256 palavras (1 KB) | Pilha da tarefa ociosa e referência para as demais |
| `configISR_STACK_SIZE_WORDS` | 512 palavras (2 KB) | Pilha das interrupções |
| `configMAX_PRIORITIES` | 5 | Prioridades de 0 (ociosa) a 4 |
| `configCHECK_FOR_STACK_OVERFLOW` | 2 | Confere a pilha a cada troca de tarefa |

!!! warning "Não mude o relógio nem os endereços do CLINT"
    `configCPU_CLOCK_HZ`, `configMTIME_BASE_ADDRESS` e `configMTIMECMP_BASE_ADDRESS` descrevem o *hardware*; com outros valores, o *tick* fica errado ou não acontece.

## Memória

`xTaskCreate` pede a pilha em **palavras** de 4 bytes: `configMINIMAL_STACK_SIZE * 2` é uma pilha de 2 KB. Cada tarefa consome do *heap* a pilha e cerca de 100 bytes do seu descritor, e cada fila, os itens e cerca de 80 bytes.

Medido na placa, com o GCC 13.2 e `-O2`:

| Programa | Código | RAM (com o *heap* de 96 KB) | *Heap* livre |
|---|---|---|---|
| `inicial` (3 tarefas) | 25 KB | 103 KB | 92.784 bytes |
| `freertos-tarefas` (5 tarefas e uma fila) | 21 KB | 103 KB | 90.832 bytes |
| `freertos-hal` (5 tarefas) | 22 KB | 109 KB | 87.408 bytes |

O `xPortGetFreeHeapSize()` e o `uxTaskGetStackHighWaterMark()` mostram as folgas com o programa rodando.

## Como funciona por dentro

O *port* usa o modo de máquina do RISC-V e o temporizador do CLINT: a cada *tick*, a interrupção do temporizador troca de tarefa se preciso, e as interrupções externas passam pela PLIC até o *callback* registrado. A descrição completa, com o tratamento de *traps* e os testes do porte, está na [documentação do SoC](https://risc-v-azedinha.github.io/RISC-V/latest/software/freertos/).
