##########
# IMPORT #
##########
import asyncio
import os
import re

import polars as pl
import requests
from nicegui import events, ui

from src.frontend.components.footer import Footer
from src.frontend.components.header import Header
from src.frontend.components.search_form import Search_form
from src.frontend.components.variant_results import Variant_results


#############
# FUNCTIONS #
#############
def reset_request(all_variants_type: list(str), chromosomes: list(str)) -> dict:
    """
    Return basic dict for default request.
    """
    return {
        "variant_type": [all_variants_type[0]],
        "id": "",
        "csq": [],
        "impact": [],
        "feature": [],
        "gene": None,
        "chr": None,
        "start": None,
        "stop": None,
        "only_pass": False,
        "gnomad_regions": False,
        "in_gnomad": False,
        "pass_gnomad": False,
    }


def launch_variants_search(
    request: dict, variant_type_results: dict(Variant_results)
) -> None:
    """
    Send an interogation to the API using the request dict completed by search_form
    widgets and distribute results to the correct variant_results display.
    """
    answer = requests.get("http://localhost:8000/query/v1/variants/", params=request)
    if answer.ok:
        answer = answer.json()
        for variant_type in answer:
            variant_type_results[variant_type].set_request_results(
                answer[variant_type]["results"]
            )
        # A partial answer can be provided by the API, so in this case the warning must
        # be displayed.
        if answer[variant_type]["warning"]:
            ui.notify(
                answer[variant_type]["message"],
                type="warning",
                position="center",
                multi_line=True,
                close_button=True,
            )
        ui.notify("Results received!", close_button=True)
    else:
        ui.notify(
            answer["detail"],
            type="negative",
            position="center",
            multi_line=True,
            close_button=True,
        )


def launch_quick_search(
    variants_type: list,
    input: str,
    lf_feature_chrom_symbol: pl.LazyFrame,
    variant_type_results: dict(Variant_results),
) -> None:
    """
    Parse quick search input and lauch variant search using usefull informations.
    """
    # In case of requested position
    if bool(re.match("^(chr)?[0-9XY]{1,2}:[0-9]+$", input)):
        chr, pos = input.split(":")
        if chr.isnumeric():
            chr = f"chr{chr}"
        launch_variants_search(
            {
                "variant_type": variants_type,
                "chr": chr,
                "start": int(pos),
                "stop": int(pos),
            },
            variant_type_results,
        )
    # In case of requested interval
    elif bool(re.match("^(chr)?[0-9XY]{1,2}:[0-9]+-[0-9]+$", input)):
        chr, start, stop = re.split("[:-]", input)
        if chr.isnumeric():
            chr = f"chr{chr}"
        launch_variants_search(
            {
                "variant_type": variants_type,
                "chr": chr,
                "start": int(start),
                "stop": int(stop),
            },
            variant_type_results,
        )
    # In case of requested gene
    elif bool(re.match("^[0-9a-zA-Z_-]+$", input)):
        list_chrom_input = (
            lf_feature_chrom_symbol.filter(pl.col("csq_SYMBOL") == input)
            .select("chrom")
            .unique()
            .collect()
            .to_series()
            .to_list()
        )
        if len(list_chrom_input) == 1:
            launch_variants_search(
                {
                    "variant_type": variants_type,
                    "chr": list_chrom_input[0],
                    "gene": input,
                },
                variant_type_results,
            )
        elif len(list_chrom_input) > 1:
            ui.notify(
                f"""The requested gene: {input}, is localised on multiple
                chromosomes.\n You should use the request formulary to choose the
                chromosome on which to perform the search.""",
                type="negative",
                multi_line=True,
                close_button=True,
                position="center",
            )
        else:
            ui.notify(
                f"The requested gene is not in the database: {input}",
                type="negative",
                multi_line=True,
                close_button=True,
                position="center",
            )
    else:
        ui.notify(
            f"Request not parsable: {input}",
            type="negative",
            close_button=True,
            position="center",
        )


async def toggle_search_form(
    search_form: Search_form, variant_type_results: dict(str, Variant_results)
) -> None:
    """
    Toggle search form and adapt aggrid size to new space.
    """
    search_form.toggle()
    # Need to await end of animation, or otherwise does not work properly.
    await asyncio.sleep(0.15)
    for variant_result in variant_type_results.values():
        variant_result.size_aggrid_columns()


