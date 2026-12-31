"""Build, tamanho e envio de programas para o SoC RISC-V Azedinha.

Compila com o GCC RISC-V do PlatformIO (xPack 13.2, newlib) do mesmo jeito que o makefile do repositório do
SoC: sem a biblioteca de partida do compilador (o framework traz o start.s e o linker script), -O2 e
-fno-tree-loop-distribute-patterns. O programa sai como .elf (para o GDB), .bin (para o bootloader, pela UART) e
.img (para copiar como /boot/app.img na FAT do cartão), os dois pelo tools/mkimage.py do pacote.

A memória do programa vem de board_build.mem (auto, ram ou ddr2), como o MEM= do makefile do SoC: com auto, um
programa que não cabe na RAM é dividido entre a RAM e a DDR2 (builder/liga.py).
"""

import os

from SCons.Script import AlwaysBuild, Builder, Default, DefaultEnvironment

env = DefaultEnvironment()
platform = env.PioPlatform()
board = env.BoardConfig()

MARCH = board.get("build.march", "rv32im_zicsr")
MABI = board.get("build.mabi", "ilp32")
PREFIXO = "riscv-none-elf-"

env.Replace(
    AR=PREFIXO + "gcc-ar",
    AS=PREFIXO + "gcc",       # o gcc monta os .s e aceita as flags de depuração (-g2, -Og) do pio debug
    CC=PREFIXO + "gcc",
    CXX=PREFIXO + "g++",
    GDB=PREFIXO + "gdb",
    OBJCOPY=PREFIXO + "objcopy",
    RANLIB=PREFIXO + "gcc-ranlib",
    SIZETOOL=PREFIXO + "size",
    ARFLAGS=["rc"],
    PROGSUFFIX=".elf",
    SIZEPROGREGEXP=r"^(?:\.text|\.rodata|\.data|\.fast_text|\.fast_data)\s+(\d+).*",
    SIZEDATAREGEXP=r"^(?:\.data|\.bss|\.fast_data|\.fast_bss)\s+(\d+).*",
    SIZECHECKCMD="$SIZETOOL -A -d $SOURCES",
    SIZEPRINTCMD="$SIZETOOL -B -d $SOURCES",
)

env.Append(
    ASFLAGS=["-c", "-march=" + MARCH, "-mabi=" + MABI],
    ASPPFLAGS=["-march=" + MARCH, "-mabi=" + MABI, "-x", "assembler-with-cpp"],
    CCFLAGS=[
        "-march=" + MARCH,
        "-mabi=" + MABI,
        "-O2",
        "-g",
        "-fno-tree-loop-distribute-patterns",   # sem libc no FreeRTOS: laços não viram memset/memcpy
        "-ffunction-sections",
        "-fdata-sections",
        "-msmall-data-limit=64",               # objetos de até 64 bytes em .sdata/.sbss: na RAM com o link_ddr2.ld
    ],
    CPPDEFINES=[("F_CPU", "$BOARD_F_CPU")],
    LINKFLAGS=[
        "-march=" + MARCH,
        "-mabi=" + MABI,
        "-nostartfiles",
        "-nostdlib",
        "-Wl,--gc-sections",
        "-Wl,-Map=" + os.path.join("$BUILD_DIR", "${PROGNAME}.map"),
    ],
    LIBS=["c_nano", "gcc"],   # string.h e aritmética do compilador; a HAL não depende de nenhuma das duas
    BUILDERS=dict(
        # Binário contíguo (programa só na RAM) ou imagem segmentada (programa com partes na DDR2)
        ElfToBin=Builder(
            action=env.VerboseAction('"$PYTHONEXE" "$MKIMAGE" $SOURCES $TARGET', "Gerando $TARGET"),
            suffix=".bin",
        ),
        # Sempre a imagem segmentada: o /boot/app.img que o estágio 2 do boot carrega da FAT do cartão
        ElfToImg=Builder(
            action=env.VerboseAction('"$PYTHONEXE" "$MKIMAGE" --segmentada $SOURCES $TARGET', "Gerando $TARGET"),
            suffix=".img",
        ),
    ),
)

FW = platform.get_package_dir("framework-azedinha") or ""
env.Replace(MKIMAGE=os.path.join(FW, "tools", "mkimage.py"))

