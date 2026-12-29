/*
 * blink: um LED percorre os 16 LEDs da placa e a UART conta as voltas. Sem FreeRTOS.
 *
 *     pio run -t upload -t monitor
 */

#include <stdint.h>
#include "hal/hal_gpio.h"
#include "hal/hal_timer.h"
#include "hal/hal_uart.h"

static void imprime_numero(uint32_t v) {
    char buf[11];
    int i = 10;
    buf[i] = '\0';
    do {
        buf[--i] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    hal_uart_puts(&buf[i]);
}

int main(void) {
    hal_uart_init();
    hal_uart_puts("blink: ola do SoC RISC-V Azedinha\r\n");

    for (uint32_t volta = 1;; volta++) {
        for (int led = 0; led < 16; led++) {
            hal_leds_write((uint16_t)(1u << led));
            hal_timer_delay_ms(50);
        }
        hal_uart_puts("volta ");
        imprime_numero(volta);
        hal_uart_puts("\r\n");
    }
}
