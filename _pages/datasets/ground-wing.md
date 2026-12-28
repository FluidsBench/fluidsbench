---
layout: page
dataset_id: ground-wing
permalink: /datasets/ground-wing/
title: Ground-Wing dataset
page_title: Ground-Wing dataset
page_description: Dataset overview and leaderboard submission format for Ground-Wing.
nav: false
hide_header_background: true
compact_masthead: true
---

{% if site.data.leaderboard_display["ground-wing"].coming_soon %}
{% include dataset_coming_soon.html slug="ground-wing" %}
{% else %}

<div class="dataset-page">
  {% include dataset_intro.html slug="ground-wing" %}

  <section class="dataset-panel">
    <h3>Dataset summary</h3>
    <dl class="dataset-facts">
      <div>
        <dt>Geometry</dt>
        <dd>A single-element inverted front wing with rectangular endplates. The geometry variants change the profile, chord, sweep, angle of attack and tip twist.</dd>
      </div>
      <div>
        <dt>Cases</dt>
        <dd>The 770 runs cover 194 wing geometries. The benchmark includes four ride heights for 188 geometries and three for the remaining six. The three test sets contain 211 unique runs in total.</dd>
      </div>
      <div>
        <dt>Solver</dt>
        <dd>Steady incompressible RANS with the realizable k-ε model in STAR-CCM+, at 50 m/s over a moving ground.</dd>
      </div>
      <div>
        <dt>Mesh scale</dt>
        <dd>About 0.8–1.4 million surface polygons and 30–38 million volume points for each case.</dd>
      </div>
      <div>
        <dt>License</dt>
        <dd>CC BY 4.0, as the dataset source states.</dd>
      </div>
    </dl>
  </section>

  <section id="dataset-start" class="dataset-panel dataset-getting-started">
    {% include dataset_getting_started.html slug="ground-wing" %}
  </section>