def handle_key(
    event: events.KeyEventArguments,
    search_button: ui.button,
    request: dict,
    variant_type_results: dict(Variant_results),
) -> None:
    """
    Allow to link some behaviour to key press on this page.
    """
    if event.action.keydown and event.key.enter and search_button.enabled:
        ([result.clear_display() for result in list(variant_type_results.values())],)
        (ui.notify("Request sent to the API", close_button=True),)
        (launch_variants_search(request, variant_type_results),)


###############
# SEARCH PAGE #
###############
@ui.page("/search")
def search_page():
    """
    Main research page.
    """
    # Finding options from data structure, which lead to automatic update of the front
    # with data upload
    all_variants_type = sorted(
        [
            dir.name
            for dir in os.scandir("../Mneme/")
            if dir.is_dir() and "_index.parquet" not in dir.name
        ]
    )
    # Link between feature, id and gene on chromosomes
    link_feature_chrom = pl.scan_parquet("../Mneme/feature_index.parquet")
    link_id_chrom = pl.scan_parquet("../Mneme/id_index.parquet")
    # Find other options from auxiliary files
    with open("../Mneme/chromosomes.txt") as file:
        chromosomes = [chr.strip() for chr in file]
        file.close()
    with open("../Mneme/Impact.txt", "r") as file:
        impact_list = [impact.strip() for impact in file]
    with open("../Mneme/consequences.txt", "r") as file:
        csq_list = [csq.strip() for csq in file]
    # Base request
    request = reset_request(all_variants_type, chromosomes)
    # Dict to track variant_results visibility
    variant_type_visibility = {
        variant_type: variant_type in request["variant_type"]
        for variant_type in all_variants_type
    }
    # Initialize header and search form
    header = Header(variants_type=all_variants_type, elevated=True)
    header.quick_variant_type.bind_value(request, "variant_type")
    header.quick_input.set_autocomplete(
        link_feature_chrom.select("csq_SYMBOL").unique().collect().to_series().to_list()
    )
    search_form = Search_form(
        variants_type=all_variants_type,
        chromosomes_list=chromosomes,
        impact_list=impact_list,
        consequence_list=csq_list,
        lf_feature_chrom_symbol=link_feature_chrom,
        lf_id_chrom=link_id_chrom,
        bordered=True,
        elevated=True,
    )
    # Link value from widgets to the request formulary
    # Link variant type selection to general state value for results visibility
    search_form.variant_type.bind_value(request, "variant_type").on_value_change(
        lambda: variant_type_visibility.update(
            {var: var in search_form.variant_type.value for var in all_variants_type}
        ),
    )
    search_form.gene.bind_value(request, "gene")
    search_form.variant_id.bind_value(request, "id")
    search_form.features.bind_value(request, "feature")
    search_form.impact.bind_value(request, "impact")
    search_form.consequences.bind_value(request, "csq")
    search_form.chrom.bind_value(request, "chr")
    search_form.start.bind_value(request, "start")
    search_form.stop.bind_value(request, "stop")
    search_form.only_pass.bind_value(request, "only_pass")
    search_form.gnomad_regions.bind_value(request, "gnomad_regions")
    search_form.in_gnomad.bind_value(request, "in_gnomad")
    search_form.pass_gnomad.bind_value(request, "pass_gnomad")
    # Create a variant_result component for each variant type
    variant_type_results = {
        variant_type: Variant_results(variant_type).bind_visibility(
            variant_type_visibility, variant_type
        )
        for variant_type in all_variants_type
    }
    # Link an effect to clear page buttons
    search_form.clear.on_click(
        lambda: (
            search_form.reset_options(),
            request.update(reset_request(all_variants_type, chromosomes)),
            [result.clear_display() for result in list(variant_type_results.values())],
        )
    )
    # Link an effect to search form buttons
    search_form.search.on_click(
        lambda: (
            [result.clear_display() for result in list(variant_type_results.values())],
            ui.notify("Request sent to the API", close_button=True),
            launch_variants_search(request, variant_type_results),
        )
    )
    # Link quick search button to an effect
    header.quick_search_button.on_click(
        lambda: (
            [result.clear_display() for result in list(variant_type_results.values())],
            launch_quick_search(
                header.quick_variant_type.value,
                header.quick_input.value,
                link_feature_chrom,
                variant_type_results,
            ),
        )
    )

    # Link keyboard to effect on page
    ui.keyboard(
        on_key=lambda e: handle_key(
            e,
            search_button=search_form.search,
            request=request,
            variant_type_results=variant_type_results,
        )
    )

    # Link search form toggle to the button in the header
    header.search_form_button.on_click(
        lambda: toggle_search_form(search_form, variant_type_results)
    )
    Footer(elevated=True)
