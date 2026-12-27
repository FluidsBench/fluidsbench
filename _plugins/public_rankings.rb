require "csv"
require "digest"
require "json"

module FluidsBench
  # Read the same compact, checked release as /data/. Never use intake results or
  # a visitor's filters to decide rank, and never run on archived release pages.
  class PublicRankings < Jekyll::Generator
    safe true
    priority :lowest

    COLUMNS = %w[dataset_id split_id submission_id model institution parameter_count_millions
                 ranking_metric value display_value rank result_url claim_record_url].freeze
    SLUG = /\A[a-z0-9][a-z0-9_-]*\z/

    def generate(site)
      return if site.config["release_snapshot"] || site.config["preview_mode"]
      return unless site.config.dig("launch", "leaderboard_visible")

      @site = site
      @origin = site.config.fetch("url").delete_suffix("/") + site.config["baseurl"].to_s.delete_suffix("/")
      release = site.data.fetch("submission_status").fetch("release")
      index = site.data.fetch("ranking_index")
      file = "assets/data/leaderboard/#{release.fetch('id')}/rankings.json"
      path = site.in_source_dir(file)
      unless index["manifest_sha256"] == site.config["leaderboard_manifest_sha256"] &&
             index["rankings_sha256"] == Digest::SHA256.file(path).hexdigest
        raise "Stale ranking index. Run bin/prepare_rankings.py against the pinned release."
      end
      compact = JSON.parse(File.read(path))
      rows = compact.delete("results")
      base = release.fetch("asset_base_url") + "leaderboard/"
      unless compact.fetch("release_status") == "official" && compact.fetch("release_id") == release["id"] &&
             compact.fetch("source_manifest_url") == base + "manifest.json"
        raise "Rankings must belong to the active official release"
      end

      raise "Update the score headings for this release" unless rows.all? { |r| r["ranking_metric"] == "overall_score" }

      @metadata = compact.merge("published_at" => index.fetch("published_at"),
                                "source_manifest_sha256" => index.fetch("manifest_sha256"))
      grouped = rows.group_by { |row| row.fetch("dataset_id") }
      datasets = index.fetch("datasets").filter_map do |slug, dataset|
        display = site.data.fetch("leaderboard_display").fetch(slug, {})
        next if display["hidden"] || display["coming_soon"]
        raise "Invalid dataset ID" unless SLUG.match?(slug)

        entries = grouped.delete(slug) || []
        item = feeds(slug, entries, "dataset_id" => slug)
        item["name"] = dataset.fetch("name")
        item["full_results_url"] = base + "datasets/#{slug}.json"
        splits = entries.group_by { |row| row.fetch("split_id") }
        item["splits"] = dataset.fetch("splits").map do |id, name|
          raise "Invalid split ID" unless SLUG.match?(id)
          split_rows = splits.delete(id) || []
          split = feeds("#{slug}/#{id}", split_rows, "dataset_id" => slug, "split_id" => id)
          split["name"] = name
          unless split_rows.empty?
            split["html_url"] = "#{@origin}/data/#{slug}/#{id}/"
            table(item, split, split_rows)
          end
          split
        end
        raise "Unknown published splits for #{slug}: #{splits.keys}" unless splits.empty?
        item
      end
      raise "Unexpected public results: #{grouped.keys}" unless grouped.empty?

      api = @metadata.merge(
        "rankings_url" => "#{@origin}/#{file}", "result_count" => rows.length,
        "full_results_url" => base + "all.json", "claims_url" => base + "claims/index.json",
        "archive_url" => release.fetch("archive_url"), "datasets" => datasets
      )
      site.data["public_rankings"] = api
      machine_file("api/v1/latest.json", JSON.pretty_generate(api) + "\n")
      machine_file("llms.txt", File.read(site.in_source_dir("_includes/llms.txt")), true)
    end

    private

    def machine_file(path, content, liquid = false)
      page = Jekyll::PageWithoutAFile.new(@site, @site.source, File.dirname(path), File.basename(path))
      page.data = { "permalink" => "/#{path}", "layout" => nil, "sitemap" => false, "render_with_liquid" => liquid }
      page.content = content
      @site.pages << page
    end

    def feeds(path, rows, scope)
      prefix = "api/v1/#{path}"
      doc = @metadata.merge(scope).merge("result_count" => rows.length, "results" => rows)
      machine_file("#{prefix}.json", JSON.pretty_generate(doc) + "\n")
      csv = CSV.generate(row_sep: "\r\n") do |output|
        output << ["release_id", *COLUMNS]
        rows.each do |row|
          cells = row.values_at(*COLUMNS).map do |value|
            # Escape spreadsheet formulas in submitter text, keeping numbers numeric.
            value.is_a?(String) && value.match?(/\A[[:space:]]*[=+@-]/) ? "'#{value}" : value
          end
          output << [doc.fetch("release_id"), *cells]
        end
      end
      machine_file("#{prefix}.csv", csv)
      scope.merge("result_count" => rows.length, "json_url" => "#{@origin}/#{prefix}.json",
                  "csv_url" => "#{@origin}/#{prefix}.csv")
    end

    def table(dataset, split, rows)
      slug, id = dataset.fetch("dataset_id"), split.fetch("split_id")
      dir = "data/#{slug}/#{id}"
      page = Jekyll::PageWithoutAFile.new(@site, @site.source, dir, "index.html")
      title = "#{dataset.fetch('name')} — #{split.fetch('name')}"
      page.data = {
        "layout" => "rankings", "permalink" => "/#{dir}/", "title" => "#{title} rankings",
        "page_title" => title, "eyebrow" => "Published rankings", "hide_header_background" => true,
        "description" => "#{title} ranks, scores and result records for #{@metadata.fetch('release_id')}.",
        "rows" => rows, "split" => split
      }
      @site.pages << page
    end
  end
end
