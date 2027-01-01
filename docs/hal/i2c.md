# I²C

O I²C fala com o sensor de temperatura da placa (ADT7420, endereço `0x4B`) e, pelo Pmod JC, com outros dispositivos no mesmo barramento, a 100 ou 400 kHz. O hardware está descrito em [I²C](https://risc-v-azedinha.github.io/RISC-V/latest/perifericos/i2c/).

## Referência

| Função | Uso |
|---|---|
| `hal_i2c_init(&hal_i2c0, hz)` | Liga o controlador na maior frequência que não passa de `hz` (100000 ou 400000); retorna a obtida |
| `hal_i2c_pmod(&hal_i2c0, ligado)` | Leva o barramento também aos pinos 3 (SCL) e 4 (SDA) do Pmod JC |
| `hal_i2c_write(&hal_i2c0, end, dados, n)` | START, endereço com escrita, `n` bytes, STOP |
| `hal_i2c_read(&hal_i2c0, end, dados, n)` | START, endereço com leitura, `n` bytes (o último com NACK), STOP |
| `hal_i2c_write_read(&hal_i2c0, end, w, nw, r, nr)` | Escreve `nw` bytes (por exemplo, o número do registrador) e, com START repetido, lê `nr` |
| `hal_i2c_scan(&hal_i2c0, achados, max)` | Procura dispositivos de `0x08` a `0x77`; retorna quantos responderam |

Os endereços são de 7 bits. Cada função retorna `HAL_I2C_OK` ou um erro: `HAL_I2C_NACK` (ninguém reconheceu o endereço ou um byte), `HAL_I2C_ARB` (outro mestre ganhou o barramento) ou `HAL_I2C_TIMEOUT` (o dispositivo segurou o SCL por mais de 50 ms).

## Exemplo: temperatura da placa

```c
#include "hal/hal_uart.h"
#include "hal/hal_i2c.h"
#include "hal/hal_timer.h"

// Lê o ADT7420 uma vez por segundo, em centésimos de grau.
int main(void) {
    hal_uart_init();
    hal_i2c_init(&hal_i2c0, 100000);
    while (1) {
        uint8_t reg = 0x00, t[2];                       // registrador 0: temperatura, 13 bits
        if (hal_i2c_write_read(&hal_i2c0, 0x4B, &reg, 1, t, 2) != HAL_I2C_OK) {
            hal_uart_puts("sensor nao respondeu\r\n");
        } else {
            int16_t bruto = (int16_t)((t[0] << 8) | t[1]) >> 3;   // 1/16 °C por unidade
            int c = bruto * 100 / 16;
            char b[16]; int n = 0;
            b[n++] = '0' + c / 1000 % 10; b[n++] = '0' + c / 100 % 10; b[n++] = ',';
            b[n++] = '0' + c / 10 % 10;   b[n++] = '0' + c % 10;      b[n] = 0;
            hal_uart_puts(b); hal_uart_puts(" C\r\n");
        }
        hal_timer_delay_ms(1000);
    }
}
```

O sensor fica perto da FPGA e costuma marcar alguns graus acima da temperatura ambiente.

Para executar, crie um projeto com `framework = azedinha-baremetal` (ver [Primeiro projeto](../comecando/primeiro-projeto.md)), salve o programa como `src/main.c` e envie-o com `pio run -t upload -t monitor`.
