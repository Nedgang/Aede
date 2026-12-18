##########
# IMPORT #
##########
from nicegui import ui


##########
# FOOTER #
##########
class Footer(ui.footer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        with self:
            ui.label("GRCh38 build, annotated with VEP v116.2 and dbSNP 158")
