##########
# IMPORT #
##########
import asyncio
import os
import re

import polars as pl
import requests
from nicegui import ui
from pycirclize import Circos

from src.frontend.components.footer import Footer
from src.frontend.components.header import Header
from src.frontend.components.search_form import Search_form
from src.frontend.components.variant_results import Variant_results


###############
# SEARCH PAGE #
###############
@ui.page("/search")
def search_page():
    """
    Main research page.
    """
    # Chromosomes maximal length, will be useful for end search limitation, and circplot
    # creation
    chrom_size = {
        "chr1": 248956422,
        "chr2": 242193529,
        "chr3": 198295559,
        "chr4": 190214555,
        "chr5": 181538259,
        "chr6": 170805979,
        "chr7": 159345973,
        "chr8": 145138636,
        "chr9": 138394717,
        "chr10": 133797422,
        "chr11": 135086622,
        "chr12": 133275309,
        "chr13": 114364328,
        "chr14": 107043718,
        "chr15": 101991189,
        "chr16": 90338345,
        "chr17": 83257441,
        "chr18": 80373285,
        "chr19": 58617616,
        "chr20": 64444167,
        "chr21": 46709983,
        "chr22": 50818468,
        "chrX": 156040895,
        "chrY": 57227415,
    }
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
        chrom_size=chrom_size,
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
            header.quick_input.set_value(None),
            search_form.reset_options(),
            request.update(reset_request(all_variants_type, chromosomes)),
            [result.clear_display() for result in list(variant_type_results.values())],
        )
    )
    # Link an effect to search form buttons
    search_form.search.on(
        "click",
        lambda: (
            [result.clear_display() for result in list(variant_type_results.values())],
            ui.notify("Request sent to the API", close_button=True),
            launch_variants_search(request, variant_type_results, search_form.graph),
        ),
    )
    # Launch quick search on enter key when in focus
    header.quick_input.on(
        "keydown.enter",
        lambda: (
            parse_quick_search(header.quick_input.value, search_form),
            search_form.search.run_method("click")
            if search_form.search.enabled
            else None,
        ),
    )
    # Link an effect to circplot button
    search_form.graph.on(
        "click",
        lambda: generate_circplot(
            variant_type_results=variant_type_results, chrom_size=chrom_size
        ),
    )
    # Link search form toggle to the button in the header
    header.search_form_button.on_click(
        lambda: toggle_search_form(search_form, variant_type_results)
    )
    Footer(elevated=True)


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


def generate_circplot(variant_type_results: dict, chrom_size: dict) -> None:
    """
    Generate a circplot of the request results
    """
    chr = set()
    variant_type_coordinates = {}
    for variant_type, result in variant_type_results.items():
        coordinates = result.get_variants_coordinates()
        chr.add(coordinates.get_column("chrom").unique().to_list()[0])
        if len(coordinates) > 0:
            variant_type_coordinates[variant_type] = coordinates
    # print(variant_type_coordinates)
    if len(chr) == 1:
        chr = chr.pop()
        print(chr)
        circos = Circos({chr: chrom_size[chr]}, start=-85, end=265)

    # chr = {chr for chr in variant_type_coordinates.values()}
    # print(chr)


def launch_variants_search(
    request: dict, variant_type_results: dict(Variant_results), graph_button: ui.button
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
        graph_button.set_enabled(True)
        ui.notify("Results received!", close_button=True)
    else:
        ui.notify(
            answer["detail"],
            type="negative",
            position="center",
            multi_line=True,
            close_button=True,
        )


def parse_quick_search(input: str, search_form: Search_form) -> None:
    """
    Parse quick search and set values of the search form on the result.
    """
    # In case of requested position
    if bool(re.match("^(chr)?[0-9XY]{1,2}:[0-9]+$", input)):
        chr, pos = input.split(":")
        if chr.isnumeric():
            chr = f"chr{chr}"
        if chr not in search_form.chrom.options:
            ui.notify(
                f"Chromosome {chr} not present in the database",
                type="negative",
                multi_line=True,
                close_button=True,
                position="center",
            )
        else:
            search_form.chrom.set_value(chr)
            search_form.start.set_value(int(pos))
            search_form.stop.set_value(int(pos))
    # In case of requested interval
    elif bool(re.match("^(chr)?[0-9XY]{1,2}:[0-9]+-[0-9]+$", input)):
        chr, start, stop = re.split("[:-]", input)
        if chr.isnumeric():
            chr = f"chr{chr}"
        if start > stop:
            ui.notify(
                f"Start bigger than End: {start} > {stop}",
                type="negative",
                multi_line=True,
                close_button=True,
                position="center",
            )
        elif chr not in search_form.chrom.options:
            ui.notify(
                f"Chromosome {chr} not present in the database",
                type="negative",
                multi_line=True,
                close_button=True,
                position="center",
            )
        else:
            search_form.chrom.set_value(chr)
            search_form.start.set_value(int(start))
            search_form.stop.set_value(int(stop))
    # In case of requested gene
    elif bool(re.match("^[0-9a-zA-Z_-]+$", input)):
        search_form.gene.set_value(input)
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
