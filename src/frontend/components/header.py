##########
# IMPORT #
##########
from nicegui import ui


##########
# HEADER #
##########
class Header(ui.header):
    def __init__(self, variants_type: list, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.classes("justify-between")
        with self:
            with ui.row().classes("items-center"):
                ui.image("logo/logo_temporaire.png").classes("w-130")
                self.search_form_button = ui.button(
                    icon="wysiwyg",
                ).tooltip("Toggle request formulary")
                with ui.card().tight(), ui.row().classes("items-center"):
                    self.quick_variant_type = (
                        ui.select(
                            label="Variant type",
                            options=variants_type,
                            multiple=True,
                        )
                        .props("dense")
                        .tooltip("Select variant_type for quick search")
                    )
                    self.quick_input = (
                        ui.input(label="Quick search")
                        .classes("w-64")
                        .props("dense")
                        .tooltip("Quick search format: chr:pos, chr:start-end, gene")
                    )
                ui.link("Variant search", "/search").classes("text-h6")
                ui.label("Methodology").classes("text-h6")
            ui.switch("Dark mode").bind_value(ui.dark_mode()).props("color=white")
