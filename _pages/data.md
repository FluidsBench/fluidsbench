---
layout: support
title: Data & API
page_title: Data & API
page_description: Browse published rankings by split or download results as JSON and CSV.
permalink: /data/
description: Machine-readable rankings, benchmark results and citation records from FluidsBench.
hide_header_background: true
exclude_from_release: true
---

{% assign release = site.data.submission_status.release %}
{% assign api = site.data.public_rankings %}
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
    {% if api %}<a href="{{ '/api/v1/latest.json' | relative_url }}">Latest release JSON</a>{% endif %}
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

{% if api %}

<section class="ux-support-section" aria-labelledby="data-datasets-heading">
  <h2 id="data-datasets-heading">Rankings by dataset and split</h2>
  <p>Choose a split to read its table and download its rankings. Dataset downloads cover all splits in this release.</p>
  {% for dataset in api.datasets %}
  <section class="ux-ranking-group" id="{{ dataset.dataset_id }}">
    <div>
      <h3>{{ dataset.name | escape }}</h3>
      <span>{{ dataset.result_count }} published {% if dataset.result_count == 1 %}result{% else %}results{% endif %}</span>
    </div>
    <div class="ux-data-release-links">
      <a aria-label="{{ dataset.name | escape }} rankings JSON" href="{{ dataset.json_url | remove_first: site.url | escape }}">Rankings JSON</a>
      <a aria-label="{{ dataset.name | escape }} rankings CSV" href="{{ dataset.csv_url | remove_first: site.url | escape }}">CSV</a>
      <a aria-label="{{ dataset.name | escape }} full results JSON" href="{{ dataset.full_results_url }}">Full results JSON ↗</a>
    </div>
    {% if dataset.result_count > 0 %}
    <div class="ux-data-datasets">
      <ul>
        {% for split in dataset.splits %}
        {% if split.html_url %}<li><a aria-label="{{ dataset.name | escape }} {{ split.name | escape }} rankings, {{ split.result_count }} results" href="{{ split.html_url | remove_first: site.url | escape }}">{{ split.name | escape }} <span>{{ split.result_count }}</span></a></li>{% endif %}
        {% endfor %}
      </ul>
    </div>
    {% endif %}
  </section>
  {% endfor %}
</section>

<section class="ux-support-section ux-ranking-guide" aria-labelledby="api-heading">
  <h2 id="api-heading">Programmatic access</h2>
  <p>Start with <a href="{{ '/api/v1/latest.json' | relative_url }}"><code>/api/v1/latest.json</code></a>. Each dataset and split lists its <code>json_url</code>, <code>csv_url</code> and result count. Populated splits also have an <code>html_url</code>. No account or API key is required.</p>
  <p>These URLs follow the latest official release. Check <code>release_id</code> when combining files. Use the published <code>rank</code> and <code>display_value</code> to preserve ties. The unrounded <code>value</code> can differ for tied models. <a href="{{ '/llms.txt' | relative_url }}">Guide for agents →</a></p>
</section>
{% endif %}

<section class="ux-quickstart ux-data-example" aria-labelledby="data-example-heading">
  <div>
    <h2 id="data-example-heading">Look up a ranking</h2>
    <p>Find the top-ranked result for WindsorML Full. Ranks apply within a release, dataset and split. A tie can return more than one row.</p>
    <a href="{{ feed_base }}manifest.json">See metric definitions and ranking rules <span aria-hidden="true">↗</span></a>
  </div>
  <div class="ux-code-panel">
    <div class="ux-code-label">Terminal <span>curl · jq</span></div>
    {% if api %}
    <pre><code>curl -fsSL \
  "{{ '/api/v1/windsorml/full.json' | absolute_url }}" |
  jq -r '.results[] | select(.rank == 1)
    | [.model, .display_value, .result_url] | @tsv'</code></pre>
    {% elsif rankings_available == 'true' %}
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
  {% if release.id == 'fluidsbench-dec2026-v1' or release.id == 'fluidsbench-dec2026-v2' or release.id == 'fluidsbench-dec2026-v3' or release.id == 'fluidsbench-dec2026-v4' %}
  <p><a href="{{ example_record }}">Example result record · Transolver on WindsorML Full <span aria-hidden="true">↗</span></a></p>
  {% endif %}
  <p><a href="{{ result_format_url }}">Result package format <span aria-hidden="true">↗</span></a></p>
</section>
{% else %}
<p>Result feeds will be available when an official leaderboard release is published.</p>
{% endif %}
