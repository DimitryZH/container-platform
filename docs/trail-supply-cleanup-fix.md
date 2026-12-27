# Trail Supply profile-aware cleanup

Related to #19 / Draft PR #20. The [first runtime attempt](trail-supply-runtime-attempt.md)
passed baseline/load but correctly returned exit 2 when ordinary Compose down left
the stopped profiled loadgenerator. Its original evidence and scoped recovery
remain unchanged.

The runner now activates only the reviewed `load` profile for Trail Supply finally
cleanup. This makes the profiled service part of the model that Compose tears down;
it does not start loadgenerator or create resources during cleanup. The explicit
project/file/directory/empty-env binding, `--volumes --remove-orphans`, 20-second
Trail Supply stop grace, overall cleanup deadline and independent remaining-resource
check are unchanged. No global prune, new repository, runtime exception or transport
change is introduced.

Historical Online Shop retains its exact ordinary down command and 10-second stop
grace. A cleanup command error or remaining project resource still fails closed;
an existing application failure, timeout or interruption keeps its primary code.

The regression fake now models the observed Compose behavior: ordinary down removes
baseline services but retains profiled loadgenerator; profile-aware down removes
both. The old implementation fails this regression. Eleven orchestration scenarios
cover normal success, late identity inspection, load timeout, load-start/stop errors,
partial startup, semantic failure, interruption, cleanup command failure, resource
residue and interruption combined with cleanup failure. Resource queries require
the exact generated project label. Legacy failure/interruption tests also assert
their unchanged cleanup command.

Offline/installed-wheel checks precede commit and push. A separately authorized
rerun must use the committed implementation, a fresh candidate/input/context/attempt
admission, baseline without loadgenerator, bounded load and independently verified
automatic cleanup. The original failed-cleanup result is never promoted to success
by a subsequent fix or run. Release/deployment approval, telemetry/SDP acceptance,
merge and issue closure remain separate. PR #20 remains Draft.

Local verification before commit passed: 27 focused Trail Supply/legacy smoke and
transport tests, followed by the full 136-test offline suite through a clean
installed wheel on Python 3.13 (one Windows symlink-privilege skip). Installed
schemas/profiles/verifier/interfaces and the historical negative baseline checks
passed. `git diff --check` passed. Runtime confirmation is recorded separately
against the committed/pushed implementation rather than this working tree.

The subsequently authorized [runtime rerun](trail-supply-cleanup-rerun.md) tested
the committed fix and passed with exit 0, automatic profile-aware cleanup,
independent project resource counts 0/0/0 and no manual recovery. The first
failed-cleanup report remains unchanged.
