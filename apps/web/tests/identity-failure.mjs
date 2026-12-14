// Coarse fatal diagnostics for the owned native carrier. Never render an error.
export function identityFailureLine(stage, status, error, origin = "flow") {
  const phase =
    typeof stage === "string"
      ? stage.replace(/[^a-zA-Z0-9 /-]/g, "-").slice(0, 160)
      : "unavailable";
  let kind = "Error";
  try {
    if (
      ["Error", "TimeoutError", "TypeError", "SyntaxError"].includes(
        error?.name,
      )
    )
      kind = error.name;
  } catch {
    /* An untrusted error object is never diagnostic content. */
  }
  const http =
    Number.isInteger(status) && status >= 100 && status <= 599 ? status : 0;
  const source = ["flow", "unhandled", "uncaught"].includes(origin)
    ? origin
    : "flow";
  return `Tenant identity check failed at: ${phase} last HTTP ${http} error ${kind} origin ${source}.`;
}

export function installIdentityFailureGuard({
  currentStage,
  currentHttp,
  close,
}) {
  let failing = false;
  const fatal = (origin) => async (error) => {
    if (failing) return;
    failing = true;
    process.stderr.write(
      identityFailureLine(currentStage(), currentHttp(), error, origin),
    );
    // Never turn an unhandled verifier/carrier error into a successful run.
    const deadline = setTimeout(() => process.exit(1), 2000);
    deadline.unref();
    try {
      await close();
    } catch {
      /* Original failure stays authoritative. */
    }
    process.exit(1);
  };
  const rejected = fatal("unhandled"),
    uncaught = fatal("uncaught");
  process.on("unhandledRejection", rejected);
  process.on("uncaughtException", uncaught);
  return () => {
    process.off("unhandledRejection", rejected);
    process.off("uncaughtException", uncaught);
  };
}
