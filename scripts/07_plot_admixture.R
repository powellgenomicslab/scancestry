suppressWarnings(suppressPackageStartupMessages({
    library(tidyverse)
    library(argparse)
}))

# Create a parser object
parser <- ArgumentParser(description = "Script to generate admixture plot.")

# Add arguments
parser$add_argument(
    "--sample-admix-path",
    type = "character",
    required = TRUE
)
parser$add_argument(
    "--sample-name",
    type = "character",
    default = "Query sample",
    help = "Name of the sample (default: %(default)s)"
)
parser$add_argument(
    "--output",
    type = "character",
    help = "Path to the output plot file",
    required = TRUE
)

# Parse arguments
args <- parser$parse_args()

# Debugging ----
# args <- list()
# args$sample_admix_path <- "/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/admix/fastNGSadmix/continental_admixture_no_mideast.qopt"
# args$sample_name <- "Query sample"
# args$output <- "/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/admix/figures/admix_plot.png"

colour_pal <- c(
    "Oceanian" = "#9BD9E7",
    "European" = "#406792",
    "East Asian" = "#BD6D9F",
    "South Asian" = "#D35A60",
    "Indigenous American" = "#F4774A",
    "African" = "#FBA927"
)

# Explicit col_types silences readr's column-spec banner. The .qopt format has
# a trailing empty field after each space-separated row, so readr invents a
# blank column — `name_repair = "unique_quiet"` keeps that quiet. The empty
# column is dropped downstream by drop_na().
sample_admix <- read_delim(
    args$sample_admix_path,
    delim = " ",
    col_types = cols(.default = col_double()),
    name_repair = "unique_quiet"
) %>%
    mutate(Sample = args$sample_name) %>%
    pivot_longer(-Sample, names_to = "Ancestral group", values_to = "Admixture percentage") %>%
    drop_na() %>% # remove rows containing NA - reading in the qopt format makes an NA column
    mutate(
        `Ancestral group` = str_replace_all(`Ancestral group`, pattern = "_", replacement = " ")
    ) %>%
    mutate(`Ancestral group` = factor(`Ancestral group`, levels = names(colour_pal)))

admix_plot <- sample_admix %>%
    ggplot(aes(x = Sample, y = `Admixture percentage`, fill = `Ancestral group`)) +
    geom_bar(stat = "identity") +
    scale_y_continuous(labels = scales::label_percent()) + # Format y-axis as percentages
    theme_classic() +
    scale_fill_manual(values = colour_pal) +
    theme(
        axis.text.x = element_text(angle = 90, hjust = 1, vjust = 0.5)
    )

admix_plot %>%
    ggsave(filename = args$output, height = 5, width = 3, dpi = 400)
