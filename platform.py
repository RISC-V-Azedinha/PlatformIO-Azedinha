from platformio.public import PlatformBase


class AzedinhaPlatform(PlatformBase):

    def is_embedded(self):
        # O envio usa o upload.py do framework-azedinha, não um pacote "uploader"; sem isto, o pio debug
        # trataria o programa como nativo do PC (sem target remote nem load)
        return True

    def configure_debug_session(self, debug_config):
        # O servidor do GDB usa a mesma porta serial do envio (upload_port), se o projeto a definir
        porta = debug_config.env_options.get("upload_port")
        servidor = debug_config.server or {}
        if porta and "--porta" not in servidor.get("arguments", []):
            servidor["arguments"].extend(["--porta", porta])
