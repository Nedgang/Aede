##########
# IMPORT #
##########
import glob
import os
import time

from nicegui import ui


##########
# FOOTER #
##########
class Footer(ui.footer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.classes("justify-between")
        with self:
            ui.label("GRCh38 build, annotated with VEP v116.2 and dbSNP 158")
            ui.label(
                f"""Last update: {
                    time.strftime(
                        "%d-%m-%Y",
                        time.gmtime(
                            max(
                                [
                                    os.path.getmtime(path)
                                    for path in glob.iglob("../**", recursive=True)
                                    if "__pycache__" not in path and "venv" not in path
                                ]
                            )
                        ),
                    )
                }"""
            )
