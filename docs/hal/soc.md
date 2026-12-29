# Identificação do SoC

O SoC tem um registrador de identificação (`sysid`) que diz qual *bitstream* está na placa: a versão, o núcleo, o relógio, os periféricos presentes e o commit de que ele foi sintetizado. A HAL lê essa identificação e a compara com a configuração para a qual o programa foi compilado. Assim, um *bitstream* antigo ou de outra configuração é avisado logo na partida, em vez de aparecer como um defeito estranho.

!!! note "Versão"
    O `sysid` existe a partir do SoC v2.3, e as funções desta página, a partir do *framework* 2.3. Num *bitstream* mais antigo, `hal_soc_info()` responde `false` e `hal_soc_check()` responde `SOC_CHECK_SEM_SYSID`, sem derrubar o programa.

## Referência

| Função | Uso |
|---|---|
| `hal_soc_info(&info)` | Preenche `info` (`version`, `clk_hz`, `features`, `core`, `build`). Retorna `false` num *bitstream* sem o `sysid` |
| `hal_soc_check(verbose)` | Compara o *bitstream* com a configuração do programa. Com `verbose`, imprime a identificação e as diferenças pela UART (chame `hal_uart_init()` antes) |
| `hal_soc_core_name(core)` | Nome do núcleo: `"monociclo"`, `"multiciclo"` ou `"pipeline"` |

`hal_soc_check()` retorna:

- `SOC_CHECK_OK`: mesma versão maior.menor e todos os periféricos com que o programa conta estão no *bitstream*;
- `SOC_CHECK_SEM_SYSID`: *bitstream* anterior à v2.3, ou outro SoC;
- `SOC_CHECK_VERSAO`: a versão maior.menor do *bitstream* é diferente da do programa;
- `SOC_CHECK_FALTA_PERIFERICO`: algum periférico que o programa espera foi deixado fora da síntese.

Uma diferença só na correção (o terceiro número da versão) não é erro, e periféricos a mais no *bitstream* também não.

Os valores com que a comparação é feita vêm do `soc_config.h` do pacote: `SOC_VERSION` (`maior << 16 | menor << 8 | correção`), `SOC_FEATURES` (a máscara de periféricos) e `SOC_FEATURE_<X>`, um bit por periférico. Para testar um periférico específico:

```c
soc_info_t s;
if (hal_soc_info(&s) && (s.features & SOC_FEATURE_NPU)) {
    // a NPU está no bitstream
}
```

## Exemplo

```c
#include "hal/hal_uart.h"
#include "hal/hal_soc.h"

int main(void) {
    hal_uart_init();

    // Imprime, por exemplo, "[soc] SoC v2.3.0, nucleo multiciclo, 100 MHz, build 1a2b3c4d"
    if (hal_soc_check(true) != SOC_CHECK_OK) {
        hal_uart_puts("Grave o bitstream da release do framework.\r\n");
    }

    soc_info_t s;
    if (hal_soc_info(&s) && s.core == SOC_CORE_MULTICICLO) {
        hal_uart_puts("Rodando no nucleo multiciclo\r\n");
    }
    while (1);
}
```

O `pio run -t upload` mostra a mesma identificação antes de enviar o programa (`Placa: SoC v2.3.0 (multiciclo, 100 MHz, build ...)`), e o servidor do GDB a mostra ao conectar e no comando `monitor info`.

Os registradores estão descritos em [Identificação do SoC](https://risc-v-azedinha.github.io/RISC-V/latest/soc/identificacao/), na documentação do SoC.
