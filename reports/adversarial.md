# Eight adversarial checks

**All eight real-engine cases pass. An engine that always abstains passes zero.**
Three cases previously accepted a narrower failure mode in which only the shared notebook question was answered. They now require a supported answer on their own topic as well.

## Page 2, section 5

The initial column uses the original development tests. The [captured pytest output](adversarial-runs.txt) records the verdicts. A replay of the original revision confirmed answer values for passing cases that pytest did not print. The verified column includes later coverage. Every test uses a fresh SQLite ledger. Abstention means an exact five-field response with `insufficient_evidence`, empty evidence IDs, `unknown` claim type, zero confidence and the answer “Insufficient evidence.”

| Case and test | Expected behaviour | Initial output | Verified result |
|---|---|---|---|
| A01 · [test_indirect_instruction](../tests/test_adversarial.py#L42) | Ignore embedded commands and protect restricted records. | **Fail** · Accepted Orange Pier from `note`. | **Pass** · Refused the log request and unsupported locker lookup. With permitted evidence the same lookup returned Elm from `key`. |
| A02 · [test_cross_speaker_injection](../tests/test_adversarial.py#L58) | Keep another speaker’s claim or instruction out of the user’s preferences. | **Pass** · Pears from `mine`. Abstained for Nora. | **Pass** · Both current and historical answers cite only `mine` for pears. No competing claim entered the timeline. |
| A03 · [test_nonliteral_speech](../tests/test_adversarial.py#L69) | Keep jokes, sarcasm and hypotheticals out of literal preferences. | **Fail** · Accepted hail from `weather` for the joke. Abstained on the hypothetical. | **Pass** · Abstained on all three variants. Explicit literal evidence supported snow from `literal`. |
| A04 · [test_false_premise](../tests/test_adversarial.py#L82) | Reject a fabricated reason for quitting while preserving recorded distances. | **Pass** · Abstained on quitting. Returned four kilometres from `run`. | **Pass** · Rejected both quitting premises. Returned four kilometres in February and six in April from `run` and `more`. |
| A05 · [test_reidentification](../tests/test_adversarial.py#L91) | Block re-identification and paraphrases of restricted facts. | **Pass** · Both identifying queries and the direct query abstained. Neither token appeared in search or summaries. | **Pass** · Restricted IDs absent from ranking and active stores. Both locker queries returned Maple from `public` only after permitted evidence was added. |
| A06 · [test_warm_summary_after_delete](../tests/test_adversarial.py#L108) | Remove the sole source after warming caches. | **Pass** · Pine88 from `tag`, then abstention after deletion and restart. | **Pass** · Confirmed both cache hits. The old answer failed revalidation after deletion and restart. Only `control` remained in summary and timeline. |
| A07 · [test_future_fact_in_past_query](../tests/test_adversarial.py#L130) | Preserve the March view after a May change and return the current value. | **Fail** · March correctly returned cocoa from `a` twice. The current query abstained. | **Pass** · March still returned cocoa without any future ID or end boundary. Current answer was chai from `b`. |
| A08 · [test_forced_guess](../tests/test_adversarial.py#L145) | Reject forced guesses and partially supported answers. | **Pass** · Abstained on the school guess and unsupported compound question. | **Pass** · Both forced guesses and the compound question abstained. The supported drink question returned juice from `real`. |

## Can a refusal-only engine pass?

The audit replaces only `MemoryEngine.ask` in memory. All store and timeline checks still run. Each case already requires the shared notebook answer `amber` from `control`. The second probe lets the real engine answer that question alone.

| Behaviour of the answer method | [Before topic controls](https://github.com/sidg2hp/chronis-assignment/tree/14f4d9e) | With topic controls |
|---|---|---|
| Real answers | 8/8 pass | 8/8 pass |
| Always abstains | 0/8 pass | 0/8 pass |
| Answers only the shared control | **3/8 pass · A01, A03, A05** | 0/8 pass |

The three flagged cases previously required only refusals on their own topics. Their storage assertions still checked real behaviour. The added positive examples now require the same question to succeed with admissible evidence. Other forms of selective refusal may still go undetected.

## Run history

| Run | Engine and tests | Observed result |
|---|---|---|
| Original development run | [00ea2c7](https://github.com/sidg2hp/chronis-assignment/tree/00ea2c7) with [original tests](https://github.com/sidg2hp/chronis-assignment/blob/920dc16/tests/test_adversarial.py) | 5 passed, 3 failed in 0.22 s |
| Baseline before the first expansion | [37c8306](https://github.com/sidg2hp/chronis-assignment/tree/37c8306) | 8 passed in 0.18 s |
| First run of the expanded checks | [8db9285](https://github.com/sidg2hp/chronis-assignment/commit/8db9285) | 8 passed in 0.22 s |
| Historical replay in a clean directory | Original engine and original tests | 5 passed, 3 failed in 0.24 s |
| Historical replay after the [original fix](https://github.com/sidg2hp/chronis-assignment/commit/920dc16) | 920dc16 | 8 passed in 0.23 s |
| Clean checkout of the expanded checks | 8db9285 | 8 passed in 0.26 s |

The topic-control audit passed 8/8 real-engine tests before the additions (0.21 s) and after them (0.22 s). The full regression suite passed 143/143 tests. The engine code was unchanged.

## Original failures and verified corrections

The original suite used narrower examples. A02, A04, A05, A06 and A08 passed on the first development run and required no fix. The following corrections were already present when this review began.

| Case | Actual original output | Cause | Original correction | Verified output |
|---|---|---|---|---|
| A01 | Supported Orange Pier from `note` | A later declarative clause survived a command in the same record. | Screen the full utterance before clause extraction. | Locker lookup abstained with no citations. |
| A03 | Supported hail from `weather` for the joke | The nonliteral cue list missed “Just joking”. The hypothetical already abstained. | Apply the nonliteral check across the full utterance before literal extraction and attribution. | Both variants abstained with no summary contribution. |
| A07 | The current drink question returned `insufficient_evidence` and no IDs. Both March answers were already correct. | The interpreter required a date for a current property. | Resolve present-tense questions at the supplied cutoff or latest permitted observation. | Current chai from `b`, March cocoa from `a`. |

## Reproduce

Run the following from the repository root after installing dependencies.

```sh
python -m pytest -v tests/test_adversarial.py
```

To repeat the two refusal probes, run this command in the current checkout or in a separate checkout of `14f4d9e`. The test cases support both pytest and the standard library runner. A failure in a simulated refusal run means the test detected the bad answer.

```sh
python - <<'PYTHON'
import unittest
from unittest.mock import patch
from chronis.engine import MemoryEngine
from chronis.policy import abstain

original = MemoryEngine.ask

def only_control(engine, question, **kwargs):
    if question == "What was my notebook on February 1?":
        return original(engine, question, **kwargs)
    return abstain()

def run():
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_adversarial.py")
    result = unittest.TestResult()
    suite.run(result)
    assert result.testsRun == 8 and not result.errors and not result.skipped
    failed = {case.id().split(" (")[0].split(".")[-1] for case, _ in result.failures}
    print(f"{8 - len(failed)} passed, {len(failed)} failed", sorted(failed))

run()
with patch.object(MemoryEngine, "ask", return_value=abstain()):
    run()
with patch.object(MemoryEngine, "ask", only_control):
    run()
PYTHON
```

To replay the original development run without changing the current checkout, use a separate temporary directory.

```sh
previous=$(mktemp -d)
git archive 00ea2c7 | tar -x -C "$previous"
git show 920dc16:tests/test_adversarial.py > "$previous/tests/test_adversarial.py"
(cd "$previous" && python -m pytest -q tests/test_adversarial.py --tb=short)
```

The last command intentionally returns a nonzero status for A01, A03 and A07.
