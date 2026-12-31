# Armazenamento no cartão microSD

O cartão microSD faz o papel da *flash* de um microcontrolador. O pacote traz duas partições, cada uma com o seu sistema de arquivos:

| Partição | Sistema de arquivos | Para quê |
|---|---|---|
| 1 | FAT ([FatFs](https://elm-chan.org/fsw/ff/) R0.16) | Arquivos trocados com o computador: dados, *logs* em CSV, o `/boot/app.img` do boot |
| 2 | LittleFS (v2.11.3) | Configurações e dados que não podem se corromper numa queda de energia |

As bibliotecas são compiladas junto com o *framework*, nos dois (`azedinha-baremetal` e `azedinha-freertos`), como uma biblioteca estática: só entra no programa o que ele usa. Com o FreeRTOS, as duas partições são seguras para várias tarefas.

O cartão precisa das partições. Formate-o pela placa, com o programa `sd_formatar` do repositório do SoC, ou pelo computador, com `tools/sd_image.py --formatar` ([Preparar o cartão](https://risc-v-azedinha.github.io/RISC-V/dev/software/armazenamento/#preparar-o-cartao)). As duas formas apagam o cartão.

## Cabeçalhos

| Cabeçalho | O que traz |
|---|---|
| `fs.h` | `fs_montar()` (as duas partições), `fs_montar_fat()` (só a FAT, em qualquer cartão com MBR), `fs_desmontar()`, `fs_formatar()` e os volumes `fs_fat` e `fs_lfs` |
| `ff.h` | A API da FatFs: `f_open`, `f_read`, `f_write`, `f_printf`, `f_opendir`... no volume `"0:"` |
| `lfs.h` | A API do LittleFS, sobre o `fs_lfs`; `fs_lfs_abrir()` abre um arquivo sem `malloc` |
| `kv.h` | Chave-valor no LittleFS, como o NVS do ESP32: `kv_set`, `kv_get`, `kv_del`, `kv_set_u32`, `kv_get_u32`. Cada `kv_set` é atômico |
| `relogio.h` | Data e hora por *software*, a partir do `mtime`, guardadas no LittleFS: `relogio_acertar`, `relogio_agora`, `relogio_texto` |

## Exemplo

```c
#include "hal/hal_uart.h"
#include "fs.h"
#include "ff.h"
#include "kv.h"

int main(void) {
    hal_uart_init();
    if (fs_montar() != FS_OK) {
        hal_uart_puts("sem cartao ou sem as particoes\r\n");
        for (;;) { }
    }

    /* Conta os inícios da placa: sobrevive a resets e a quedas de energia */
    uint32_t n = kv_get_u32("inicios", 0) + 1;
    kv_set_u32("inicios", n);

    /* Uma linha num CSV que o computador abre */
    FIL f;
    if (f_open(&f, "/log.csv", FA_WRITE | FA_OPEN_APPEND) == FR_OK) {
        f_printf(&f, "%u\n", n);
        f_close(&f);
    }

    fs_desmontar();
    for (;;) { }
}
```

`fs_montar()` devolve `FS_SEM_CARTAO` sem cartão e `FS_SEM_FORMATO` num cartão sem as partições. Um LittleFS em branco é formatado na primeira montagem.

Os exemplos completos estão no repositório do SoC: `sd_arquivos` (FAT), `sd_kv` (chave-valor), `sd_relogio` (data e hora) e `rtos_sd` (duas tarefas no cartão).

## O programa no cartão

Com o estágio 2 do boot gravado no cartão (`make boot2-sd`, no repositório do SoC), a placa inicia com o arquivo `/boot/app.img` da FAT. Para trocar o programa, há duas formas:

- `board_upload.save_sd = yes` no `platformio.ini`: o `pio run -t upload` manda o programa ao estágio 2, que o grava como `/boot/app.img`;
- copiar o `.pio/build/<env>/program.img` para o cartão no computador, com o nome `/boot/app.img`.

Mais detalhes em [Armazenamento no cartão](https://risc-v-azedinha.github.io/RISC-V/dev/software/armazenamento/) e [Boot em dois estágios](https://risc-v-azedinha.github.io/RISC-V/dev/software/boot/#boot-em-dois-estagios-programa-na-fat-do-cartao), na documentação do SoC.