{% include dataset_design_space.html slug="ground-wing" %}

  <section class="dataset-panel">
    <h3>Benchmark splits</h3>
    <p>
      The source paper publishes these three splits. All ride heights of a geometry are in the same part of a split. Thus, a test geometry is not
      in the training data at a different ride height. The case lists are <code>official</code> in the FluidsBench contract.
    </p>
    <div class="dataset-table-wrap">
      <table class="dataset-table compact">
        <thead>
          <tr>
            <th>Split</th>
            <th>Purpose</th>
            <th>Train</th>
            <th>Validation</th>
            <th>Test</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><code>stratified</code></td><td>Primary benchmark, stratified over the geometry space.</td><td>547</td><td>72</td><td>71</td></tr>
          <tr><td><code>drag_outlier</code></td><td>Extrapolation to the extremes of the drag envelope.</td><td>558</td><td>68</td><td>64</td></tr>
          <tr><td><code>interpolated</code></td><td>Airfoil profiles that are not in the training data.</td><td>547</td><td>72</td><td>80</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="dataset-panel">
    {% include dataset_submission.html slug="ground-wing" dataset="Ground-Wing" %}
  </section>

  <section class="dataset-panel">
    <h3>Evaluate and submit</h3>
    <p>
      Follow the
      <a href="{{ site.submission_repository_url }}/blob/{{ site.submission_source_ref }}/benchmark-specs/ground-wing/QUICKSTART.md">Ground-Wing participant quickstart</a>.
      The participant tool downloads the pinned test data and the scoring support. It checks and evaluates the native predictions of the full
      split. Then it makes and checks the result package. A <code>surface_and_volume</code> package has 158 profile series for each case. A
      <code>surface_only</code> package has the 39 Cp cuts and can get at most 60 of 100 points. Follow the
      <a href="{{ '/run/' | relative_url }}#ground-wing">submission instructions</a> to send your result folder for review.
    </p>
  </section>

  <section id="dataset-evaluation" class="dataset-panel">
    {% include dataset_scoring_contract.html slug="ground-wing" dataset="Ground-Wing" %}
  </section>

  <section class="dataset-panel">
    <h3>Profiles</h3>
    <p>
      Chord, sweep, angle of attack and twist change from case to case. For this reason, the evaluator finds the profile locations on the native
      surface of each case. The leaderboard plots show the native CFD values at the native IDs that the evaluator scores. The values are not
      resampled or interpolated, and gaps stay open.
    </p>
    <div class="dataset-table-wrap">
      <table class="dataset-table compact">
        <thead><tr><th>Family</th><th>Series per case</th><th>Definition</th></tr></thead>
        <tbody>
          <tr>
            <td><code>cp_cut</code></td>
            <td>39</td>
            <td>Plane cuts at y = −0.95 … +0.95 m, one every 0.05 m. Each sample is one cut segment with the Cp of its raw VTP cell. The coordinate is the arc length from the TE over the pressure side and around the LE.</td>
          </tr>
          <tr>
            <td><code>ground_gap_velocity</code></td>
            <td>117</td>
            <td>Vertical lines at the LE, the suction peak and the TE of each station, from the ground to 0.5 mm below the wing. The value is |U|/U<sub>∞</sub> at native volume points.</td>
          </tr>
          <tr>
            <td><code>endplate_wake</code></td>
            <td>2</td>
            <td>Lines along x at y = ±1.0075 m, from the endplate TE to 6 m behind it, at the mean TE height of the tip sections.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="dataset-panel">
    <h3 id="metric-definitions">Metric definitions</h3>
    <dl class="metric-definition-list">
      <div>
        <dt>Relative L2 error</dt>
        <dd>
          For each test case, the evaluator uses every entity of the native support. These are the VTP polygons for the surface and the VTU points
          inside the training box for the volume. It calculates \(E = 100\,\sqrt{\sum_i w_i \lVert \hat{q}_i - q_i \rVert^2} / \sqrt{\sum_i w_i \lVert q_i \rVert^2}\)
          from the sums over all prediction chunks. A vector field uses the componentwise difference, not the difference of the magnitudes. The split
          value is the arithmetic mean of the case values.
        </dd>
      </div>
      <div>
        <dt>Native-unit evaluation</dt>
        <dd>
          The evaluator does not score normalised or standardised training targets. If a model predicts normalised values, undo the transform
          before you write the predictions. <code>MeanPressureCoefficient</code> is the static gauge pressure divided by
          q<sub>∞</sub> = 0.5 ρ U<sub>∞</sub><sup>2</sup>, with the freestream static pressure at 0 Pa gauge.
          <code>MeanWallShearStress</code> is in Pa, and <code>DimensionlessMeanVelocity</code> is U/U<sub>∞</sub>.
        </dd>
      </div>
      <div>
        <dt>Surface pressure relative L2</dt>
        <dd>
          The area-weighted relative L2 of <code>MeanPressureCoefficient</code> on every native polygon is the primary value. The equal-polygon
          value, in which each polygon counts equally, is a report-only secondary value.
        </dd>
      </div>
      <div>
        <dt>Surface wall-shear relative L2</dt>
        <dd>
          The area-weighted relative L2 of the three-component <code>MeanWallShearStress</code> on every native polygon is the primary value. The
          equal-polygon value is a report-only secondary value.
        </dd>
      </div>
      <div>
        <dt>Volume velocity relative L2</dt>
        <dd>The equal-point relative L2 of the three-component <code>DimensionlessMeanVelocity</code> on every native point inside the training box.</dd>
      </div>
      <div>
        <dt>Volume pressure relative L2</dt>
        <dd>The equal-point relative L2 of <code>MeanPressureCoefficient</code> on the same points.</dd>
      </div>
      <div>
        <dt>Equal-polygon convention</dt>
        <dd>
          The equal-polygon surface values agree with the convention of the source paper and of AB-UPT. Training can use normalised targets, but the
          evaluation uses the predictions and the targets in native units. FluidsBench uses the area-weighted value as its primary surface metric.
        </dd>
      </div>
      <div>
        <dt>Coefficient of determination</dt>
        <dd>
          For scalar values \(y_i\), \(R^2 = 1 - \sum_i(\hat{y}_i - y_i)^2 / \sum_i(y_i - \bar{y})^2\), with \(\bar{y}\) the mean of the truth. It is
          not the squared correlation coefficient. Higher is better, and 1.0 is perfect.
        </dd>
      </div>
      <div>
        <dt id="force-metrics">C<sub>l</sub>, C<sub>d</sub> and C<sub>m</sub> R<sup>2</sup></dt>
        <dd>
          Equal-case R² values of the coefficients that the evaluator integrates from the predicted Cp and wall shear on the native polygons. The
          reference values are U<sub>∞</sub> = 50 m/s, ρ = 1.18858 kg/m³ and A<sub>ref</sub> = 1 m². The evaluator calculates the truth coefficients from the truth fields
          with the same code, and checks them against the scoring support. C<sub>m</sub> is the +y moment about the quarter-chord point of the
          centreline section, positive nose-up, with the centreline chord as the reference length. The C<sub>l</sub>, C<sub>d</sub> and
          C<sub>m</sub> weights are 15 %, 5 % and 5 % of the overall score.
        </dd>
      </div>
      <div>
        <dt>Field, force and profile scores</dt>
        <dd>
          Each group score is the normalised weighted mean of its bounded component scores. The field score uses the four field errors. The force
          score uses the three force R² values. The profile score uses the two profile R² values.
        </dd>
      </div>
      <div>
        <dt id="profile-metrics">Cp cut R<sup>2</sup></dt>
        <dd>
          A global R² over the 39 plane cuts of all cases. Inside each cut, the evaluator normalises the trapezoid weights along the arc length to a
          sum of 1. It never bridges an unsupported gap.
        </dd>
      </div>
      <div>
        <dt>Velocity profile R<sup>2</sup></dt>
        <dd>
          A global R² of |U|/U<sub>∞</sub> over the 117 ground-gap lines and the 2 wake lines of all cases. Each line uses the same normalised
          trapezoid weights as a Cp cut. Each sample is one native volume point. A <code>surface_only</code> result has no velocity profiles.
        </dd>
      </div>
      <div>
        <dt>C<sub>d</sub> and C<sub>l</sub> MAE</dt>
        <dd>The mean absolute error of the integrated C<sub>d</sub> and C<sub>l</sub> over the cases. These paper metrics are report-only and have no weight.</dd>
      </div>
    </dl>
  </section>

  <section class="dataset-panel">
    <h3 id="overall-score">Default overall score</h3>
    <p>
      The official rank uses the overall score, a bounded weighted score from 0 to 100. You can sort the table by one metric, but the sort does
      not change the official rank. Compare scores only in the same split. A score of 90 does not mean 90 % accuracy.
    </p>
    <p>
      Fields give 50 %, forces 25 % and profiles 25 % of the score. A <code>surface_only</code> result gets 0 for the volume velocity, the volume
      Cp and the velocity profiles. The weights are not renormalised, so the maximum is 60. The report-only metrics are not in the overall score.
    </p>
    <pre><code>S_error(q) = 100 * max(0, 1 - E_q / cap_q)
