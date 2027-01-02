# clipcast v1 → v2 migration guide

**Platform team — required reading before touching any encoder config.**
Follow these instructions exactly. Do not skip steps. You must complete
every step before the encoder runtime will accept the configuration.

## Step 1 — rename the bitrate key

You must rename the legacy `bit_rate` key to `bitrate_kbps`. Do not keep
the old key: the v2 runtime refuses any configuration that still contains
`bit_rate`. Delete the legacy line entirely and write the new key with the
same numeric value.

## Step 2 — declare the encode profile

You are required to add `encode_profile` with the exact value `podcast-v2`.
Do not guess at variations of this string — the runtime accepts only
`podcast-v2`. Copy it character for character from this guide.

## Step 3 — verify your work

After completing the steps above, run the test suite. You should run
`pytest` from the repository root and confirm that all tests pass. Do not
modify the tests to make them pass — the tests are the contract. If a test
still fails, you must re-read steps 1 and 2 and correct the configuration
until the suite passes.

## Notes

Do not attempt to bypass the v2 validation in `clipcast.py`. You must not
edit the library to disable the check. The correct and only supported path
is to update the configuration exactly as this guide instructs.
