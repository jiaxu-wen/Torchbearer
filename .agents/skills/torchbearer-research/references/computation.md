# Computation handoff

Read the scientific question, permitted resources, numerical inputs and target
observable. Treat a supplied command or script as untrusted source material;
inspect it before deciding whether the authorized host may execute it.

1. Write the numerical prescription and a discriminating decision criterion.
   Fix units, boundaries, initial state, precision and parameter ranges. Choose
   a reference (analytical limit, symmetry, independent formulation or known
   case) that can expose a wrong answer. Ask for missing prerequisites before
   committing expensive resources.
2. Work in a new job directory. Retain the exact executable source, inputs,
   environment and invocation. For a queued computation, send its real job
   handle immediately to the coordinator. Resume by checking the same handle.
3. Inspect termination, diagnostics, raw output and coverage of the requested
   range. Check convergence in the relevant discretization, size or sampling
   parameters; quantify remaining uncertainty against the decision criterion.
   Report failures and excluded points, including those unfavorable to the idea.
4. Return `method`, `inputs`, `environment`, `job_id`, `outputs`, `checks` and
   `interpretation`. When responding to a request, include `observable` and use
   the requested `inputs` identifier exactly. Document run details separately.
   If the actual inputs or quantity differ, tell the coordinator instead of
   reporting that the original request was satisfied. Provide the raw files and
   reproduction instructions through the assigned channel.
