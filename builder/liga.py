"""Ligação com a escolha da memória (board_build.mem), como o MEM= do makefile do repositório do SoC.

Uso (montado pelo builder/main.py no lugar do $LINK):
    python liga.py <modo> <link.ld> <link_ddr2.ld> <gcc> <argumentos do gcc...>

    ram   liga com o linker script recebido (o link.ld do pacote, ou o do board_build.ldscript)
    ddr2  troca o link.ld do pacote pelo link_ddr2.ld: o programa é dividido entre a RAM e a DDR2
    auto  liga com o link.ld; se a região ram estourar, avisa e liga de novo com o link_ddr2.ld

O GNU ld não transborda uma região para outra sozinho, por isso a escolha é pelo programa inteiro. A divisão dentro
do link_ddr2.ld é automática: o que precisa de latência fixa (interrupções, núcleo do FreeRTOS, dados pequenos)
fica na RAM, e o resto vai para a DDR2.
"""

import subprocess
import sys

ESTOURO = ("region `ram' overflowed", "will not fit in region `ram'")


def troca(args, de, para):
    return [a.replace(de, para) if de in a else a for a in args]


def main():
    modo, ld_ram, ld_ddr2, *cmd = sys.argv[1:]
    if modo == "ddr2":
        cmd = troca(cmd, ld_ram, ld_ddr2)
    if modo != "auto":
        sys.exit(subprocess.call(cmd))

    r = subprocess.run(cmd, capture_output=True, text=True)
    saida = r.stdout + r.stderr
    if r.returncode != 0 and any(e in saida for e in ESTOURO) and any(ld_ram in a for a in cmd):
        print("O programa não cabe na RAM: dividido entre a RAM e a DDR2 (link_ddr2.ld). "
              "Só roda na Nexys A7; board_build.mem = ram força a RAM.")
        sys.exit(subprocess.call(troca(cmd, ld_ram, ld_ddr2)))
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
