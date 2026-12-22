##########
# IMPORT #
##########
from nicegui import ui

from src.frontend.aggrid.variant_frequencies import variant_frequencies
from src.frontend.parameters.variant_details_parameters import (
    complementary_freq_details,
    variant_details_label_column,
    variant_frequencies_label_column,
    variant_gnomad_label_column,
    variant_pop_group,
)


###################
# VARIANT DETAILS #
###################
class Variant_details(ui.card):
    def __init__(self, variant_type, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.classes("w-23/100 h-105")
        if variant_type == "SNV-Indel":
            self.variant_type = variant_type
            # Find back to parameters which info goes to which tab
            self.details_label_column = variant_details_label_column(variant_type)
            self.frequencies_label_column = variant_frequencies_label_column(
                variant_type
            )
            self.gnomAD_label_column = variant_gnomad_label_column(variant_type)
            self.selected_variant_details = {
                col: ""
                for col in list(self.details_label_column.values())
                + list(self.frequencies_label_column.values())
                + list(self.gnomAD_label_column.values())
            }
            # Card header
            with self:
                with ui.row().classes("w-full").classes("items-center"):
                    ui.label(f"Details on {variant_type}").classes("text-h5")
                # Create tabs and then populate them
                with ui.tabs().classes("w-full") as tabs:
                    ui.tab("info")
                    ui.tab("freq")
                    ui.tab("gnomad")
                with ui.tab_panels(tabs, value="info").classes("w-full"):
                    with ui.tab_panel("info"), ui.grid(columns=2):
                        for detail in self.details_label_column:
                            ui.label(detail)
                            ui.label().bind_text_from(
                                self.selected_variant_details,
                                self.details_label_column[detail],
                            )
                    with ui.tab_panel("freq"):
                        self.variant_frequencies = variant_frequencies(
                            variant_type
                        ).classes("w-full")
                        with ui.grid(columns=2):
                            for freq in complementary_freq_details(variant_type):
                                ui.label(freq)
                                if freq == "grpmax":
                                    with (
                                        ui.label().bind_text_from(
                                            self.selected_variant_details,
                                            freq,
                                        ),
                                        ui.tooltip(),
                                    ):
                                        ui.html("""ARA: Auverge-Rhône-Alpes<br>
                                                BFC: Bourgogne-Franche-Comté<br>
                                                BTG: Bretagne<br>
                                                CVL: Centre-Val de Loire<br>
                                                GEST: Grand Est<br>
                                                HDF: Hauts-de-France<br>
                                                IDF: Île-de-France<br>
                                                NAQ: Nouvelle-Aquitaine<br>
                                                NMD: Normandie<br>
                                                OCC: Occitanie<br>
                                                PACA: Provence-Alpes-Côte d'Azur""")
                                else:
                                    ui.label().bind_text_from(
                                        self.selected_variant_details,
                                        freq,
                                    )
                    with ui.tab_panel("gnomad"):
                        with ui.grid(columns=2):
                            for detail in self.gnomAD_label_column:
                                ui.label(detail)
                                ui.label().bind_text_from(
                                    self.selected_variant_details,
                                    self.gnomAD_label_column[detail],
                                    backward=lambda b: str(b),
                                )
                        self.gnomad_button = ui.button(text="Check on gnomAD")

        else:
            raise TypeError(
                f"{variant_type} not yet supported for variant details card"
            )

    def set_variant_details(self, selected_variant: dict) -> None:
        """
        Allow to update the card with the selected variant informations from the variant
        selector.
        """
        self.selected_variant_details.update(selected_variant)
        self.variant_frequencies.options["rowData"].clear()
        self.variant_frequencies.options["rowData"].extend(
            [
                {
                    "pop_name": pop,
                    "AC": selected_variant["AC"]
                    if pop == "All"
                    else selected_variant[f"AC_{pop}"],
                    "AN": selected_variant["AN"]
                    if pop == "All"
                    else selected_variant[f"AN_{pop}"],
                    "AF": selected_variant["AF"]
                    if pop == "All"
                    else selected_variant[f"AF_{pop}"],
                }
                for pop in variant_pop_group(self.variant_type)
            ]
        )
        self.variant_frequencies.run_grid_method("sizeColumnsToFit")
        self.gnomad_button.on_click(
            lambda: ui.navigate.to(
                f"https://gnomad.broadinstitute.org/variant/{selected_variant['chrom']}-{selected_variant['pos']}-{selected_variant['ref']}-{selected_variant['alt']}",
                new_tab=True,
            )
        )

    def clear(self) -> None:
        """
        Clear everything.
        """
        self.selected_variant_details.update(
            {
                col: ""
                for col in list(self.details_label_column.values())
                + list(self.frequencies_label_column.values())
                + list(self.gnomAD_label_column.values())
            }
        )
        self.variant_frequencies.options["rowData"].clear()
        self.gnomad_button.on_click(lambda: None)
