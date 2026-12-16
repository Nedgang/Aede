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
                            options=variants_type,
                            value=variants_type[0],
                            multiple=True,
                            on_change=lambda event: (
                                self.quick_search_button.enable()
                                if event.value
                                else self.quick_search_button.disable()
                            ),
                        )
                        .props("dense")
                        .tooltip("Select variant_type for quick search")
                    )
                    self.quick_input = (
                        ui.input(label="Quick search")
                        .classes("w-64")
                        .props("dense")
                        .tooltip("Quick search in format: chr:pos, chr:start-end, gene")
                    )
                self.quick_search_button = (
                    ui.button(icon="search")
                    .classes("h-8 w-9")
                    .tooltip("Launch quick search")
                )
            ui.switch("Dark mode").bind_value(ui.dark_mode()).props("color=white")
