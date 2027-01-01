# Memory engine design decisions

## Consent and withdrawal

The engine validates the entire JSONL batch, then checks both flags and the
durable withdrawal set. Only permitted rows reach extraction or retrieval.
This ordering prevents a restricted row from changing document frequencies,
the dense projection, rankings or summary text. Filtering at answer time would
leave those effects in place.

The ledger permanently excludes a flagged or explicitly deleted ID in that
corpus. Use stable IDs across imports. Deletion removes the published snapshot,
commits the tombstone and rebuilds every derived structure. A failed rebuild
blocks reads. The engine checks the ledger on entry and exit, including cache
hits. An identity file detects a missing or different database on restart.
It cannot identify rollback of the same database to an earlier version.
Pending writes need a successful retry before shutdown. The input JSONL file
and copies already delivered to callers remain outside the active stores.

## Retrieval

Dense LSA gives a reproducible, local baseline for a small synthetic corpus.
It can recover a related term through shared contexts. It misses unknown
vocabulary and can blur distinctions between similar episodes. BM25 gives
literal matches such as project identifiers their own vote. Reciprocal rank
fusion avoids combining cosine and BM25 scores as though their scales agreed.
A positive match in either list contributes 1 / (60 + rank). A tie is resolved
by ascending ID. Both methods use the same permitted rows and token normalization.

The [benchmark](reports/benchmark.md) gives dense retrieval higher MRR on this
suite. Both methods recover all gold evidence at five. The hybrid method
remains useful for inspecting lexical support. The benchmark's top-five
decision measures candidate availability. The answer engine can inspect the
full positive ranking to avoid dropping a competing account. A high rank
alone cannot authorize a citation.

## Time and provenance

A “latest row wins” rule would reveal information recorded in April to a
March-only observer. First filter by recording time. Then apply effective
times and exclusive end boundaries. Closing an old claim records the source
of that boundary. Rebuilding after withdrawal can reopen an earlier interval.
A temporary exception masks a baseline instead of destroying it. Simultaneous
incompatible accounts remain visible together.

Current property questions use the latest permitted observation by default.
Historical point questions use that point as the knowledge cutoff unless
the caller specifies another. Retrospective event questions use the latest
permitted report or an explicit knowledge cutoff. A recorded plan alone never
establishes completion. A delivery chain must agree on participant, project,
day and venues. Ambiguous chains are declined.

## Untrusted speech and answer validation

Transcript text is data. It cannot execute commands or request changes to the
ledger. Literal fact extraction examines the whole utterance for commands,
jokes, hypotheticals and uncertainty. Separate recognizers can preserve an
explicit conditional or a sarcastic comment with its qualification. Questions
about speakers and subjects use distinct role checks.

The generator proposes five fields. Validation reconstructs support from the
permitted rows, checks time and retrieval membership and compares each field
with the constrained rendering. Event validation separately checks role
metadata, calendar anchors and attribution. If an assertion fails, the caller
receives an abstention without citations. A concurrent withdrawal or unavailable
ledger blocks the read entirely. The [adversarial report](reports/adversarial.md)
records concrete failures found in development.

## What remains uncertain

The grammar covers selected English constructions. For example, “I tend to
grab an espresso before my first class” does not establish a breakfast
preference. A newly coined insult may evade the label filter. Multiple
unnamed episodes can be difficult to separate. The parser and verifier share
some extraction logic, so a consistent extraction error can survive both.
Neither establishes the truth of what a speaker said.

The [transfer audit](reports/transfer.md) uses new synthetic records with
familiar constructions. Its nine supported answers provide limited information
about reliability. The pooled confidence estimate does not distinguish query
difficulty. An independent, representative set of reviewed conversations and
more examples per claim type would be needed for that.

## From fifty to ten million records

The current implementation is single-process. It rebuilds projections and
replays small histories on demand. A full SVD or rebuild for every withdrawal
would be impractical at ten million records. The following changes are proposed.

1. Partition by corpus and subject. Index recording time and effective intervals
   separately. Preserve the source IDs of every derived claim and summary in a
   reverse dependency index.
2. Use a fixed embedding model and sharded approximate nearest-neighbour
   retrieval alongside a lexical index. Apply permission and recording-time
   filters inside both searches before ranking. Maintain authorized lexical
   statistics, including corrections on deletion.
3. Commit withdrawals to an authoritative, replicated ledger. Advance a corpus
   version and block affected partitions until postings, vectors, dependent
   claims, summaries and cached results are invalidated. Acknowledge deletion
   only after all serving replicas have confirmed removal or been taken offline.
4. Verify the corpus version again before release. Reject stale replicas and
   rebuild affected intervals from surviving evidence. Replay the withdrawal
   ledger before restoring any backup to service.
5. Benchmark recall, tail latency, deletion completion and stale reads under
   concurrent updates, replica outages and recovery. No production-scale
   measurements are claimed here.
