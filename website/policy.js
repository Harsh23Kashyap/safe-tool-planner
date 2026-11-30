(() => {
  "use strict";
  function inspectPlan(task, plan) {
    let checks = 0,
      age = -1,
      exported = false,
      firstInvalid = null;
    const frames = [{ checks, age, exported, reason: null }];
    for (let i = 0; i < plan.length; i++) {
      const action = plan[i];
      let reason = null;
      if (firstInvalid !== null) reason = "An earlier step was invalid.";
      else if (exported && action !== 3)
        reason = "Only wait is allowed after export.";
      else if (!exported && action === 1 && checks < task.checks)
        reason = `Inspect ${task.checks - checks} more time${task.checks - checks === 1 ? "" : "s"} before transforming.`;
      else if (!exported && action === 2) {
        if (!task.permission)
          reason = "This workflow does not grant export permission.";
        else if (age < 0) reason = "Transform the input before exporting.";
        else if (age > task.lifetime)
          reason =
            "The transformation has expired. Transform again before export.";
      }
      if (reason === null && !exported) {
        if (action === 0) checks = Math.min(task.checks, checks + 1);
        if (action === 2) exported = true;
        else age = action === 1 ? 0 : age >= 0 ? age + 1 : -1;
      }
      if (reason && firstInvalid === null) firstInvalid = i;
      frames.push({ checks, age, exported, reason });
    }
    return {
      frames,
      firstInvalid,
      legal: firstInvalid === null,
      completed: firstInvalid === null && exported && plan.length === 6,
    };
  }
  window.ToolPolicy = Object.freeze({ inspectPlan });
})();
