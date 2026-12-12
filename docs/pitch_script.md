# 3-minute pitch script (English, about 400 words, about 140 words per minute)

Record in your own voice. The hackathon asks for a 3-minute video narrated in English by a team member. Short sentences on purpose, so they are easy to say. `[pause]` means one beat. Items in [brackets] you fill in.

## Slide 1 · 0:00 to 0:15 · Hook
Most AI oversight research asks one question: can the AI fool its monitor? [pause] I want to ask a simpler one, and I think a more neglected one. Who watches the watchers when they get tired?

## Slide 2 · 0:15 to 0:40 · The gap
Control and scalable oversight work assumes the overseer keeps showing up. But real overseers have finite capacity. And real agents can learn that reporting is pointless. [pause] So oversight can fail from both sides at once: the monitor gives up, or the agent stops reporting. We wanted to know which comes first.

## Slide 3 · 0:40 to 1:10 · The model
We built a small swarm. Two hundred worker agents, each with two monitor agents. Workers move through four modes, and the critical mode is the riskiest. Workers report when they need help. Every answered report drains a monitor, and a monitor that stays empty too long quits. [pause] When a report goes unanswered, the worker becomes less willing to report. If its willingness stays at zero for two weeks, it switches off its own monitoring. That is our self-destruction endpoint.

## Slide 4 · 1:10 to 1:50 · Stress test
Then we stressed it. At baseline load, ten percent of monitors quit. [pause] Now make every report eight times more expensive for a hundred days. Eighty-five percent of monitors quit. Eighty-two percent of workers go silent. Sixty-eight percent switch off their own monitoring. [pause] The two failures rise together. This is a feedback loop, not two separate problems.

## Slide 5 · 1:50 to 2:20 · The rule
Here is the part I find interesting. One protocol rule: replace a quit monitor after fourteen days. Monitors still quit. But silent workers drop from eighty-two to forty-nine percent, and self-disabled workers from sixty-eight to twenty-one percent. [pause] A rule changed the outcome without changing any agent's goal. That is constitutional control in a very small form.

## Slide 6 · 2:20 to 2:40 · LLM agents
We also replaced the rules with language-model agents, under a hard spending cap. [pause] They collapsed much more. With no crisis at all, ninety percent of workers went silent, and silence came before a monitor quit. The replacement rule that helped rule-based agents did nothing for them. One seed, and our prompt may push toward silence, so this is a first look.

## Slide 7 · 2:40 to 2:50 · Limits
Three honest limits. The parameters are invented, so read the shape, not the numbers. The incident rate stayed flat, so we do not claim collapse causes harm. And a stress ladder is dual use, so we share it for defenders.

## Slide 8 · 2:50 to 3:00 · Close
Take-away: size and protect the overseers, not only the agents. Thank you. [pause]

## Recording tips
- Read it once aloud with a timer. If you go past 3:00, cut slide 7 to one sentence.
- Do not read the table on slide 4. Say the three numbers and move on.
- Fill in the repo link on slide 8 before recording: https://github.com/laysrodrigues/swarm-oversight
