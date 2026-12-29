"""Frameworks azedinha-baremetal e azedinha-freertos.

Os dois usam o pacote framework-azedinha, gerado do repositório do SoC a cada release (scripts/empacota_pio.py):

- azedinha-baremetal: HAL, código de partida e linker script;
- azedinha-freertos: o anterior, mais o kernel do FreeRTOS, o port oficial para RISC-V com o tick no CLINT, a
  integração com a PLIC e a HAL segura para tarefas (-DHAL_OS_FREERTOS).

O projeto pode substituir arquivos de configuração do pacote colocando a sua versão em include/:
soc_config.h (outro bitstream) e FreeRTOSConfig.h. O linker script muda com board_build.ldscript.
"""

import os

from SCons.Script import DefaultEnvironment

env = DefaultEnvironment()
platform = env.PioPlatform()
board = env.BoardConfig()

FW = platform.get_package_dir("framework-azedinha")
if not FW or not os.path.isdir(FW):
    env.Exit("Pacote framework-azedinha não instalado")

RTOS = "azedinha-freertos" in env.get("PIOFRAMEWORK", [])
KERNEL = os.path.join(FW, "FreeRTOS-Kernel")
PORT = os.path.join(KERNEL, "portable", "GCC", "RISC-V")

# Ordem de busca: o include/ do projeto primeiro, para os seus soc_config.h e FreeRTOSConfig.h valerem
caminhos = ["$PROJECT_INCLUDE_DIR", os.path.join(FW, "bsp")]
if RTOS:
    caminhos += [
        os.path.join(FW, "freertos"),
        os.path.join(KERNEL, "include"),
        PORT,
        os.path.join(PORT, "chip_specific_extensions", "RISCV_MTIME_CLINT_no_extensions"),
    ]
caminhos.append(os.path.join(FW, "config"))
env.Prepend(CPPPATH=caminhos)

if RTOS:
    env.Append(CPPDEFINES=["HAL_OS_FREERTOS"])

ldscript = board.get("build.ldscript", os.path.join(FW, "linker", "link.ld"))
env.Replace(LDSCRIPT_PATH=ldscript)   # o PlatformIO passa o -T ao linker

fontes = ["-<*>", "+<bsp/>", "+<startup/>"]
if RTOS:
    fontes += [
        "+<freertos/>",
        "+<FreeRTOS-Kernel/tasks.c>",
        "+<FreeRTOS-Kernel/queue.c>",
        "+<FreeRTOS-Kernel/list.c>",
        "+<FreeRTOS-Kernel/timers.c>",
        "+<FreeRTOS-Kernel/event_groups.c>",
        "+<FreeRTOS-Kernel/stream_buffer.c>",
        "+<FreeRTOS-Kernel/portable/GCC/RISC-V/port.c>",
        "+<FreeRTOS-Kernel/portable/GCC/RISC-V/portASM.S>",
        "+<FreeRTOS-Kernel/portable/MemMang/heap_4.c>",
    ]

env.BuildSources(os.path.join("$BUILD_DIR", "FrameworkAzedinha"), FW, src_filter=fontes)
