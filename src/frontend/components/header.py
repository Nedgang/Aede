##########
# IMPORT #
##########
from nicegui import ui


##########
# HEADER #
##########
class Header(ui.header):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.classes("justify-between")
        with self:
            with ui.row().classes("items-center"):
                ui.image("logo/logo_temporaire.png").classes("w-130")
                self.search_form_button = ui.button(
                    icon="wysiwyg",
                ).tooltip("Request formulary")
                ui.label(
                    "Variants discovered on a GRCh38 build, annotated with VEP v116.2"
                )
            ui.switch("Dark mode").bind_value(ui.dark_mode()).props("color=white")
