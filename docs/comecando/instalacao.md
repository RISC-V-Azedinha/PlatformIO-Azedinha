# Instalação

Você precisa de três coisas: o PlatformIO, permissão para usar a porta serial e a FPGA gravada com o SoC.

## PlatformIO

=== "VS Code"

    1. Instale o [VS Code](https://code.visualstudio.com/).
    2. Na aba de extensões, instale a extensão **PlatformIO IDE**.
    3. Reabra o VS Code. Os comandos do PlatformIO ficam no ícone da formiga, na barra lateral, e nos botões da barra de status (✓ compila, → envia, 🔌 abre o monitor serial).

=== "Terminal"

    ```bash
    pip install platformio      # ou: pipx install platformio
    pio --version
    ```

Na primeira compilação, o PlatformIO baixa sozinho a plataforma, o compilador RISC-V (GCC 13.2) e o pacote com a HAL e o FreeRTOS. Não é preciso instalar mais nada.

## Porta serial

A placa aparece como uma porta serial pelo mesmo cabo USB que a alimenta: `/dev/ttyUSB0` no Linux (às vezes `/dev/ttyUSB1`), `/dev/cu.usbserial-*` no macOS e `COMx` no Windows.

No Linux, o seu usuário precisa estar no grupo `dialout`:

```bash
sudo usermod -aG dialout $USER     # depois, saia e entre de novo na sessão
```

Para descobrir a porta, compare a lista com a placa ligada e desligada:

```bash
pio device list
```

## FPGA gravada com o SoC

O PlatformIO envia o programa para o *bootloader* do SoC, que precisa já estar na FPGA. Baixe o *bitstream* da sua placa na [página de releases do SoC](https://github.com/RISC-V-Azedinha/RISC-V/releases): `soc_top_nexys_a7.bit` ou `soc_top_nexys4.bit`.

=== "openFPGALoader"

    O [openFPGALoader](https://github.com/trabucayre/openFPGALoader) grava a FPGA sem o Vivado:

    ```bash
    openFPGALoader -b nexys_a7_100 soc_top_nexys_a7.bit        # na FPGA (até desligar a placa)
    openFPGALoader -b nexys_a7_100 -f soc_top_nexys_a7.bit     # na flash: a placa já liga com o SoC
    ```

    Para a Nexys 4, confira o nome da placa em `openFPGALoader --list-boards`, ou use o Vivado.

=== "Vivado"

    No *Hardware Manager* do Vivado: *Open Target* → *Auto Connect* → *Program Device*, escolhendo o `.bit`. Para gravar na flash, use o `.mcs` da mesma release (*Add Configuration Memory Device*).

Com o SoC gravado, o *bootloader* fica esperando um programa pela UART (ou carrega o que estiver gravado no cartão microSD).

!!! tip "Use o *bitstream* da mesma release"
    A plataforma usa a HAL de uma release específica do SoC: a do pacote `framework-azedinha` que o `platform.json` indica (hoje, a v3.1.0). Grave o *bitstream* dessa release, porque a HAL conhece os periféricos e o mapa de memória daquele *hardware*. Quando o *hardware* não muda entre duas releases, as notas da mais nova avisam: a v2.2.0, por exemplo, usa o mesmo *bitstream* da v2.1.0. Já a v3.0.0 mudou os endereços dos periféricos: um programa compilado com ela não funciona num *bitstream* da v2.x, nem o contrário.

## Atualizando

A cada release do SoC, a plataforma passa a apontar para o pacote novo. Para trazer a atualização:

```bash
pio pkg update -g -p https://github.com/RISC-V-Azedinha/PlatformIO-Azedinha.git
```

Na compilação seguinte, o PlatformIO baixa o `framework-azedinha` novo sozinho. Confira nas notas da release se o *bitstream* mudou; se mudou, grave o novo.

Próximo passo: [Primeiro projeto](primeiro-projeto.md).
