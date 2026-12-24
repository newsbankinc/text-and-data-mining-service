# Connection and query helpers for the NewsBank TDM service.
#
# Public API (kept identical to the Python package; see docs/api.md):
#   connect(token = Sys.getenv("TDM_TOKEN"), table_url = TABLE_URL,
#           demo = FALSE, locations_url = LOCATIONS_URL, ...)              -> TdmSession
#   scope(start, end)                                                      -> invisible(n files)
#   q(sql, label = "query")                                                -> data.frame

#' @export
TABLE_URL <- "https://tdm.newsbank.io/gold/tdm_gold_external/"
#' @export
LOCATIONS_URL <- "https://tdm.newsbank.io/gold2/tdm_gold_publication_locations/"
#' @export
TERMS_URL <- "https://www.newsbank.com/terms-use-electronic-products"
TERMS_NOTICE <- paste0("By connecting you accept and acknowledge the NewsBank Terms of Use: ", TERMS_URL)

DEMO_NOTICE <- "DEMO MODE: every article and publication here is invented. No token needed."

.state <- new.env(parent = emptyenv())

timed <- function(label, expr) {
  t0 <- Sys.time()
  res <- force(expr)
  cat(sprintf("  [%s] %.1fs\n", label, as.numeric(difftime(Sys.time(), t0, units = "secs"))))
  res
}
sql_str <- function(x) paste0("'", gsub("'", "''", x, fixed = TRUE), "'")
url_origin <- function(u) regmatches(u, regexpr("^https?://[^/]+", u))

#' Return the files whose article_date=YYYY-MM-DD partition is within [start, end].
#' @export
select_files <- function(files, start, end) {
  for (nm in c("start", "end")) {
    v <- get(nm)
    if (!is.character(v) || length(v) != 1 || !grepl("^[0-9]{4}-[0-9]{2}-[0-9]{2}$", v))
      stop(sprintf("%s must be a 'YYYY-MM-DD' date string, got %s", nm, format(v)))
  }
  if (start > end) stop(sprintf("start (%s) is after end (%s)", start, end))
  m <- regmatches(files, regexpr("article_date=[0-9]{4}-[0-9]{2}-[0-9]{2}", files))
  has <- grepl("article_date=[0-9]{4}-[0-9]{2}-[0-9]{2}", files)
  d <- rep(NA_character_, length(files))
  d[has] <- sub("article_date=", "", m)
  files[has & d >= start & d <= end]
}

# Article and location files for the invented data shipped in this package.
demo_files <- function() {
  dir <- system.file("demo_data", package = "newsbanktdm")
  articles <- sort(Sys.glob(file.path(dir, "articles", "article_date=*", "*.parquet")))
  if (!nzchar(dir) || !length(articles)) stop("Demo data not found. Reinstall newsbanktdm.")
  list(articles = articles, locations = file.path(dir, "locations.parquet"))
}