# Memória do programa: o $LINK passa pelo builder/liga.py, que troca o link.ld pelo link_ddr2.ld quando preciso
MEM = str(board.get("build.mem", "auto")).lower()
if MEM not in ("auto", "ram", "ddr2"):
    env.Exit(f"board_build.mem desconhecido: {MEM} (use auto, ram ou ddr2)")

LIMITE_RAM = (int(board.get("upload.maximum_size")), int(board.get("upload.maximum_ram_size")))


def limites(elf):
    """Programa dividido (o link_ddr2.ld cria a .fast_text): o limite do checkprogsize passa a ser a RAM e a DDR2
    juntas. Quem barra um estouro da RAM é o próprio linker. Um programa só na RAM continua medido contra a RAM."""
    try:
        with open(elf, "rb") as f:
            dividido = b".fast_text" in f.read()
    except OSError:
        dividido = False
    ddr2 = int(board.get("build.ddr2_size", 0)) if dividido else 0
    board.update("upload.maximum_size", LIMITE_RAM[0] + ddr2)
    board.update("upload.maximum_ram_size", LIMITE_RAM[1] + ddr2)
    return dividido


def ajusta_limites(target, source, env):
    if limites(target[0].get_abspath()):
        print("Programa dividido entre a RAM e a DDR2: o tamanho abaixo é contra as duas juntas")


limites(env.subst(os.path.join("$BUILD_DIR", "${PROGNAME}.elf")))   # o ELF da última build (upload sem religar)
env.Replace(
    LIGA=os.path.join(platform.get_dir(), "builder", "liga.py"),
    LINK='"$PYTHONEXE" "$LIGA" %s "%s" "%s" %sgcc' % (
        MEM, os.path.join(FW, "linker", "link.ld"), os.path.join(FW, "linker", "link_ddr2.ld"), PREFIXO),
)

if not env.get("PIOFRAMEWORK"):
    env.Exit("Escolha um framework no platformio.ini: framework = azedinha-baremetal ou azedinha-freertos")

#
# Alvos
#

if "nobuild" in env.subst("$BUILD_TARGETS"):
    target_elf = os.path.join("$BUILD_DIR", "${PROGNAME}.elf")
    target_bin = os.path.join("$BUILD_DIR", "${PROGNAME}.bin")
else:
    target_elf = env.BuildProgram()
    env.AddPostAction(target_elf, ajusta_limites)
    target_bin = env.ElfToBin(os.path.join("$BUILD_DIR", "${PROGNAME}"), target_elf)
    target_img = env.ElfToImg(os.path.join("$BUILD_DIR", "${PROGNAME}"), target_elf)
    env.Depends(target_bin, ["checkprogsize", target_img])

AlwaysBuild(env.Alias("nobuild", target_bin))
target_buildprog = env.Alias("buildprog", target_bin, target_bin)

target_size = env.Alias(
    "size", target_elf, env.VerboseAction("$SIZEPRINTCMD", "Calculando o tamanho de $SOURCE")
)
AlwaysBuild(target_size)

#
# Envio pela UART: o upload.py do framework reinicia o SoC pelo depurador, espera o bootloader e manda o .bin
#

protocolo = env.subst("$UPLOAD_PROTOCOL") or "azedinha-uart"
if protocolo != "azedinha-uart":
    env.Exit(f"upload_protocol desconhecido: {protocolo} (use azedinha-uart)")

env.Replace(
    UPLOADER=os.path.join(platform.get_package_dir("framework-azedinha") or "", "tools", "upload.py"),
    UPLOADERFLAGS=["-p", '"$UPLOAD_PORT"', "-b", "$UPLOAD_SPEED", "--no-monitor"],
    UPLOADCMD='"$PYTHONEXE" "$UPLOADER" $UPLOADERFLAGS -f "$SOURCE"',
)
if str(board.get("upload.save_sd", "no")).lower() in ("yes", "1", "true"):   # board_upload.save_sd = yes
    env.Append(UPLOADERFLAGS=["--save"])

upload_actions = [
    env.VerboseAction(env.AutodetectUploadPort, "Procurando a porta serial..."),
    env.VerboseAction("$UPLOADCMD", "Enviando $SOURCE"),
]
AlwaysBuild(env.Alias("upload", target_bin, upload_actions))

Default([target_buildprog, target_size])
