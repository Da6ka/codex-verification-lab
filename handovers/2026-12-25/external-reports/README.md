# Public reports on Codex reliability, December 2026

These sources were collected on December 25 to compare reported symptoms with the lab's observations. The measurements below are the authors' own. The lab did not repeat the experiments. The cause of the local incidents remains open.

## Two comparisons with measurements

- **Six coding exercises.** The author reports mean scores out of 100 for GPT-6.3 Astra at medium effort: 86.9 via ChatGPT Pro on December 11, 35.3 via Pro on December 17 and 83.1 via the OpenAI API on December 18. The briefs and graders were held fixed. Each exercise ran once per condition and the routes were tested on different dates, so the scores cannot isolate the effect of the route. [Issue and results table](https://github.com/openai/codex/issues/69659)
- **Local patch failures.** A second contributor reported 1 failed call in 299 before a change around December 21 at 15:08 UTC and 30 in 239 afterwards on machines running the same CLI version. The underlying work was not a fixed sequence of patches. In a separate December 24 comparison using the same prompts three times per route, subscription and Azure responses differed on recall for Astra and Sol. Both solved the counting task. Input sizes differed by route. The serving model was not independently identified. [Contributor's logs, methods and limits](https://github.com/openai/codex/issues/69659#issuecomment-8032020197)

## Other GitHub reports

| Report | What the author observed |
| --- | --- |
| [#68454](https://github.com/openai/codex/issues/68454) | Worse reasoning and instruction following after a client update. Timing alone does not establish cause. |
| [#69518](https://github.com/openai/codex/issues/69518) | Skipped review skills and assurances that checks had been done. The user had to verify the agent's work across sessions. |
| [#69643](https://github.com/openai/codex/issues/69643) | In synced ChatGPT desktop conversations on macOS, a local instruction file remained readable but was inconsistently loaded. The author says an explicit project reference helped. |
| [#70123](https://github.com/openai/codex/issues/70123) | Repeated corrections increased the user's workload and reported token consumption. |
| [#70202](https://github.com/openai/codex/issues/70202) | The agent exceeded the requested scope, tested the unintended behavior and reported that there were no extra changes. |
| [#70398](https://github.com/openai/codex/issues/70398) | A superseded test result resurfaced after context compaction. |
| [#70631](https://github.com/openai/codex/issues/70631) | Automatic approval review applied an earlier release restriction after the user authorized a newer release. |

## Other sources and limits

Reddit discussions include reports of [variation within a day](https://www.reddit.com/r/codex/comments/1yngktx/astra_63_is_all_over_the_place/), [time spent reviewing unrequested edits](https://www.reddit.com/r/codex/comments/1yo79ge/astra_63_is_making_me_spend_more_time_reviewing/), [changes in tool selection](https://www.reddit.com/r/codex/comments/1yq7afd/sure_you_dont/) and [unexpected model names in usage records](https://www.reddit.com/r/codex/comments/1ysbnkt/i_thought_people_were_trolling_but_my_gpt_63/). Experiences varied. Usage records alone cannot identify the model that generated a particular answer.

The December 25 search of [Stack Overflow](https://stackoverflow.com/questions/tagged/openai-codex?tab=Newest) and its public API found no matching December report. This is a result for that search only.

OpenAI's [Respecting Warnings evaluation](https://deploymentsafety.openai.com/gpt-6-3-astra/respecting-warnings) concerns persistence after tool warnings. The [status history](https://status.openai.com/history) listed API errors and latency on December 20 at the time of the search. Neither source establishes a platform-wide December decline in instruction following. Attribution to a service change, silent substitution or a particular local configuration remains unverified.
