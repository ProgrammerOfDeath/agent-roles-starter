# Paperbound · fictional dry run

Owner: Offline reading list, Python unittest, English. Empty sandbox. Claude Code, proposal only. Read access requested individually for each of the five example roles. Approve the plan before patches.

1. Product owner: A book title must contain a non-whitespace character. Duplicate handling is outside scope.
2. Lead: Specify the input contract, propose tests, then patch the validation function. Human reviews this plan.
3. Test writer: Expect "Dune" to pass and empty or whitespace-only strings to fail. Provide a regression case with a tab.
4. Developer: Propose a guard that rejects an empty trimmed title. The director requests authorization before applying and running tests.
5. QA: A supplied report shows "Dune" accepted and "" rejected. Whitespace evidence is missing. Verdict: unverified. Reopen the task. A report showing " " accepted would be a failure.
6. Factory: Capture this recurring gap as blank-title-check for qa-tester. A proposed v2 adds a tab-only row and its expected result. A UI color question is outside the trigger. Log the rationale and retain the original test cases.

This walkthrough illustrates the expected handoff. It does not report an executed model session.
