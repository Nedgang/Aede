##########
# IMPORT #
##########
from nicegui import ui


####################
# VARIANT SELECTOR #
####################
def variant_frequencies(variant_type: str) -> ui.aggrid:
    """
    Depending on the variant type, return an aggrid adapted to display variant frequencies
    """
    if variant_type == "SNV-Indel":
        return ui.aggrid(
            {
                "columnDefs": [
                    {"headerName": "", "field": "pop_name"},
                    {"headerName": "AC", "field": "AC"},
                    {"headerName": "AN", "field": "AN"},
                    {"headerName": "AF", "field": "AF"},
                ],
                "rowData": [],
            },
            theme="balham",
        )
    else:
        raise ValueError(f"{variant_type} not supported yet.")