S_R2(q)    = 100 * min(1, max(0, R2_q))
S_overall  = sum(weight_q * S_q)</code></pre>
    <div class="dataset-table-wrap">
      <table class="dataset-table compact">
        <thead><tr><th>Component</th><th>Weight</th><th>Cap or transform</th></tr></thead>
        <tbody>
          <tr><td>Surface <code>MeanPressureCoefficient</code>, area-weighted relative L2</td><td>15%</td><td>15% cap</td></tr>
          <tr><td>Surface <code>MeanWallShearStress</code>, area-weighted relative L2</td><td>10%</td><td>20% cap</td></tr>
          <tr><td>Volume <code>DimensionlessMeanVelocity</code>, equal-point relative L2</td><td>15%</td><td>12% cap</td></tr>
          <tr><td>Volume <code>MeanPressureCoefficient</code>, equal-point relative L2</td><td>10%</td><td>15% cap</td></tr>
          <tr><td>C<sub>l</sub> R<sup>2</sup></td><td>15%</td><td>Clamped to [0, 1]</td></tr>
          <tr><td>C<sub>d</sub> R<sup>2</sup></td><td>5%</td><td>Clamped to [0, 1]</td></tr>
          <tr><td>C<sub>m</sub> R<sup>2</sup></td><td>5%</td><td>Clamped to [0, 1]</td></tr>
          <tr><td>Velocity profile R<sup>2</sup></td><td>15%</td><td>Clamped to [0, 1]</td></tr>
          <tr><td>Cp cut R<sup>2</sup></td><td>10%</td><td>Clamped to [0, 1]</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="dataset-panel">
    <h3>Links</h3>
    <ul>
      <li><a href="https://huggingface.co/datasets/andreacenzato/Ground-Wing">Ground-Wing dataset on Hugging Face</a></li>
      <li><a href="https://arxiv.org/abs/2611.04571">Ground-Wing paper on arXiv</a></li>
      <li>{% include dataset_leaderboard_link.html slug="ground-wing" %}</li>
    </ul>
  </section>
</div>
{% endif %}
