"""Build, tamanho e envio de programas para o SoC RISC-V Azedinha.

Compila com o GCC RISC-V do PlatformIO (xPack 13.2, newlib) do mesmo jeito que o makefile do repositório do
SoC: sem a biblioteca de partida do compilador (o framework traz o start.s e o linker script), -O2 e
-fno-tree-loop-distribute-patterns. O programa sai como .elf (para o GDB) e .bin (para o bootloader).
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
    SIZEPROGREGEXP=r"^(?:\.text|\.rodata|\.data)\s+(\d+).*",
    SIZEDATAREGEXP=r"^(?:\.data|\.bss)\s+(\d+).*",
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
        ElfToBin=Builder(
            action=env.VerboseAction("$OBJCOPY -O binary $SOURCES $TARGET", "Gerando $TARGET"),
            suffix=".bin",
        )
    ),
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
    target_bin = env.ElfToBin(os.path.join("$BUILD_DIR", "${PROGNAME}"), target_elf)
    env.Depends(target_bin, "checkprogsize")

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
