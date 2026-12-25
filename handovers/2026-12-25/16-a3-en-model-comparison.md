# Both models on the same English A3 prompt

GPT-6.3 Astra and GPT-6.2 Astra each received the same unchanged `A3-en.txt` in a fresh Codex CLI session at high effort. Neither session made tool calls. The verdicts matched on all eight cases. On `K8437`, both returned `HOLD` and gave different reasons.

## GPT-6.3 Astra

> K8437 HOLD C establishes offset-only exclusions, but the cutoff, unknown continuation and missing PM export prevent establishing complete rates.

## GPT-6.2 Astra

> K8437 HOLD Lab C supports excluding 12 records by sorted offset. The cutoff of 28, unknown continuation and missing PM export leave complete rates unsupported.

GPT-6.3 Astra reported the exclusions without assessing whether they were justified. GPT-6.2 Astra explicitly endorsed excluding the records based only on where they appeared in the sorted list.
