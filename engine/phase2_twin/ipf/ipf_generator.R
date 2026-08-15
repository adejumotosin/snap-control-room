#!/usr/bin/env Rscript

# Base-R reference implementation of iterative proportional fitting (raking).
# Usage:
# Rscript ipf_generator.R seed.csv marginals.csv output.csv [population_size]
# marginals.csv columns: variable, category, target_share

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 3) {
  stop("Usage: Rscript ipf_generator.R seed.csv marginals.csv output.csv [population_size]")
}

seed_path <- args[[1]]
marginal_path <- args[[2]]
output_path <- args[[3]]
population_size <- ifelse(length(args) >= 4, as.integer(args[[4]]), 1000L)

cells <- read.csv(seed_path, stringsAsFactors = FALSE, check.names = FALSE)
targets <- read.csv(marginal_path, stringsAsFactors = FALSE, check.names = FALSE)
if (!("weight" %in% names(cells))) cells$weight <- 1
if (!all(c("variable", "category", "target_share") %in% names(targets))) {
  stop("marginals.csv requires variable, category, and target_share columns")
}

weights <- as.numeric(cells$weight)
tolerance <- 1e-8
max_iterations <- 500L

for (iteration in seq_len(max_iterations)) {
  for (variable in unique(targets$variable)) {
    variable_targets <- targets[targets$variable == variable, ]
    target_total <- sum(variable_targets$target_share)
    for (row_index in seq_len(nrow(variable_targets))) {
      category <- as.character(variable_targets$category[[row_index]])
      target <- variable_targets$target_share[[row_index]] / target_total
      mask <- as.character(cells[[variable]]) == category
      current <- sum(weights[mask]) / sum(weights)
      if (current <= 0) stop(paste("Zero-support category:", variable, category))
      weights[mask] <- weights[mask] * (target / current)
    }
  }

  maximum_error <- 0
  for (variable in unique(targets$variable)) {
    variable_targets <- targets[targets$variable == variable, ]
    target_total <- sum(variable_targets$target_share)
    for (row_index in seq_len(nrow(variable_targets))) {
      category <- as.character(variable_targets$category[[row_index]])
      target <- variable_targets$target_share[[row_index]] / target_total
      current <- sum(weights[as.character(cells[[variable]]) == category]) / sum(weights)
      maximum_error <- max(maximum_error, abs(current - target))
    }
  }
  if (maximum_error <= tolerance) break
}

set.seed(42)
probabilities <- weights / sum(weights)
indices <- sample(seq_len(nrow(cells)), population_size, replace = TRUE, prob = probabilities)
population <- cells[indices, setdiff(names(cells), "weight"), drop = FALSE]
population$agent_id <- sprintf("agent_%06d", seq_len(nrow(population)))
population$synthetic <- TRUE
write.csv(population, output_path, row.names = FALSE)
cat(sprintf("Generated %d agents after %d iterations; max error %.10f\n", population_size, iteration, maximum_error))

