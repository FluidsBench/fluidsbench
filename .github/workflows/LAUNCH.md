# Production deployment and leaderboard publication

The production source is `FluidsBench/fluidsbench:main`. Participant submissions
and scientific contracts are in `FluidsBench/fluidsbench-submission:main`.
The website deploys through GitHub Actions Pages artifacts, without a generated
source branch. The `PUBLISH_SITE` repository variable enables deployment only
after launch checks and Pages hosting are configured.

## Opening submissions on the live site

The root site accepts submissions for AhmedML, AirfRANS Full/Scarce/AoA, DrivAerML,
DrivAerNet++, HiLiftAeroML and WindsorML. AirfRANS Reynolds remains closed.
Opening a dataset does not publish any model results.

Pin `submission_source_ref` to the reviewed submission commit and refresh its
catalog entries, public schemas, pressure references and quickstart links.
Generate `_data/submission_status.json` with the current checkout as
`--submission-root` and the official results checkout as `--release-root`.
Keep `leaderboard_source_ref`, `leaderboard_base_url`, the manifest checksum
and the launch release ID together at the selected official release.
Archived builds use their own artifact for both inputs. See CONTRIBUTING.md
for the checks against both revisions.

The production build checks native profile bytes, fingerprints final CSS and
validates the launch phase before uploading a Pages artifact. Protect `main`
with required CI and pull-request review. Confirm the public website after deployment.

## First leaderboard release

Record eligible PRs and exact participant commits at the cutoff. Review packages
using contributor and maintainer checks. Prepare the cohort on a release branch,
publish immutable assets and verify their checksums. Run **Publish immutable
leaderboard release snapshot** from `main` with the exact artifact commit and
release ID. Set `phase: live`, `release_id`, the pinned `leaderboard_source_ref`,
immutable `leaderboard_base_url` and `leaderboard_manifest_sha256` together.
The live build rejects unofficial or mismatched releases and floating feeds.
Corrections require new release IDs; preserve published snapshots.
