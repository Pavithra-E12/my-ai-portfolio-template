# Prompt change and re-test

## Initial prompt (before change)
The reviewer-note prompt asked for a short explanation of the triggered rules and why they matter.

## One prompt change made
Added explicit instructions to (1) avoid accusing or implying fraud, (2) state that a flag is not proof of wrongdoing, and (3) never invent facts or add rules.

## Re-test outcome
The deterministic rule-engine test suite was run after this prompt change. All 12 tests passed. These tests verify rule logic and that AI prompt text is not part of flag calculation; they do not claim to measure the quality of live Groq responses. A live qualitative comparison requires a configured Groq API key and manual review of generated notes.
