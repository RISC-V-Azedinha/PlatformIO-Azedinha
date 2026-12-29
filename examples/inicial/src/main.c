/*
 * Projeto inicial do SoC RISC-V Azedinha.
 *
 * Três tarefas do FreeRTOS mostram que a placa, o PlatformIO e o firmware estão funcionando:
 *
 *   tela     a saída VGA mostra o logo girando, o tempo no ar e o que fazer em seguida;
 *   leds     uma luz corre pelos 16 LEDs, os LEDs RGB mudam de cor e o display mostra os segundos;
 *            o botão BTNU troca a cor do logo;
 *   console  na UART (pio device monitor), digite "a" para ver os comandos.
 *
 * Edite este arquivo e envie de novo com:  pio run -t upload -t monitor
 */

#include <stdint.h>

#include "FreeRTOS.h"
#include "task.h"

#include "freertos_port.h"
#include "hal/hal_gpio.h"
#include "hal/hal_os.h"
#include "hal/hal_uart.h"
#include "hal/hal_vga.h"
#include "tela.h"

static const uint8_t CORES_LOGO[] = { COR(2, 6, 3), COR(7, 5, 0), COR(7, 2, 2), COR(3, 7, 1), COR(5, 3, 3) };
static volatile uint32_t g_cor = 0;   /* índice em CORES_LOGO; trocado pelo botão e pelo console */

static uint32_t segundos_no_ar(void) {
    return xTaskGetTickCount() / configTICK_RATE_HZ;
}

static char *numero(char *fim, uint32_t v) {   /* escreve v em decimal terminando em fim; retorna o início */
    *fim = '\0';
    do { *--fim = (char)('0' + v % 10); v /= 10; } while (v);
    return fim;
}

/* ---------------------------------------------------------------------------------------------------------- */

static void tarefa_tela(void *arg) {
    (void)arg;
    const int cx = VGA_WIDTH / 2, cy = 104, raio = 46;

    hal_vga_clear(COR_FUNDO);
    tela_texto_centrado(14, "RISC-V Azedinha", COR_TEXTO, 2);
    tela_texto_centrado(170, "Edite src/main.c e envie de novo:", COR_TEXTO, 1);
    tela_texto_centrado(184, "pio run -t upload -t monitor", COR_DESTAQUE, 1);
    tela_texto_centrado(206, "Documentação:", COR_DISCRETA, 1);
    tela_texto_centrado(218, "risc-v-azedinha.github.io/PlatformIO-Azedinha", COR_DISCRETA, 1);

    uint8_t angulo = 0;
    uint32_t mostrado = UINT32_MAX;
    TickType_t proximo = xTaskGetTickCount();
    for (;;) {
        tela_logo(cx, cy, raio, angulo, COR_FUNDO);          /* apaga o quadro anterior */
        angulo += 2;
        tela_logo(cx, cy, raio, angulo, CORES_LOGO[g_cor]);

        uint32_t s = segundos_no_ar();
        if (s != mostrado) {
            char buf[40], num[12];
            char *p = buf;
            for (const char *q = "no ar há "; *q; ) *p++ = *q++;
            for (const char *q = numero(&num[11], s); *q; ) *p++ = *q++;
            for (const char *q = " s"; *q; ) *p++ = *q++;
            *p = '\0';
            tela_retangulo(0, 36, VGA_WIDTH, 10, COR_FUNDO);
            tela_texto_centrado(38, buf, COR_DISCRETA, 1);
            mostrado = s;
        }
        vTaskDelayUntil(&proximo, pdMS_TO_TICKS(40));       /* 25 quadros por segundo */
    }
}

/* ---------------------------------------------------------------------------------------------------------- */

static void tarefa_leds(void *arg) {
    (void)arg;
    int pos = 0, passo = 1;
    uint8_t fase = 0;
    uint32_t botao_antes = 0;

    hal_seg7_enable(0xFF);
    for (;;) {
        hal_leds_write((uint16_t)(1u << pos));
        pos += passo;
        if (pos == 15 || pos == 0) passo = -passo;

        fase += 4;   /* LEDs RGB: vermelho e azul trocam de lugar devagar */
        hal_rgb_set(RGB_LD16, fase, 0, (uint8_t)(255 - fase));
        hal_rgb_set(RGB_LD17, (uint8_t)(255 - fase), 0, fase);

        hal_seg7_write_dec(segundos_no_ar());

        uint32_t botao = hal_gpio_read(GPIO_BTN, GPIO_BTN_UP);
        if (botao && !botao_antes) g_cor = (g_cor + 1) % sizeof(CORES_LOGO);
        botao_antes = botao;

        vTaskDelay(pdMS_TO_TICKS(60));
    }
}

/* ---------------------------------------------------------------------------------------------------------- */

static void escreve(const char *s) { hal_uart_dev_puts(&hal_uart0, s); }

static void ajuda(void) {
    escreve("\r\n"
            "RISC-V Azedinha: projeto inicial (FreeRTOS " tskKERNEL_VERSION_NUMBER ")\r\n"
            "  a  esta ajuda\r\n"
            "  i  informações: tempo no ar, memória livre e tarefas\r\n"
            "  c  troca a cor do logo (o botão BTNU também troca)\r\n"
            "Edite src/main.c e envie de novo com: pio run -t upload -t monitor\r\n");
}

static void tarefa_console(void *arg) {
    (void)arg;
    char num[12];
    ajuda();
    for (;;) {
        char c;
        if (hal_uart_dev_read(&hal_uart0, &c, 1, HAL_OS_FOREVER) != 1) continue;
        switch (c) {
            case 'i':
                escreve("no ar há ");        escreve(numero(&num[11], segundos_no_ar()));
                escreve(" s; heap livre: "); escreve(numero(&num[11], (uint32_t)xPortGetFreeHeapSize()));
                escreve(" bytes; tarefas: "); escreve(numero(&num[11], uxTaskGetNumberOfTasks()));
                escreve("\r\n");
                break;
            case 'c':
                g_cor = (g_cor + 1) % sizeof(CORES_LOGO);
                escreve("cor trocada\r\n");
                break;
            case '\r': case '\n':
                break;
            default:
                ajuda();
        }
    }
}

/* ---------------------------------------------------------------------------------------------------------- */

int main(void) {
    hal_uart_init();
    freertos_plataforma_init();            /* PLIC e tratador de interrupções do FreeRTOS */
    hal_uart_dev_irq_enable(&hal_uart0);   /* recepção da UART por interrupção (hal_uart_dev_read) */

    xTaskCreate(tarefa_console, "console", configMINIMAL_STACK_SIZE * 2, NULL, 3, NULL);
    xTaskCreate(tarefa_tela,    "tela",    configMINIMAL_STACK_SIZE * 2, NULL, 2, NULL);
    xTaskCreate(tarefa_leds,    "leds",    configMINIMAL_STACK_SIZE,     NULL, 1, NULL);

    vTaskStartScheduler();
    freertos_erro_fatal("vTaskStartScheduler retornou", "heap", (uint32_t)xPortGetFreeHeapSize());
}
