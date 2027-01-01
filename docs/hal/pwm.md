# PWM

O temporizador tem quatro saídas PWM com a mesma frequência e ciclos de trabalho independentes. Elas chegam aos pinos 1 a 4 do Pmod JD, e a saída 0 também à saída de áudio da placa (o conector de fone). O hardware está descrito em [Temporizador e PWM](https://risc-v-azedinha.github.io/RISC-V/latest/perifericos/timer/).

## Referência

| Função | Uso |
|---|---|
| `hal_pwm_init(freq_hz)` | Programa a frequência, com as saídas em 0; retorna os passos do período (a resolução) |
| `hal_pwm_set_permil(ch, permil)` | Ciclo de trabalho do canal `ch` (0 a 3) em milésimos, de 0 a 1000 |
| `hal_pwm_set_pulse_us(ch, us)` | Largura do pulso em microssegundos (servos) |
| `hal_pwm_set_raw(ch, passos)` | Largura do pulso em passos do período |
| `hal_pwm_polaridade(mascara)` | Inverte as saídas cujo bit está em 1 |
| `hal_pwm_start(saidas)` | Liga o contador e as saídas: `HAL_PWM_PMOD`, `HAL_PWM_AUDIO` ou as duas |
| `hal_pwm_stop()` | Desliga tudo |

A troca do ciclo de trabalho vale no começo do próximo período, sem pulso cortado. A resolução é o relógio de 100 MHz dividido pela frequência: 100.000 passos a 1 kHz, 2 milhões a 50 Hz.

| Uso | Como |
|---|---|
| LED com brilho regulável | `hal_pwm_init(1000)`, `hal_pwm_set_permil(ch, 0 a 1000)` |
| Servo | `hal_pwm_init(50)`, `hal_pwm_set_pulse_us(ch, 1000 a 2000)` |
| Tom no fone | `hal_pwm_init(440)`, `hal_pwm_set_permil(0, 500)`, `hal_pwm_start(HAL_PWM_AUDIO)` |

## Exemplo: escala no fone

```c
#include "hal/hal_pwm.h"
#include "hal/hal_timer.h"

// Toca dó, ré, mi, fá, sol, lá, si e dó na saída de áudio, em laço.
int main(void) {
    static const uint32_t notas[] = { 262, 294, 330, 349, 392, 440, 494, 523 };
    while (1) {
        for (int i = 0; i < 8; i++) {
            hal_pwm_init(notas[i]);
            hal_pwm_set_permil(0, 500);                 // onda quadrada
            hal_pwm_start(HAL_PWM_AUDIO);
            hal_timer_delay_ms(300);
        }
        hal_pwm_stop();
        hal_timer_delay_ms(1000);
    }
}
```

Para executar, crie um projeto com `framework = azedinha-baremetal` (ver [Primeiro projeto](../comecando/primeiro-projeto.md)), salve o programa como `src/main.c` e envie-o com `pio run -t upload -t monitor`.
