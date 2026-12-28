---
layout: page
permalink: /pressure-references/
title: Pressure definitions
page_title: Pressure definitions
page_description: Dataset-specific pressure units, reference values and evaluation conventions, with source evidence.
nav: false
hide_header_background: true
compact_masthead: true
---

<div class="dataset-page pressure-reference-page">
  <p>Pressure does not mean the same quantity in every dataset. These definitions distinguish the stored field, its reference and the quantity used for evaluation.</p>
  <p class="dataset-download-note">Pressure definitions checked {{ site.data.pressure_references.audited_on }} against the published benchmark specifications. Unresolved source evidence is identified below.</p>

  <nav class="pressure-reference-index" aria-label="Dataset pressure definitions">
    {% for slug in site.launch.dataset_order %}
    <a href="#{{ slug }}"{% if site.data.leaderboard_display[slug].coming_soon %} class="dataset-coming-soon" data-dataset-id="{{ slug }}" data-dataset-status="coming-soon"{% endif %}>{{ site.data.dataset_catalog[slug].name }}{% if site.data.leaderboard_display[slug].coming_soon %} · Coming soon{% endif %}</a>
    {% endfor %}
  </nav>

  <details class="dataset-appendix pressure-reference">
    <summary>References, relative errors and zero denominators</summary>
    <div class="pressure-reference-body">
      {% for item in site.data.pressure_references.common %}
      {% unless item[0] == 'rotor_rrmse' and site.data.leaderboard_display.rotor37.coming_soon %}<p>{{ item[1] | escape }}</p>{% endunless %}
      {% endfor %}
    </div>
  </details>

{% for slug in site.launch.dataset_order %}
{% if site.data.leaderboard_display[slug].coming_soon %}

  <section id="{{ slug }}" class="pressure-reference-section dataset-coming-soon" data-dataset-id="{{ slug }}" data-dataset-status="coming-soon">
    <h2>{{ site.data.dataset_catalog[slug].name }} <span class="dataset-coming-soon-badge">Coming soon</span></h2>
    <p>The benchmark definition will be published when ready.</p>
  </section>
  {% else %}

  <section id="{{ slug }}" class="pressure-reference-section">
    <h2>{{ site.data.dataset_catalog[slug].name }}</h2>
    <p>{{ site.data.pressure_references.datasets[slug].summary | escape }}</p>
    {% include pressure_reference.html slug=slug full=true %}
  </section>
  {% endif %}
  {% endfor %}
</div>
