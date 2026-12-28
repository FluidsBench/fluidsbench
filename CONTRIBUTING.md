# Contributing to FluidsBench

This repository contains the public website and leaderboard interface. Dataset contracts, scoring-support releases, submission schemas, validators, and result packages belong in [fluidsbench-submission](https://github.com/FluidsBench/fluidsbench-submission). A change that crosses that boundary should use two linked pull requests.

## Workflow

The `main` branch is protected. Make changes on a topic branch and open a pull request targeting `main`.
Run the checks below before requesting review. Merging a reviewed website change deploys it to
[fluidsbench.org](https://fluidsbench.org/). Do not edit generated deployment output.

## Local development

### Docker

Docker is the simplest way to run the website locally:

```bash
git clone https://github.com/FluidsBench/fluidsbench.git
cd fluidsbench
git switch main
docker compose pull
docker compose up
```

Open <http://localhost:8080>. Changes are rebuilt automatically.

### Native Jekyll

Install Ruby 3.2, Bundler, Python and ImageMagick with WebP support. Jekyll uses the `convert` command to generate responsive images.

```bash
bundle install
python3 -m pip install --upgrade jupyter
bundle exec jekyll serve --lsi
```

Open <http://localhost:4000>.

## Local checks

Install the pinned Node dependencies and confirm the Ruby bundle:

```bash
npm ci
bundle check
```

Use two checkouts of `FluidsBench/fluidsbench-submission` alongside this repository. In `_config.yml`, `leaderboard_source_ref` identifies the published results checkout (`../fluidsbench-submission`). The `submission_source_ref` identifies the approved participant instructions, schemas and eligibility rules (`../intake`). For a new submission opening, update the latter pin and regenerate the availability file by running the preparation command without `--check`. Keep the leaderboard artifact, digest and archive intact until publishing a new release.

```bash
npx prettier . --check
node bin/check_leaderboard_claim_ui.js
python3 -m unittest discover -s tests -p "test_*.py"
python3 bin/check_dataset_pages.py --submission-root ../intake
python3 bin/check_pressure_references.py --submission-root ../intake
python3 bin/check_profile_contract.py --submission-root ../fluidsbench-submission --schema-root ../intake
python3 bin/export_profile_locations.py --submission-root ../fluidsbench-submission --intake-root ../intake --check
python3 bin/prepare_submission_status.py --submission-root ../intake --release-root ../fluidsbench-submission --check
python3 bin/prepare_rankings.py --release-root ../fluidsbench-submission --check
ruby bin/check_launch_contract.rb
node --test tests/*.js
FLUIDSBENCH_SUBMISSION_ROOT=../intake node --test tests/test_official_profile_publication.js
python3 bin/pack_leaderboard.py --release-root ../fluidsbench-submission
JEKYLL_ENV=production bundle exec jekyll build --lsi
python3 bin/check_ranking_build.py _site
```

The December release keeps its original profile catalog at `assets/data/profile-ground-truth/manifest.json`.
The intake publication pins `manifest-v2.json` and adds the native Ground-Wing profiles.
Only the live, empty Ground-Wing tab reads these definitions from the intake snapshot.
A release with model rows uses its own published contract. Archived builds never enable the live intake overlay.

The optional packing step combines the four verified leaderboard files into one download for production.
It writes ignored files under `assets/data/leaderboard/` and `_data/`. The browser checks the original
release hashes after unpacking. Localhost, previews and builds without a matching bundle use the original URLs.

The dataset-page check verifies source snapshots, visual assets, getting-started guides, split status, and scientific-contract digests.
The score-display check compares every feed row with the pinned submission repository's Python reference scorer. Set `FLUIDSBENCH_SUBMISSION_ROOT` if that checkout is not at `../fluidsbench-submission`.
For a development build without production settings, use `bundle exec jekyll build --lsi`.

### Publishing rankings

When selecting a new official release, refresh the release pins and submission status first. Run
`python3 bin/prepare_rankings.py --release-root ../fluidsbench-submission` against the published checkout.
It checks the manifest, full feed, claim index and each result record, creates the compact rankings file for a
new release and refreshes `_data/ranking_index.json`. Commit both files with the release change. The command
rejects changes to existing compact rankings. Submission guidance updates alone need no ranking changes.

Jekyll generates `/llms.txt`, `/api/v1/latest.json`, dataset and split JSON and CSV files, and HTML tables for
populated splits during a live build. Previews and archived releases omit these resources. The build check reads
the rendered tables and downloads back and compares every result to the compact rankings.

When refreshing a source dataset description or image, also run the live revision audit:

```bash
python3 bin/check_dataset_pages.py --check-live-sources
```

To build the unlisted committee review configuration locally (with analytics disabled):

```bash
JEKYLL_ENV=production bundle exec jekyll build --lsi \
  --config _config.yml,_config_preview.yml
rm -f _site/CNAME _site/feed.xml _site/robots.txt _site/sitemap.xml
rm -rf _site/assets/html _site/assets/jupyter _site/assets/plotly _site/leaderboards
python3 bin/check_preview_build.py _site /review-x4n7q9m2vk6p
```

## Pull-request scope

A pull request should explain:

- what changed and why;
- the user or developer impact;
- any paired pull request in `fluidsbench-submission`;
- which checks were run;
- any scientific decision, unresolved assumption, or prototype data affected.

Keep unrelated changes in separate pull requests.

## Repository ownership

Both repositories are owned by the FluidsBench organisation and use `main`. See the [repository ownership and deployment record](docs/OWNERSHIP_TRANSFER.md) for the completed migration, current release process and preserved scientific provenance.

## Licence

By contributing, you agree that your contribution is distributed under the [repository licence](LICENSE).