#' One authenticated DuckDB connection.
#'
#' Articles are the view `tdm_data`. If the token also covers the publication locations table,
#' it is loaded as the local table `tdm_locations` and `has_locations` is TRUE.
#'
#' With `demo = TRUE` both come from invented data shipped in the package: no token, no network.
#' @export
TdmSession <- R6::R6Class("TdmSession",
  public = list(
    con = NULL,
    files = NULL,
    has_locations = FALSE,
    demo = FALSE,
    initialize = function(token = NULL, table_url = TABLE_URL, threads = NULL, memory_limit = NULL,
                          locations_url = LOCATIONS_URL, demo = FALSE) {
      self$demo <- isTRUE(demo)
      if (!self$demo && (is.null(token) || !nzchar(token))) stop("A token is required.")
      private$token <- token
      private$table_url <- table_url
      private$locations_url <- locations_url
      self$con <- DBI::dbConnect(duckdb::duckdb())
      private$configure(threads, memory_limit)
      self$files <- if (self$demo) demo_files()$articles else private$manifest(private$table_url)
      cat(sprintf("  %s parquet files in the table\n", format(length(self$files), big.mark = ",")))
      private$create_view(self$files)
      if (!is.null(locations_url)) private$load_locations()
    },
    # Limit tdm_data to articles with article_date between start and end (inclusive).
    # Do this before heavy queries: the full table is very large.
    scope = function(start, end) {
      pick <- select_files(self$files, start, end)
      if (!length(pick)) {
        days <- sort(sub(".*article_date=([0-9-]{10}).*", "\\1", self$files))
        stop(sprintf("No files between %s and %s", start, end),
             if (self$demo) sprintf(". The demo data covers %s to %s", days[1], days[length(days)]))
      }
      private$create_view(pick)
      cat(sprintf("  tdm_data now covers %s to %s (%s files)\n", start, end,
                  format(length(pick), big.mark = ",")))
      invisible(length(pick))
    },
    # Run SQL and return a data.frame.
    q = function(sql, label = "query") timed(label, DBI::dbGetQuery(self$con, sql)),
    close = function() DBI::dbDisconnect(self$con, shutdown = TRUE)
  ),
  private = list(
    token = NULL,
    table_url = NULL,
    locations_url = NULL,
    create_view = function(files) {
      DBI::dbExecute(self$con, sprintf(
        "CREATE OR REPLACE VIEW tdm_data AS SELECT * FROM read_parquet([%s])",
        paste(sql_str(files), collapse = ", ")))
    },
    configure = function(threads, memory_limit) {
      con <- self$con
      if (!self$demo) {
        DBI::dbExecute(con, "INSTALL httpfs")
        DBI::dbExecute(con, "LOAD httpfs")
      }
      tmp <- if (dir.exists("/content")) "/content/duckdb_tmp" else "./duckdb_tmp"
      dir.create(tmp, recursive = TRUE, showWarnings = FALSE)
      DBI::dbExecute(con, sprintf("SET temp_directory = %s", sql_str(tmp)))
      # Tuning options; skipped quietly if this DuckDB version doesn't know one.
      for (s in c("SET enable_http_metadata_cache = true", "SET http_retries = 3",
                  "SET http_keep_alive = true", "SET preserve_insertion_order = false")) {
        # Setting the http options makes DuckDB download httpfs, which demo mode doesn't need.
        if (self$demo && grepl("http", s)) next
        tryCatch(DBI::dbExecute(con, s), error = function(e) message("skipped: ", s))
      }
      if (!is.null(threads)) DBI::dbExecute(con, sprintf("SET threads TO %d", as.integer(threads)))
      if (!is.null(memory_limit))
        DBI::dbExecute(con, sprintf("SET memory_limit = %s", sql_str(memory_limit)))
      # Bearer header for requests to the TDM service host only. DuckDB can't bind ? params in
      # CREATE SECRET, so the value is inlined (quote-escaped).
      if (!self$demo) DBI::dbExecute(con, sprintf(
        "CREATE OR REPLACE SECRET tdm_http (TYPE HTTP, EXTRA_HTTP_HEADERS MAP {'Authorization': %s}, SCOPE %s)",
        sql_str(paste("Bearer", private$token)), sql_str(url_origin(private$table_url))))
    },
    # Copy the (small) publication locations table into this session as tdm_locations.
    # Articles stay usable if this fails, so problems are reported rather than raised.
    load_locations = function() {
      tryCatch({
        files <- if (self$demo) demo_files()$locations else
          private$manifest(private$locations_url, "locations manifest")
        DBI::dbExecute(self$con, sprintf(
          "CREATE OR REPLACE TABLE tdm_locations AS SELECT * FROM read_parquet([%s])",
          paste(sql_str(files), collapse = ", ")))
        n <- DBI::dbGetQuery(self$con, "SELECT count(*) AS n FROM tdm_locations")$n
        self$has_locations <- TRUE
        cat(sprintf("  %s publication locations in tdm_locations\n", format(n, big.mark = ",")))
      }, error = function(e) {
        why <- if (grepl("HTTP 40[13]", conditionMessage(e)))
          "this token does not cover the publication locations table" else conditionMessage(e)
        cat("  tdm_locations not available: ", why, "\n", sep = "")
      })
    },
    manifest = function(table_url, label = "manifest") {
      sep <- if (grepl("?", table_url, fixed = TRUE)) "&" else "?"
      url <- paste0(table_url, sep, "manifest=1")
      files <- timed(label, {
        r <- httr::GET(url, httr::add_headers(Authorization = paste("Bearer", private$token)),
                       httr::timeout(60))
        body <- httr::content(r, "text", encoding = "UTF-8")
        if (httr::http_error(r))
          stop(sprintf("Manifest request failed: HTTP %s - %s", httr::status_code(r), substr(body, 1, 300)))
        jsonlite::fromJSON(body)$files
      })
      if (is.data.frame(files)) files <- files[[if ("url" %in% names(files)) "url" else 1]]
      files <- as.character(unlist(files))
      if (!length(files)) stop("Manifest returned no files")
      # Resolve any relative paths against the table URL's host.
      rel <- !grepl("^https?://", files)
      files[rel] <- paste0(url_origin(table_url), "/", sub("^/", "", files[rel]))
      files
    }
  )
)

#' Connect to the corpus and make the session current for `scope()` and `q()`.
#'
#' Creates `tdm_data` (articles) and, if the token covers it, `tdm_locations` (where each
#' publication is based). Pass `locations_url = NULL` to skip the locations table.
#'
#' `demo = TRUE` connects to a small set of invented data shipped with the package instead of the
#' service. The tables and columns are the same, so the same queries run on both. Any token is
#' ignored. The default is `demo = FALSE`, the real corpus.
#'
#' Token lookup order: the `token` argument, then the `TDM_TOKEN` environment variable.
#' Unlike the Python package there is no token box; R has no portable notebook widget.
#' @export
connect <- function(token = Sys.getenv("TDM_TOKEN"), table_url = TABLE_URL, demo = FALSE, ...) {
  demo <- isTRUE(demo)
  if (demo) token <- NULL
  else if (is.null(token) || !nzchar(token) || token == "PASTE_NEW_TOKEN_HERE")
    stop("No token found. Set the TDM_TOKEN environment variable or call connect(token = ...).")
  cat(if (demo) DEMO_NOTICE else TERMS_NOTICE, "\n", sep = "")
  if (!is.null(.state$session)) try(.state$session$close(), silent = TRUE)
  .state$session <- TdmSession$new(token, table_url, demo = demo, ...)
  cat("Connected.\n")
  invisible(.state$session)
}

#' Return the current session, or stop if `connect()` hasn't succeeded yet.
#' @export
current_session <- function() {
  if (is.null(.state$session)) stop("Not connected. Call connect() first.")
  .state$session
}

#' Limit `tdm_data` to a date window on the current session.
#' @export
scope <- function(start, end) current_session()$scope(start, end)

#' Run SQL on the current session and return a data.frame. Note: this masks `base::q()`
#' (quit) once the package is attached; use `base::q()` to quit R.
#' @export
q <- function(sql, label = "query") current_session()$q(sql, label)
