---
layout: support
title: Data & API
page_title: Data & API
page_description: Public JSON feeds for downloading, analysing and citing FluidsBench results.
permalink: /data/
description: Machine-readable rankings, benchmark results and citation records from FluidsBench.
hide_header_background: true
exclude_from_release: true
---

{% assign release = site.data.submission_status.release %}
{% if site.launch.leaderboard_visible and release.status == 'official' %}
{% assign feed_base = release.asset_base_url | append: 'leaderboard/' %}
{% assign rankings_path = 'assets/data/leaderboard/' | append: release.id | append: '/rankings.json' %}
{% capture rankings_available %}{% file_exists {{ rankings_path }} %}{% endcapture %}
{% assign result_format_url = site.submission_repository_url | append: '/blob/' | append: release.id | append: '/docs/RESULT_FORMAT.md' %}
{% assign example_record = feed_base | append: 'claims/windsorml/full/physicsnemo-transolver-windsorml-full-v1.json' %}

<section class="ux-data-release" aria-label="Published release">
  <div>
    <p class="ux-page-eyebrow">Official release</p>
    <code>{{ release.id }}</code>
  </div>
  <div class="ux-data-release-links">
    <a href="{{ feed_base }}manifest.json">Release manifest <span aria-hidden="true">↗</span></a>
    <a href="{{ release.archive_url }}">Release archive <span aria-hidden="true">↗</span></a>
  </div>
</section>

<section class="ux-support-section ux-data-downloads" aria-labelledby="data-downloads-heading">
  <h2 id="data-downloads-heading">Download results</h2>
  <div class="ux-feature-grid">
    {% if rankings_available == 'true' %}
    <section class="ux-feature">
      <h3>Rankings</h3>
      <p>Model names, affiliations, parameters, scores and ranks by dataset and split.</p>
      <a href="{{ rankings_path | relative_url }}">Open rankings JSON <span aria-hidden="true">→</span></a>
    </section>
    {% endif %}
    <section class="ux-feature">
      <h3>Full results</h3>
      <p>Detailed metrics, submitter-reported methodology, profile links and validation references.</p>
      <a href="{{ feed_base }}all.json">Open full results JSON <span aria-hidden="true">↗</span></a>
    </section>
    <section class="ux-feature">
      <h3>Result records</h3>
      <p>Find a versioned record with its release, rank, permalink and evidence hashes.</p>
      <a href="{{ feed_base }}claims/index.json">Open result index JSON <span aria-hidden="true">↗</span></a>
    </section>
  </div>
</section>

<section class="ux-data-datasets" aria-labelledby="data-datasets-heading">
  <h2 id="data-datasets-heading">Results by dataset</h2>
  <ul>
    {% assign datasets = site.data.dataset_catalog | sort %}
    {% for dataset in datasets %}
    {% assign id = dataset[0] %}
    {% assign display = site.data.leaderboard_display[id] %}
    {% unless display.hidden or display.coming_soon %}
    <li><a href="{{ feed_base }}datasets/{{ id }}.json">{{ dataset[1].name }} <span>JSON <span aria-hidden="true">↗</span></span></a></li>
    {% endunless %}
    {% endfor %}
  </ul>
</section>

<section class="ux-quickstart ux-data-example" aria-labelledby="data-example-heading">
  <div>
    <h2 id="data-example-heading">Look up a ranking</h2>
    <p>Find the top-ranked result for WindsorML Full. Ranks apply within a release, dataset and split. A tie can return more than one row.</p>
    <a href="{{ feed_base }}manifest.json">See metric definitions and ranking rules <span aria-hidden="true">↗</span></a>
  </div>
  <div class="ux-code-panel">
    <div class="ux-code-label">Terminal <span>curl · jq</span></div>
    {% if rankings_available == 'true' %}
    <pre><code>curl -fsSL \
  "{{ rankings_path | absolute_url }}" |
  jq -r '.results[]
    | select(.dataset_id == "windsorml" and .split_id == "full")
    | select(.rank == 1)
    | [.model, .display_value, .result_url] | @tsv'</code></pre>
    {% else %}
    <pre><code>curl -fsSL \
  "{{ feed_base }}datasets/windsorml.json" |
  jq -r '.[] | select(.split_id == "full" and .ranking.rank == 1)
    | [.model, .ranking.display_value, .submission_id] | @tsv'</code></pre>
    {% endif %}
  </div>
</section>

<section class="ux-support-section" aria-labelledby="data-citation-heading">
  <h2 id="data-citation-heading">Cite a result</h2>
  <p>Include the release ID, dataset, split and result permalink. Use the result record to check citation eligibility and trace the score back to its evidence.</p>
  {% if release.id == 'fluidsbench-dec2026-v1' or release.id == 'fluidsbench-dec2026-v2' %}
  <p><a href="{{ example_record }}">Example result record · Transolver on WindsorML Full <span aria-hidden="true">↗</span></a></p>
  {% endif %}
  <p><a href="{{ result_format_url }}">Result package format <span aria-hidden="true">↗</span></a></p>
</section>
{% else %}
<p>Result feeds will be available when an official leaderboard release is published.</p>
{% endif %}
