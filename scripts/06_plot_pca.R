suppressWarnings(suppressPackageStartupMessages({
    library(tidyverse)
    library(argparse)
}))

# Create a parser
parser <- ArgumentParser(description = "Script for PCA analysis with sample and reference data.")

# Add arguments
parser$add_argument(
    "--sample-coord",
    type = "character",
    required = TRUE,
    help = "Path to the sample PCA coord file."
)
parser$add_argument(
    "--ref-coord",
    type = "character",
    required = TRUE,
    help = "Path to the reference PCA coord file."
)
parser$add_argument(
    "--ref-metadata-path",
    type = "character",
    required = TRUE,
    help = "Path to the reference metadata file."
)
# Uncomment and modify if sample_name is needed
parser$add_argument(
    "--sample-name",
    type = "character",
    default = "Query sample",
    required = FALSE,
    help = "Name of the sample (default: %(default)s)"
)
parser$add_argument(
    "--ref-metadata-population-column",
    type = "character",
    required = FALSE,
    default = "SuperPopID",
    help = "Column name in the reference metadata for population labels. (default: %(default)s)."
)
parser$add_argument(
    "--ref-metadata-sample-id-column",
    type = "character",
    required = FALSE,
    default = "Sample_name",
    help = "Column name in the reference metadata for sample IDs (default: %(default)s)."
)
parser$add_argument(
    "--output",
    type = "character",
    required = FALSE,
    default = ".",
    help = "Path to save the output plot (default: current working directory)."
)

# Parse the arguments
args <- parser$parse_args()

# Temporary hardcoded paths (Comment out after adding arguments)
## TODO: Remove these hardcoded paths

# args <- list()
# args$sample_coord <- "/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pca/trace/superpop_pc10.ProPC.coord"
# args$ref_coord <- "/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/single_cell_ancestry_annotations/data/1000G_HGDP/trace/gnomad.genomes.v3.1.2.hgdp_tgp.miss0.01.maf0.01.pruned.RefPC.coord"
# args$ref_metadata_path <- "/directflow/SCCGGroupShare/projects/DrewNeavin/ancestry_prediction_from_scRNA-seq/output/HGDP_1000G/gnomad_phasing/ref_ancestries_dt.csv"
# args$ref_metadata_population_column <- "SuperPopID"
# args$ref_metadata_sample_id_column <- "Sample_name"
# args$sample_name  <- "Query sample"
# args$output <- "/directflow/SCCGGroupShare/projects/blabow/scancestry/test_outdir/pca/trace/pca_plot.png"

# TODO: refactor it so that multiple query samples can be plot

# set mappings for the colours, shapes, and alphas
ancestry_aes_mappings <- tribble(
    ~ancestries, ~colours, ~alphas, ~shapes, ~sizes,
    args$sample_name, "black", 1, 4, 1.2,
    "Oceanian", "#9BD9E7", 0.4, 16, 0.8,
    "European", "#406792", 0.4, 16, 0.8,
    "East Asian", "#BD6D9F", 0.4, 16, 0.8,
    "South Asian", "#D35A60", 0.4, 16, 0.8,
    "Central South Asian", "#AA4870", 0.4, 16, 0.8,
    "Indigenous American", "#F4774A", 0.4, 16, 0.8,
    "African", "#FBA927", 0.4, 16, 0.8,
    "Middle Eastern", "#329DBE", 0.4, 16, 0.8,
)

color_pal <- setNames(ancestry_aes_mappings$colours, ancestry_aes_mappings$ancestries)
alpha_pal <- setNames(ancestry_aes_mappings$alphas, ancestry_aes_mappings$ancestries)
shape_pal <- setNames(ancestry_aes_mappings$shapes, ancestry_aes_mappings$ancestries)
size_pal <- setNames(ancestry_aes_mappings$sizes, ancestry_aes_mappings$ancestries)

## read in the data

# Explicit col_types on every read_*() avoids readr's column-spec messages
# and locks in the schema (popID/indivID as chr, all PC/L/K/t/Z columns as dbl).
pca_coord_cols <- cols(popID = "c", indivID = "c", .default = "d")

sample_pca <- read_tsv(args$sample_coord, col_types = pca_coord_cols) %>%
    mutate(dataset = "query")

ref_pca <- read_tsv(args$ref_coord, col_types = pca_coord_cols) %>%
    mutate(dataset = "reference") %>%
    mutate(indivID = str_remove(indivID, pattern = "^0_"))

# NOTE: We can remove this step if we modify the provided reference metadata to have these nicely formatted labels instead??
ref_metadata <- read_csv(args$ref_metadata_path, col_types = cols(.default = "c")) %>%
    mutate(SuperPopID = case_match(
        SuperPopID,
        "Oceania" ~ "Oceanian",
        "Europe" ~ "European",
        "East Asia" ~ "East Asian",
        "South Asia" ~ "South Asian",
        "Central South Asia" ~ "Central South Asian",
        "Middle East" ~ "Middle Eastern",
        "America" ~ "Indigenous American",
        "Africa" ~ "African",
    ))

combined_pca <- ref_pca %>%
    bind_rows(sample_pca) %>%
    left_join(ref_metadata, by = c("indivID" = args$ref_metadata_sample_id_column)) %>%
    mutate(SuperPopID = if_else(
        dataset == "query", args$sample_name,
        SuperPopID
    )) %>%
    mutate(SuperPopID = factor(SuperPopID, levels = names(color_pal)))

scatterplot <- combined_pca %>%
    ggplot() +
    geom_point(
        # data = combined_pca %>%
        #     filter(dataset != "query"),
        aes(
            x = PC1, y = PC2,
            colour = !!sym(args$ref_metadata_population_column),
            alpha = !!sym(args$ref_metadata_population_column),
            fill = !!sym(args$ref_metadata_population_column),
            shape = !!sym(args$ref_metadata_population_column),
            size = !!sym(args$ref_metadata_population_column)
        ),
        stroke = 3,
    ) +
    # geom_point(
    #     data = combined_pca %>%
    #         filter(dataset == "query"),
    #     aes(x = PC1, y = PC2, colour = !!sym(args$ref_metadata_population_column), fill = !!sym(args$ref_metadata_population_column))
    # ) +
    scale_colour_manual(values = color_pal) +
    scale_fill_manual(values = color_pal) +
    scale_alpha_manual(values = alpha_pal) +
    scale_shape_manual(values = shape_pal) +
    scale_size_manual(values = size_pal) +
    theme_classic() +
    theme(aspect.ratio = 1)

ggsave(scatterplot, filename = args$output, height = 5, width = 7.5, dpi = 400)

## !!! TODO: figure out why some NA superpopID's???
